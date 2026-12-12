"""Event management business logic."""

from datetime import date, datetime, time, timedelta

from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import db_utc_now, to_db_datetime
from app.models import Booking, Event
from app.schemas import EventCreate, EventUpdate


class DuplicateEventCodeError(Exception):
    """Raised when an event code already exists."""


class EventNotFoundError(Exception):
    """Raised when an event cannot be found by ID."""


class EventHasBookingsError(Exception):
    """Raised when attempting to delete an event referenced by existing bookings."""


class InvalidSearchRangeError(Exception):
    """Raised when date or price filter bounds are inverted."""


def create_event(db: Session, event_data: EventCreate) -> Event:
    """Create and persist a new event after verifying event_code uniqueness."""
    existing = db.query(Event).filter(Event.event_code == event_data.event_code).first()
    if existing is not None:
        raise DuplicateEventCodeError("An event with this event code already exists.")

    stored_dt = to_db_datetime(db, event_data.date_time)
    event = Event(
        event_code=event_data.event_code,
        name=event_data.name,
        description=event_data.description,
        venue=event_data.venue,
        category=event_data.category,
        date_time=stored_dt,
        ticket_price=event_data.ticket_price,
        available_seats=event_data.available_seats,
    )
    db.add(event)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateEventCodeError(
            "An event with this event code already exists."
        ) from exc

    db.refresh(event)
    return event


def list_upcoming_events(
    db: Session,
    *,
    search: str | None = None,
    name: str | None = None,
    venue: str | None = None,
    category: str | None = None,
    location: str | None = None,
    event_date: date | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
) -> list[Event]:
    """Return upcoming events matching optional search and filter criteria."""
    if min_price is not None and max_price is not None and min_price > max_price:
        raise InvalidSearchRangeError("min_price cannot exceed max_price.")
    if start_date is not None and end_date is not None and start_date > end_date:
        raise InvalidSearchRangeError("start_date cannot be after end_date.")

    query = db.query(Event).filter(Event.date_time > db_utc_now(db))

    if search and search.strip():
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(Event.name.ilike(pattern), Event.description.ilike(pattern))
        )

    if name and name.strip():
        query = query.filter(Event.name.ilike(f"%{name.strip()}%"))

    venue_filter = venue if venue and venue.strip() else location
    if venue_filter and venue_filter.strip():
        query = query.filter(Event.venue.ilike(f"%{venue_filter.strip()}%"))

    if category and category.strip():
        query = query.filter(func.lower(Event.category) == category.strip().lower())

    if event_date is not None:
        day_start = to_db_datetime(db, datetime.combine(event_date, time.min))
        day_end = day_start + timedelta(days=1)
        query = query.filter(Event.date_time >= day_start, Event.date_time < day_end)

    if start_date is not None:
        query = query.filter(
            Event.date_time >= to_db_datetime(db, datetime.combine(start_date, time.min))
        )

    if end_date is not None:
        end_exclusive = to_db_datetime(
            db, datetime.combine(end_date, time.min) + timedelta(days=1)
        )
        query = query.filter(Event.date_time < end_exclusive)

    if min_price is not None:
        query = query.filter(Event.ticket_price >= min_price)

    if max_price is not None:
        query = query.filter(Event.ticket_price <= max_price)

    return query.order_by(Event.date_time.asc()).all()


def get_event_by_id(db: Session, event_id: int) -> Event:
    """Fetch an event by ID or raise EventNotFoundError."""
    event = db.query(Event).filter(Event.id == event_id).first()
    if event is None:
        raise EventNotFoundError("Event not found.")
    return event


def update_event(db: Session, event_id: int, event_data: EventUpdate) -> Event:
    """Update an existing event while enforcing unique event_code."""
    event = get_event_by_id(db, event_id)
    updates = event_data.model_dump(exclude_unset=True)

    new_code = updates.get("event_code")
    if new_code is not None and new_code != event.event_code:
        conflict = (
            db.query(Event)
            .filter(Event.event_code == new_code, Event.id != event_id)
            .first()
        )
        if conflict is not None:
            raise DuplicateEventCodeError(
                "An event with this event code already exists."
            )

    if "date_time" in updates and updates["date_time"] is not None:
        updates["date_time"] = to_db_datetime(db, updates["date_time"])

    for field, value in updates.items():
        setattr(event, field, value)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateEventCodeError(
            "An event with this event code already exists."
        ) from exc

    db.refresh(event)
    return event


def delete_event(db: Session, event_id: int) -> None:
    """Delete an event if it has no associated bookings."""
    event = get_event_by_id(db, event_id)
    existing_booking = (
        db.query(Booking.id).filter(Booking.event_id == event_id).first()
    )
    if existing_booking is not None:
        raise EventHasBookingsError(
            "Cannot delete an event that has existing bookings."
        )

    db.delete(event)
    db.commit()


def add_event_seats(db: Session, event_id: int, seats: int) -> Event:
    """Atomically increment an event's available_seats by a positive integer."""
    if isinstance(seats, bool) or not isinstance(seats, int) or seats < 1:
        raise ValueError("Seats to add must be a positive integer.")

    updated_rows = (
        db.query(Event)
        .filter(Event.id == event_id)
        .update(
            {Event.available_seats: Event.available_seats + seats},
            synchronize_session=False,
        )
    )
    if updated_rows == 0:
        db.rollback()
        raise EventNotFoundError("Event not found.")

    db.commit()
    db.expire_all()
    return get_event_by_id(db, event_id)
