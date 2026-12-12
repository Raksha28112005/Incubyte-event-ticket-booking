"""TDD tests for /api/events/search, PUT/DELETE /api/events/{id}, and add-seats."""

from datetime import datetime, timedelta, timezone

import pytest

from tests.test_auth import client  # noqa: F401
from tests.test_bookings import _book_url
from tests.test_events import (
    EVENTS_URL,
    _auth_headers,
    _register_and_login,
    _seed_searchable_events,
    _valid_event_payload,
)

SEARCH_EVENTS_URL = f"{EVENTS_URL}/search"


@pytest.fixture()
def admin_headers(client) -> dict[str, str]:
    """Provide Bearer headers for an authenticated admin user."""
    token = _register_and_login(
        client,
        name="Audit Admin",
        email="admin.audit@example.com",
        is_admin=True,
    )
    return _auth_headers(token)


@pytest.fixture()
def user_headers(client) -> dict[str, str]:
    """Provide Bearer headers for an authenticated normal user."""
    token = _register_and_login(
        client,
        name="Audit User",
        email="user.audit@example.com",
        is_admin=False,
    )
    return _auth_headers(token)


# --- GET /api/events/search ---


def test_search_endpoint_requires_authentication(client):
    """Unauthenticated requests to /api/events/search return HTTP 401."""
    response = client.get(SEARCH_EVENTS_URL)
    assert response.status_code == 401


def test_search_endpoint_by_name_and_venue(client, admin_headers, user_headers):
    """GET /api/events/search filters by event name and venue."""
    _seed_searchable_events(client, admin_headers)

    by_name = client.get(
        SEARCH_EVENTS_URL, params={"name": "Cloud Summit"}, headers=user_headers
    )
    assert by_name.status_code == 200
    assert [e["event_code"] for e in by_name.json()] == ["EVT-SRCH-002"]

    by_venue = client.get(
        SEARCH_EVENTS_URL, params={"venue": "Opera House"}, headers=user_headers
    )
    assert by_venue.status_code == 200
    assert [e["event_code"] for e in by_venue.json()] == ["EVT-SRCH-003"]


def test_search_endpoint_by_category_date_range_and_price_range(
    client, admin_headers, user_headers
):
    """GET /api/events/search supports category, date range, and price range filters."""
    created = _seed_searchable_events(client, admin_headers)
    # EVT-SRCH-001: concert, +10d, $45
    # EVT-SRCH-002: conference, +15d, $120
    # EVT-SRCH-003: theatre, +15d, $80
    # EVT-SRCH-004: sports, +25d, $30
    start_date = created["EVT-SRCH-002"]["date_time"][:10]
    end_date = created["EVT-SRCH-004"]["date_time"][:10]

    by_category = client.get(
        SEARCH_EVENTS_URL, params={"category": "sports"}, headers=user_headers
    )
    assert by_category.status_code == 200
    assert [e["event_code"] for e in by_category.json()] == ["EVT-SRCH-004"]

    by_date_range = client.get(
        SEARCH_EVENTS_URL,
        params={"start_date": start_date, "end_date": end_date},
        headers=user_headers,
    )
    assert by_date_range.status_code == 200
    assert {e["event_code"] for e in by_date_range.json()} == {
        "EVT-SRCH-002",
        "EVT-SRCH-003",
        "EVT-SRCH-004",
    }

    by_price_range = client.get(
        SEARCH_EVENTS_URL,
        params={"min_price": 40, "max_price": 90},
        headers=user_headers,
    )
    assert by_price_range.status_code == 200
    assert {e["event_code"] for e in by_price_range.json()} == {
        "EVT-SRCH-001",
        "EVT-SRCH-003",
    }


def test_search_endpoint_rejects_invalid_price_or_date_range(client, user_headers):
    """Inverted min_price > max_price or start_date > end_date returns HTTP 422/400."""
    bad_price = client.get(
        SEARCH_EVENTS_URL,
        params={"min_price": 100, "max_price": 50},
        headers=user_headers,
    )
    assert bad_price.status_code in (400, 422)

    bad_dates = client.get(
        SEARCH_EVENTS_URL,
        params={"start_date": "2027-06-20", "end_date": "2027-06-10"},
        headers=user_headers,
    )
    assert bad_dates.status_code in (400, 422)


def test_search_endpoint_excludes_past_events(client, admin_headers, user_headers):
    """Past events never appear in /api/events/search results."""
    from app.database import get_db
    from app.main import app
    from app.models import Event

    _seed_searchable_events(client, admin_headers)
    past_dt = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=3)

    db_gen = app.dependency_overrides[get_db]()
    db = next(db_gen)
    try:
        db.add(
            Event(
                event_code="EVT-PAST-SEARCH",
                name="Past Symphony",
                venue="Mumbai Arena",
                category="concert",
                date_time=past_dt,
                ticket_price=50.0,
                available_seats=30,
            )
        )
        db.commit()
    finally:
        try:
            next(db_gen)
        except StopIteration:
            pass

    response = client.get(
        SEARCH_EVENTS_URL, params={"name": "Past Symphony"}, headers=user_headers
    )
    assert response.status_code == 200
    assert response.json() == []


# --- PUT /api/events/{event_id} ---


def test_admin_can_update_event_and_keep_own_code(client, admin_headers):
    """Admin can update event fields including retaining its existing event_code."""
    created = client.post(
        EVENTS_URL,
        json=_valid_event_payload(event_code="EVT-UPD-001", ticket_price=40.0),
        headers=admin_headers,
    ).json()

    update_payload = _valid_event_payload(
        event_code="EVT-UPD-001",
        name="Updated Tech Summit",
        venue="New Convention Hall",
        category="conference",
        days_ahead=45,
        ticket_price=99.5,
        available_seats=150,
    )
    response = client.put(
        f"{EVENTS_URL}/{created['id']}",
        json=update_payload,
        headers=admin_headers,
    )

    assert response.status_code == 200
    updated = response.json()
    assert updated["id"] == created["id"]
    assert updated["event_code"] == "EVT-UPD-001"
    assert updated["name"] == "Updated Tech Summit"
    assert updated["venue"] == "New Convention Hall"
    assert updated["ticket_price"] == 99.5
    assert updated["available_seats"] == 150


def test_update_event_rejects_duplicate_event_code(client, admin_headers):
    """Updating an event to another event's event_code returns HTTP 409."""
    first = client.post(
        EVENTS_URL,
        json=_valid_event_payload(event_code="EVT-CODE-A"),
        headers=admin_headers,
    ).json()
    second = client.post(
        EVENTS_URL,
        json=_valid_event_payload(event_code="EVT-CODE-B"),
        headers=admin_headers,
    ).json()

    response = client.put(
        f"{EVENTS_URL}/{second['id']}",
        json={"event_code": first["event_code"]},
        headers=admin_headers,
    )

    assert response.status_code == 409
    assert "code" in str(response.json().get("detail", "")).lower()


def test_update_event_auth_and_not_found(client, admin_headers, user_headers):
    """PUT /api/events/{id} enforces admin auth (401/403) and returns 404 if missing."""
    created = client.post(
        EVENTS_URL,
        json=_valid_event_payload(event_code="EVT-UPD-AUTH"),
        headers=admin_headers,
    ).json()

    unauth = client.put(f"{EVENTS_URL}/{created['id']}", json={"name": "Hack"})
    assert unauth.status_code == 401

    forbidden = client.put(
        f"{EVENTS_URL}/{created['id']}",
        json={"name": "Hack"},
        headers=user_headers,
    )
    assert forbidden.status_code == 403

    missing = client.put(
        f"{EVENTS_URL}/999999",
        json={"name": "Ghost"},
        headers=admin_headers,
    )
    assert missing.status_code == 404


# --- DELETE /api/events/{event_id} ---


def test_admin_can_delete_event_without_bookings(client, admin_headers, user_headers):
    """Admin can delete an unbooked event, and subsequent GET returns HTTP 404."""
    created = client.post(
        EVENTS_URL,
        json=_valid_event_payload(event_code="EVT-DEL-001"),
        headers=admin_headers,
    ).json()

    delete_response = client.delete(
        f"{EVENTS_URL}/{created['id']}", headers=admin_headers
    )
    assert delete_response.status_code in (200, 204)

    fetch_after = client.get(f"{EVENTS_URL}/{created['id']}", headers=user_headers)
    assert fetch_after.status_code == 404


def test_delete_event_with_existing_bookings_rejected_safely(
    client, admin_headers, user_headers
):
    """Deleting an event that has bookings is rejected cleanly without 500 error."""
    created = client.post(
        EVENTS_URL,
        json=_valid_event_payload(event_code="EVT-DEL-BOOKED", available_seats=10),
        headers=admin_headers,
    ).json()

    book_resp = client.post(
        _book_url(created["id"]), json={"tickets": 2}, headers=user_headers
    )
    assert book_resp.status_code == 201

    delete_resp = client.delete(
        f"{EVENTS_URL}/{created['id']}", headers=admin_headers
    )
    assert delete_resp.status_code in (400, 409)
    assert "booking" in str(delete_resp.json().get("detail", "")).lower()

    still_exists = client.get(f"{EVENTS_URL}/{created['id']}", headers=user_headers)
    assert still_exists.status_code == 200


def test_delete_event_auth_and_not_found(client, admin_headers, user_headers):
    """DELETE /api/events/{id} enforces admin auth (401/403) and returns 404 if missing."""
    created = client.post(
        EVENTS_URL,
        json=_valid_event_payload(event_code="EVT-DEL-AUTH"),
        headers=admin_headers,
    ).json()

    assert client.delete(f"{EVENTS_URL}/{created['id']}").status_code == 401
    assert (
        client.delete(f"{EVENTS_URL}/{created['id']}", headers=user_headers).status_code
        == 403
    )
    assert (
        client.delete(f"{EVENTS_URL}/999999", headers=admin_headers).status_code == 404
    )


# --- POST /api/events/{event_id}/add-seats ---


def test_admin_can_add_seats_to_event(client, admin_headers):
    """Admin can add positive seats and available_seats increments accurately."""
    created = client.post(
        EVENTS_URL,
        json=_valid_event_payload(event_code="EVT-SEATS-001", available_seats=25),
        headers=admin_headers,
    ).json()

    response = client.post(
        f"{EVENTS_URL}/{created['id']}/add-seats",
        json={"seats": 50},
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["available_seats"] == 75


@pytest.mark.parametrize("invalid_seats", [0, -1, -20, 5.5, "fifty"])
def test_add_seats_requires_positive_integer(client, admin_headers, invalid_seats):
    """Non-positive or non-integer seat additions fail validation with HTTP 422."""
    created = client.post(
        EVENTS_URL,
        json=_valid_event_payload(event_code="EVT-SEATS-VAL", available_seats=20),
        headers=admin_headers,
    ).json()

    response = client.post(
        f"{EVENTS_URL}/{created['id']}/add-seats",
        json={"seats": invalid_seats},
        headers=admin_headers,
    )

    assert response.status_code == 422


def test_add_seats_auth_and_not_found(client, admin_headers, user_headers):
    """POST /api/events/{id}/add-seats enforces admin auth and returns 404 if missing."""
    created = client.post(
        EVENTS_URL,
        json=_valid_event_payload(event_code="EVT-SEATS-AUTH"),
        headers=admin_headers,
    ).json()

    assert (
        client.post(
            f"{EVENTS_URL}/{created['id']}/add-seats", json={"seats": 10}
        ).status_code
        == 401
    )
    assert (
        client.post(
            f"{EVENTS_URL}/{created['id']}/add-seats",
            json={"seats": 10},
            headers=user_headers,
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"{EVENTS_URL}/999999/add-seats",
            json={"seats": 10},
            headers=admin_headers,
        ).status_code
        == 404
    )
