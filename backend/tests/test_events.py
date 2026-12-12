"""Tests for event management endpoints (`/api/events`)."""

from datetime import datetime, timedelta, timezone

import pytest

from tests.test_auth import REGISTER_URL, _valid_registration_payload, client  # noqa: F401
from tests.test_login import LOGIN_URL

EVENTS_URL = "/api/events"


def _register_and_login(
    client,
    *,
    name: str,
    email: str,
    password: str = "StrongPass123!",
    is_admin: bool = False,
) -> str:
    """Register a user (optionally promoting to admin) and return a JWT access token."""
    register_response = client.post(
        REGISTER_URL,
        json=_valid_registration_payload(name=name, email=email, password=password),
    )
    assert register_response.status_code == 201

    if is_admin:
        from app.database import get_db
        from app.main import app
        from app.models import User

        db_generator = app.dependency_overrides[get_db]()
        db = next(db_generator)
        try:
            user = db.query(User).filter(User.email == email).first()
            assert user is not None
            user.role = "admin"
            db.commit()
        finally:
            try:
                next(db_generator)
            except StopIteration:
                pass

    login_response = client.post(
        LOGIN_URL,
        json={"email": email, "password": password},
    )
    assert login_response.status_code == 200
    return login_response.json()["access_token"]


def _auth_headers(token: str) -> dict[str, str]:
    """Build Bearer authorization headers for API requests."""
    return {"Authorization": f"Bearer {token}"}


def _valid_event_payload(
    *,
    event_code: str = "EVT-2027-001",
    name: str = "Incubyte Tech Summit",
    venue: str = "Grand Convention Center",
    category: str = "conference",
    days_ahead: int = 30,
    ticket_price: float = 49.99,
    available_seats: int = 100,
) -> dict:
    """Build a valid upcoming event creation payload."""
    event_dt = (datetime.now(timezone.utc) + timedelta(days=days_ahead)).replace(
        microsecond=0
    )
    return {
        "event_code": event_code,
        "name": name,
        "venue": venue,
        "category": category,
        "date_time": event_dt.isoformat(),
        "ticket_price": ticket_price,
        "available_seats": available_seats,
    }


@pytest.fixture()
def admin_headers(client) -> dict[str, str]:
    """Provide Bearer headers for an authenticated admin user."""
    token = _register_and_login(
        client,
        name="Admin User",
        email="admin.events@example.com",
        is_admin=True,
    )
    return _auth_headers(token)


@pytest.fixture()
def user_headers(client) -> dict[str, str]:
    """Provide Bearer headers for an authenticated standard user."""
    token = _register_and_login(
        client,
        name="Standard User",
        email="user.events@example.com",
        is_admin=False,
    )
    return _auth_headers(token)


def test_admin_can_create_event_success(client, admin_headers):
    """Admin can create a new event and receives HTTP 201 with event details."""
    payload = _valid_event_payload()

    response = client.post(EVENTS_URL, json=payload, headers=admin_headers)

    assert response.status_code == 201
    data = response.json()
    assert isinstance(data.get("id"), int)
    assert data["event_code"] == payload["event_code"]
    assert data["name"] == payload["name"]
    assert data["venue"] == payload["venue"]
    assert data["category"] == payload["category"]
    assert data["ticket_price"] == payload["ticket_price"]
    assert data["available_seats"] == payload["available_seats"]
    parsed_dt = datetime.fromisoformat(data["date_time"].replace("Z", "+00:00"))
    assert isinstance(parsed_dt, datetime)


def test_normal_user_cannot_create_event(client, user_headers):
    """Non-admin users attempting to create an event receive HTTP 403."""
    payload = _valid_event_payload()

    response = client.post(EVENTS_URL, json=payload, headers=user_headers)

    assert response.status_code == 403


def test_unauthenticated_user_cannot_create_event(client):
    """Requests without valid authentication cannot create events (HTTP 401)."""
    payload = _valid_event_payload()

    response = client.post(EVENTS_URL, json=payload)

    assert response.status_code == 401


def test_event_requires_unique_event_code(client, admin_headers):
    """Creating an event with a duplicate event_code is rejected."""
    first_payload = _valid_event_payload(event_code="EVT-UNIQUE-101")
    first_response = client.post(EVENTS_URL, json=first_payload, headers=admin_headers)
    assert first_response.status_code == 201

    duplicate_payload = _valid_event_payload(
        event_code="EVT-UNIQUE-101",
        name="Different Event Name",
        venue="Another Venue",
    )
    duplicate_response = client.post(
        EVENTS_URL, json=duplicate_payload, headers=admin_headers
    )

    assert duplicate_response.status_code in (400, 409)
    detail = str(duplicate_response.json().get("detail", "")).lower()
    assert "code" in detail or "already" in detail


@pytest.mark.parametrize(
    "missing_field",
    [
        "event_code",
        "name",
        "venue",
        "category",
        "date_time",
        "ticket_price",
        "available_seats",
    ],
)
def test_create_event_requires_all_mandatory_fields(
    client, admin_headers, missing_field
):
    """Event creation fails with HTTP 422 when any mandatory field is omitted."""
    payload = _valid_event_payload()
    payload.pop(missing_field)

    response = client.post(EVENTS_URL, json=payload, headers=admin_headers)

    assert response.status_code == 422


@pytest.mark.parametrize(
    "invalid_capacity",
    [0, -1, -25, 10.5, "ten"],
)
def test_event_capacity_must_be_positive_integer(
    client, admin_headers, invalid_capacity
):
    """Event available_seats must be a strictly positive integer."""
    payload = _valid_event_payload(available_seats=invalid_capacity)

    response = client.post(EVENTS_URL, json=payload, headers=admin_headers)

    assert response.status_code == 422


def test_users_can_view_upcoming_events(client, admin_headers, user_headers):
    """Authenticated users can list all upcoming events."""
    first_event = _valid_event_payload(
        event_code="EVT-LIST-001",
        name="Rock Concert",
        category="concert",
        days_ahead=10,
    )
    second_event = _valid_event_payload(
        event_code="EVT-LIST-002",
        name="City Marathon",
        category="sports",
        days_ahead=20,
    )
    assert (
        client.post(EVENTS_URL, json=first_event, headers=admin_headers).status_code
        == 201
    )
    assert (
        client.post(EVENTS_URL, json=second_event, headers=admin_headers).status_code
        == 201
    )

    response = client.get(EVENTS_URL, headers=user_headers)

    assert response.status_code == 200
    events = response.json()
    assert isinstance(events, list)
    assert len(events) == 2
    returned_codes = {event["event_code"] for event in events}
    assert returned_codes == {"EVT-LIST-001", "EVT-LIST-002"}


def test_users_can_view_event_details_by_id(client, admin_headers, user_headers):
    """Authenticated users can fetch a single event's details by ID."""
    payload = _valid_event_payload(
        event_code="EVT-DETAIL-001",
        name="Symphony Night",
        venue="Opera House",
        category="theatre",
        ticket_price=75.0,
        available_seats=250,
    )
    create_response = client.post(EVENTS_URL, json=payload, headers=admin_headers)
    assert create_response.status_code == 201
    created_event = create_response.json()

    response = client.get(
        f"{EVENTS_URL}/{created_event['id']}",
        headers=user_headers,
    )

    assert response.status_code == 200
    detail = response.json()
    assert detail["id"] == created_event["id"]
    assert detail["event_code"] == payload["event_code"]
    assert detail["name"] == payload["name"]
    assert detail["venue"] == payload["venue"]
    assert detail["category"] == payload["category"]
    assert detail["ticket_price"] == payload["ticket_price"]
    assert detail["available_seats"] == payload["available_seats"]


def test_non_existent_event_returns_404(client, user_headers):
    """Requesting details for an event ID that does not exist returns HTTP 404."""
    response = client.get(f"{EVENTS_URL}/999999", headers=user_headers)

    assert response.status_code == 404
    assert "event" in str(response.json().get("detail", "")).lower()


def _seed_searchable_events(client, admin_headers: dict[str, str]) -> dict[str, dict]:
    """Create a diverse set of upcoming events for search and filter tests."""
    specs = [
        {
            "event_code": "EVT-SRCH-001",
            "name": "Indie Rock Night",
            "description": "Live guitars and acoustic melodies under the stars.",
            "venue": "Mumbai Arena",
            "category": "concert",
            "days_ahead": 10,
            "ticket_price": 45.0,
            "available_seats": 100,
        },
        {
            "event_code": "EVT-SRCH-002",
            "name": "AI & Cloud Summit",
            "description": "Keynotes on distributed systems and FastAPI microservices.",
            "venue": "Bengaluru Tech Park",
            "category": "conference",
            "days_ahead": 15,
            "ticket_price": 120.0,
            "available_seats": 200,
        },
        {
            "event_code": "EVT-SRCH-003",
            "name": "Classical Symphony Gala",
            "description": "An evening featuring Beethoven and Mozart masterpieces.",
            "venue": "Mumbai Opera House",
            "category": "theatre",
            "days_ahead": 15,
            "ticket_price": 80.0,
            "available_seats": 150,
        },
        {
            "event_code": "EVT-SRCH-004",
            "name": "Monsoon Half Marathon",
            "description": "Annual 21K city endurance race along Marine Drive.",
            "venue": "Mumbai Marine Drive",
            "category": "sports",
            "days_ahead": 25,
            "ticket_price": 30.0,
            "available_seats": 500,
        },
    ]

    created: dict[str, dict] = {}
    for spec in specs:
        payload = _valid_event_payload(
            event_code=spec["event_code"],
            name=spec["name"],
            venue=spec["venue"],
            category=spec["category"],
            days_ahead=spec["days_ahead"],
            ticket_price=spec["ticket_price"],
            available_seats=spec["available_seats"],
        )
        payload["description"] = spec["description"]
        response = client.post(EVENTS_URL, json=payload, headers=admin_headers)
        assert response.status_code == 201
        created[spec["event_code"]] = response.json()
    return created


def test_search_events_by_name(client, admin_headers, user_headers):
    """Query parameter `search` matches event names case-insensitively."""
    _seed_searchable_events(client, admin_headers)

    response = client.get(EVENTS_URL, params={"search": "symphony"}, headers=user_headers)

    assert response.status_code == 200
    events = response.json()
    assert [e["event_code"] for e in events] == ["EVT-SRCH-003"]


def test_search_events_by_description(client, admin_headers, user_headers):
    """Query parameter `search` matches event descriptions case-insensitively."""
    _seed_searchable_events(client, admin_headers)

    response = client.get(EVENTS_URL, params={"search": "beethoven"}, headers=user_headers)

    assert response.status_code == 200
    events = response.json()
    assert [e["event_code"] for e in events] == ["EVT-SRCH-003"]


def test_filter_events_by_category(client, admin_headers, user_headers):
    """Query parameter `category` returns only upcoming events in that category."""
    _seed_searchable_events(client, admin_headers)

    response = client.get(
        EVENTS_URL, params={"category": "Conference"}, headers=user_headers
    )

    assert response.status_code == 200
    events = response.json()
    assert [e["event_code"] for e in events] == ["EVT-SRCH-002"]


def test_filter_events_by_location(client, admin_headers, user_headers):
    """Query parameter `location` filters events matching venue/location."""
    _seed_searchable_events(client, admin_headers)

    response = client.get(
        EVENTS_URL, params={"location": "Bengaluru"}, headers=user_headers
    )

    assert response.status_code == 200
    events = response.json()
    assert [e["event_code"] for e in events] == ["EVT-SRCH-002"]


def test_filter_events_by_date(client, admin_headers, user_headers):
    """Query parameter `date` (YYYY-MM-DD) returns events occurring on that UTC date."""
    created = _seed_searchable_events(client, admin_headers)
    target_date = created["EVT-SRCH-002"]["date_time"][:10]

    response = client.get(EVENTS_URL, params={"date": target_date}, headers=user_headers)

    assert response.status_code == 200
    events = response.json()
    assert {e["event_code"] for e in events} == {"EVT-SRCH-002", "EVT-SRCH-003"}


def test_combine_multiple_event_filters(client, admin_headers, user_headers):
    """Multiple query parameters combine with AND semantics."""
    created = _seed_searchable_events(client, admin_headers)
    target_date = created["EVT-SRCH-003"]["date_time"][:10]

    response = client.get(
        EVENTS_URL,
        params={
            "search": "mozart",
            "category": "theatre",
            "location": "Mumbai",
            "date": target_date,
        },
        headers=user_headers,
    )

    assert response.status_code == 200
    events = response.json()
    assert [e["event_code"] for e in events] == ["EVT-SRCH-003"]


def test_search_events_no_matching_results(client, admin_headers, user_headers):
    """Queries matching no events return HTTP 200 with an empty list."""
    _seed_searchable_events(client, admin_headers)

    response = client.get(
        EVENTS_URL,
        params={"search": "NonExistentEventXYZ"},
        headers=user_headers,
    )

    assert response.status_code == 200
    assert response.json() == []


def test_list_and_search_events_exclude_past_events(
    client, admin_headers, user_headers
):
    """Past events are excluded from both unfiltered listing and filtered searches."""
    from app.database import get_db
    from app.main import app
    from app.models import Event

    _seed_searchable_events(client, admin_headers)

    past_dt = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=2)
    db_generator = app.dependency_overrides[get_db]()
    db = next(db_generator)
    try:
        past_event = Event(
            event_code="EVT-PAST-FILTER-001",
            name="Past Mumbai Rock Concert",
            venue="Mumbai Old Stadium",
            category="concert",
            date_time=past_dt,
            ticket_price=25.0,
            available_seats=50,
        )
        db.add(past_event)
        db.commit()
    finally:
        try:
            next(db_generator)
        except StopIteration:
            pass

    unfiltered = client.get(EVENTS_URL, headers=user_headers)
    assert unfiltered.status_code == 200
    assert "EVT-PAST-FILTER-001" not in {e["event_code"] for e in unfiltered.json()}

    filtered_by_past_date = client.get(
        EVENTS_URL,
        params={
            "search": "Rock",
            "category": "concert",
            "location": "Mumbai",
            "date": past_dt.date().isoformat(),
        },
        headers=user_headers,
    )
    assert filtered_by_past_date.status_code == 200
    assert filtered_by_past_date.json() == []
