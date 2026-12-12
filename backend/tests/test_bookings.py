"""Tests for ticket booking and cancellation endpoints (`/api/events/{id}/book`, `/api/bookings/...`)."""

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

import pytest

from tests.test_auth import client  # noqa: F401
from tests.test_events import (
    EVENTS_URL,
    _auth_headers,
    _register_and_login,
    _valid_event_payload,
)

MY_BOOKINGS_URL = "/api/bookings/me"


@contextmanager
def _test_db_session():
    """Yield the active overridden SQLAlchemy test session and close it cleanly."""
    from app.database import get_db
    from app.main import app

    db_generator = app.dependency_overrides[get_db]()
    db = next(db_generator)
    try:
        yield db
    finally:
        try:
            next(db_generator)
        except StopIteration:
            pass


def _book_url(event_id: int) -> str:
    """Build the ticket booking endpoint URL for an event."""
    return f"/api/events/{event_id}/book"


def _cancel_url(booking_id: int) -> str:
    """Build the booking cancellation endpoint URL for a booking."""
    return f"/api/bookings/{booking_id}/cancel"


def _create_upcoming_event(
    client,
    admin_headers: dict[str, str],
    *,
    event_code: str = "EVT-BOOK-001",
    name: str = "Booking Test Concert",
    ticket_price: float = 50.0,
    available_seats: int = 20,
    days_ahead: int = 15,
) -> dict:
    """Create an upcoming event via the events API and return its JSON payload."""
    payload = _valid_event_payload(
        event_code=event_code,
        name=name,
        category="concert",
        days_ahead=days_ahead,
        ticket_price=ticket_price,
        available_seats=available_seats,
    )
    response = client.post(EVENTS_URL, json=payload, headers=admin_headers)
    assert response.status_code == 201
    return response.json()


@pytest.fixture()
def admin_headers(client) -> dict[str, str]:
    """Provide Bearer headers for an authenticated admin user."""
    token = _register_and_login(
        client,
        name="Booking Admin",
        email="admin.bookings@example.com",
        is_admin=True,
    )
    return _auth_headers(token)


@pytest.fixture()
def user_headers(client) -> dict[str, str]:
    """Provide Bearer headers for an authenticated primary user."""
    token = _register_and_login(
        client,
        name="Primary Booker",
        email="booker1@example.com",
        is_admin=False,
    )
    return _auth_headers(token)


@pytest.fixture()
def second_user_headers(client) -> dict[str, str]:
    """Provide Bearer headers for a second authenticated user."""
    token = _register_and_login(
        client,
        name="Second Booker",
        email="booker2@example.com",
        is_admin=False,
    )
    return _auth_headers(token)


def test_authenticated_user_can_book_tickets_success(
    client, admin_headers, user_headers
):
    """Authenticated user can book tickets and receives HTTP 201 with booking record."""
    event = _create_upcoming_event(
        client,
        admin_headers,
        ticket_price=40.0,
        available_seats=25,
    )

    response = client.post(
        _book_url(event["id"]),
        json={"tickets": 3},
        headers=user_headers,
    )

    assert response.status_code == 201
    booking = response.json()
    assert isinstance(booking.get("id"), int)
    assert isinstance(booking.get("user_id"), int)
    assert booking["event_id"] == event["id"]
    assert booking["tickets"] == 3
    assert booking["total_price"] == 120.0
    assert booking["status"] == "confirmed"
    parsed_dt = datetime.fromisoformat(booking["booked_at"].replace("Z", "+00:00"))
    assert isinstance(parsed_dt, datetime)


def test_unauthenticated_user_cannot_book_tickets(client, admin_headers):
    """Booking without valid authentication returns HTTP 401."""
    event = _create_upcoming_event(client, admin_headers)

    response = client.post(_book_url(event["id"]), json={"tickets": 2})

    assert response.status_code == 401


@pytest.mark.parametrize("invalid_tickets", [0, -1, -10, 1.5, "two"])
def test_booking_quantity_must_be_integer_at_least_one(
    client, admin_headers, user_headers, invalid_tickets
):
    """Invalid ticket counts are rejected with HTTP 422 without changing seats."""
    event = _create_upcoming_event(client, admin_headers, available_seats=15)

    response = client.post(
        _book_url(event["id"]),
        json={"tickets": invalid_tickets},
        headers=user_headers,
    )

    assert response.status_code == 422
    event_after = client.get(f"{EVENTS_URL}/{event['id']}", headers=user_headers).json()
    assert event_after["available_seats"] == 15


def test_booking_rejected_when_tickets_exceed_available_seats(
    client, admin_headers, user_headers
):
    """Requesting more tickets than available is rejected and leaves seats unchanged."""
    event = _create_upcoming_event(client, admin_headers, available_seats=5)

    response = client.post(
        _book_url(event["id"]),
        json={"tickets": 6},
        headers=user_headers,
    )

    assert response.status_code in (400, 409)
    detail = str(response.json().get("detail", "")).lower()
    assert "seat" in detail or "available" in detail
    event_after = client.get(f"{EVENTS_URL}/{event['id']}", headers=user_headers).json()
    assert event_after["available_seats"] == 5


def test_available_seats_decrease_after_successful_booking(
    client, admin_headers, user_headers
):
    """Successful booking decrements the event's available_seats by ticket count."""
    event = _create_upcoming_event(client, admin_headers, available_seats=10)

    response = client.post(
        _book_url(event["id"]),
        json={"tickets": 4},
        headers=user_headers,
    )
    assert response.status_code == 201

    event_after = client.get(f"{EVENTS_URL}/{event['id']}", headers=user_headers).json()
    assert event_after["available_seats"] == 6


def test_booking_preserves_ticket_price_at_booking_time(
    client, admin_headers, user_headers
):
    """Changing an event's ticket_price later does not alter existing booking totals."""
    from app.models import Event

    event = _create_upcoming_event(
        client,
        admin_headers,
        ticket_price=50.0,
        available_seats=20,
    )
    book_response = client.post(
        _book_url(event["id"]),
        json={"tickets": 3},
        headers=user_headers,
    )
    assert book_response.status_code == 201
    booking_id = book_response.json()["id"]
    assert book_response.json()["total_price"] == 150.0

    with _test_db_session() as db:
        db_event = db.query(Event).filter(Event.id == event["id"]).first()
        assert db_event is not None
        db_event.ticket_price = 120.0
        db.commit()

    my_bookings = client.get(MY_BOOKINGS_URL, headers=user_headers)
    assert my_bookings.status_code == 200
    matching = [b for b in my_bookings.json() if b["id"] == booking_id]
    assert len(matching) == 1
    assert matching[0]["total_price"] == 150.0


def test_user_can_view_own_bookings(client, admin_headers, user_headers):
    """Logged-in user can retrieve all of their own bookings."""
    first_event = _create_upcoming_event(
        client, admin_headers, event_code="EVT-ME-001", ticket_price=30.0
    )
    second_event = _create_upcoming_event(
        client, admin_headers, event_code="EVT-ME-002", ticket_price=60.0
    )

    first_booking = client.post(
        _book_url(first_event["id"]), json={"tickets": 2}, headers=user_headers
    )
    second_booking = client.post(
        _book_url(second_event["id"]), json={"tickets": 1}, headers=user_headers
    )
    assert first_booking.status_code == 201
    assert second_booking.status_code == 201

    response = client.get(MY_BOOKINGS_URL, headers=user_headers)

    assert response.status_code == 200
    bookings = response.json()
    assert isinstance(bookings, list)
    assert len(bookings) == 2
    assert {b["id"] for b in bookings} == {
        first_booking.json()["id"],
        second_booking.json()["id"],
    }


def test_user_cannot_view_another_users_bookings(
    client, admin_headers, user_headers, second_user_headers
):
    """GET /api/bookings/me returns only the authenticated user's own bookings."""
    first_event = _create_upcoming_event(client, admin_headers, event_code="EVT-ISO-001")
    second_event = _create_upcoming_event(client, admin_headers, event_code="EVT-ISO-002")

    user_one_booking = client.post(
        _book_url(first_event["id"]), json={"tickets": 1}, headers=user_headers
    )
    user_two_booking = client.post(
        _book_url(second_event["id"]), json={"tickets": 2}, headers=second_user_headers
    )
    assert user_one_booking.status_code == 201
    assert user_two_booking.status_code == 201

    response = client.get(MY_BOOKINGS_URL, headers=user_headers)

    assert response.status_code == 200
    returned_ids = {b["id"] for b in response.json()}
    assert user_one_booking.json()["id"] in returned_ids
    assert user_two_booking.json()["id"] not in returned_ids


def test_user_can_cancel_own_booking_success(client, admin_headers, user_headers):
    """Booking owner can cancel their confirmed booking before the event starts."""
    event = _create_upcoming_event(client, admin_headers)
    book_response = client.post(
        _book_url(event["id"]), json={"tickets": 2}, headers=user_headers
    )
    assert book_response.status_code == 201
    booking_id = book_response.json()["id"]

    cancel_response = client.post(_cancel_url(booking_id), headers=user_headers)

    assert cancel_response.status_code == 200
    cancelled = cancel_response.json()
    assert cancelled["id"] == booking_id
    assert cancelled["status"] == "cancelled"


def test_user_cannot_cancel_another_users_booking(
    client, admin_headers, user_headers, second_user_headers
):
    """Cancelling another user's booking is forbidden with HTTP 403."""
    event = _create_upcoming_event(client, admin_headers, available_seats=10)
    book_response = client.post(
        _book_url(event["id"]), json={"tickets": 3}, headers=user_headers
    )
    assert book_response.status_code == 201
    booking_id = book_response.json()["id"]

    cancel_response = client.post(_cancel_url(booking_id), headers=second_user_headers)

    assert cancel_response.status_code == 403
    my_bookings = client.get(MY_BOOKINGS_URL, headers=user_headers).json()
    assert my_bookings[0]["status"] == "confirmed"
    event_after = client.get(f"{EVENTS_URL}/{event['id']}", headers=user_headers).json()
    assert event_after["available_seats"] == 7


def test_booking_cannot_be_cancelled_twice(client, admin_headers, user_headers):
    """Attempting to cancel an already cancelled booking is rejected without double-restoring seats."""
    event = _create_upcoming_event(client, admin_headers, available_seats=10)
    book_response = client.post(
        _book_url(event["id"]), json={"tickets": 4}, headers=user_headers
    )
    assert book_response.status_code == 201
    booking_id = book_response.json()["id"]

    first_cancel = client.post(_cancel_url(booking_id), headers=user_headers)
    assert first_cancel.status_code == 200

    second_cancel = client.post(_cancel_url(booking_id), headers=user_headers)
    assert second_cancel.status_code in (400, 409)
    assert "cancel" in str(second_cancel.json().get("detail", "")).lower()

    event_after = client.get(f"{EVENTS_URL}/{event['id']}", headers=user_headers).json()
    assert event_after["available_seats"] == 10


def test_booking_cannot_be_cancelled_after_event_started(
    client, admin_headers, user_headers
):
    """Bookings cannot be cancelled once the event's date_time has passed."""
    from app.models import Event

    event = _create_upcoming_event(client, admin_headers, available_seats=10)
    book_response = client.post(
        _book_url(event["id"]), json={"tickets": 2}, headers=user_headers
    )
    assert book_response.status_code == 201
    booking_id = book_response.json()["id"]

    with _test_db_session() as db:
        db_event = db.query(Event).filter(Event.id == event["id"]).first()
        assert db_event is not None
        db_event.date_time = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(
            minutes=5
        )
        db.commit()

    cancel_response = client.post(_cancel_url(booking_id), headers=user_headers)

    assert cancel_response.status_code == 400
    my_bookings = client.get(MY_BOOKINGS_URL, headers=user_headers).json()
    assert my_bookings[0]["status"] == "confirmed"


def test_cancelling_booking_restores_available_seats(
    client, admin_headers, user_headers
):
    """Cancelling a confirmed booking adds its tickets back to available_seats."""
    event = _create_upcoming_event(client, admin_headers, available_seats=20)
    book_response = client.post(
        _book_url(event["id"]), json={"tickets": 5}, headers=user_headers
    )
    assert book_response.status_code == 201
    booking_id = book_response.json()["id"]

    event_after_booking = client.get(
        f"{EVENTS_URL}/{event['id']}", headers=user_headers
    ).json()
    assert event_after_booking["available_seats"] == 15

    cancel_response = client.post(_cancel_url(booking_id), headers=user_headers)
    assert cancel_response.status_code == 200

    event_after_cancel = client.get(
        f"{EVENTS_URL}/{event['id']}", headers=user_headers
    ).json()
    assert event_after_cancel["available_seats"] == 20


def test_user_cannot_book_past_event(client, user_headers):
    """Booking tickets for an event whose date_time has already passed returns HTTP 400."""
    from app.models import Event

    with _test_db_session() as db:
        past_event = Event(
            event_code="EVT-PAST-001",
            name="Past Gala",
            venue="Old Hall",
            category="theatre",
            date_time=datetime.now(timezone.utc).replace(tzinfo=None)
            - timedelta(hours=2),
            ticket_price=35.0,
            available_seats=10,
        )
        db.add(past_event)
        db.commit()
        db.refresh(past_event)
        past_event_id = past_event.id

    response = client.post(
        _book_url(past_event_id),
        json={"tickets": 2},
        headers=user_headers,
    )

    assert response.status_code == 400
    with _test_db_session() as db:
        refreshed = db.query(Event).filter(Event.id == past_event_id).first()
        assert refreshed is not None
        assert refreshed.available_seats == 10
