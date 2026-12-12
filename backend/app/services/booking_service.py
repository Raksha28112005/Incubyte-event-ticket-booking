"""Transactional ticket booking and cancellation business logic."""

from sqlalchemy.orm import Session

from app.database import db_utc_now
from app.models import Booking, Event
from app.schemas import _ensure_utc
from app.services.event_service import EventNotFoundError


class PastEventBookingError(Exception):
    """Raised when attempting to book an event that has already started or passed."""


class InsufficientSeatsError(Exception):
    """Raised when requested tickets exceed available seats."""


class BookingNotFoundError(Exception):
    """Raised when a booking cannot be found by ID."""


class BookingOwnershipError(Exception):
    """Raised when a user attempts to cancel another user's booking."""


class BookingAlreadyCancelledError(Exception):
    """Raised when attempting to cancel an already cancelled booking."""


class CancellationWindowClosedError(Exception):
    """Raised when attempting to cancel a booking after the event has started."""


def book_tickets(db: Session, user_id: int, event_id: int, tickets: int) -> Booking:
    """Atomically decrement event seats and create a confirmed booking record."""
    if isinstance(tickets, bool) or not isinstance(tickets, int) or tickets < 1:
        raise ValueError("Ticket quantity must be a positive integer.")

    now_utc = db_utc_now(db)

    try:
        event = db.query(Event).filter(Event.id == event_id).first()
        if event is None:
            raise EventNotFoundError("Event not found.")

        if _ensure_utc(event.date_time) <= _ensure_utc(now_utc):
            raise PastEventBookingError("Cannot book tickets for a past event.")

        # Atomic conditional update prevents overselling across concurrent requests.
        updated_rows = (
            db.query(Event)
            .filter(
                Event.id == event_id,
                Event.date_time > now_utc,
                Event.available_seats >= tickets,
            )
            .update(
                {Event.available_seats: Event.available_seats - tickets},
                synchronize_session=False,
            )
        )
        if updated_rows == 0:
            db.expire(event)
            refreshed = db.query(Event).filter(Event.id == event_id).first()
            if refreshed is None:
                raise EventNotFoundError("Event not found.")
            if _ensure_utc(refreshed.date_time) <= _ensure_utc(now_utc):
                raise PastEventBookingError("Cannot book tickets for a past event.")
            raise InsufficientSeatsError(
                "Requested tickets exceed available seats for this event."
            )

        db.expire(event)
        current_event = db.query(Event).filter(Event.id == event_id).first()
        if current_event is None:
            raise EventNotFoundError("Event not found.")

        unit_price = float(current_event.ticket_price)
        booking = Booking(
            user_id=user_id,
            event_id=event_id,
            tickets=tickets,
            price_per_ticket_at_booking=unit_price,
            total_price=round(unit_price * tickets, 2),
            status="confirmed",
            created_at=now_utc,
        )
        db.add(booking)
        db.commit()
        db.refresh(booking)
        return booking
    except Exception:
        db.rollback()
        raise


def get_user_bookings(db: Session, user_id: int) -> list[Booking]:
    """Return all bookings belonging to the specified user."""
    return (
        db.query(Booking)
        .filter(Booking.user_id == user_id)
        .order_by(Booking.created_at.desc(), Booking.id.desc())
        .all()
    )


def cancel_booking(db: Session, user_id: int, booking_id: int) -> Booking:
    """Atomically cancel an eligible booking and restore its seats exactly once."""
    now_utc = db_utc_now(db)

    try:
        booking = db.query(Booking).filter(Booking.id == booking_id).first()
        if booking is None:
            raise BookingNotFoundError("Booking not found.")

        if booking.user_id != user_id:
            raise BookingOwnershipError(
                "You are not authorized to cancel another user's booking."
            )

        if booking.status == "cancelled":
            raise BookingAlreadyCancelledError("Booking has already been cancelled.")

        event = db.query(Event).filter(Event.id == booking.event_id).first()
        if event is not None and _ensure_utc(event.date_time) <= _ensure_utc(now_utc):
            raise CancellationWindowClosedError(
                "Cannot cancel a booking after the event has started."
            )

        # Atomic conditional state transition prevents duplicate seat restoration.
        updated_bookings = (
            db.query(Booking)
            .filter(Booking.id == booking_id, Booking.status == "confirmed")
            .update({Booking.status: "cancelled"}, synchronize_session=False)
        )
        if updated_bookings == 0:
            raise BookingAlreadyCancelledError("Booking has already been cancelled.")

        db.query(Event).filter(Event.id == booking.event_id).update(
            {Event.available_seats: Event.available_seats + booking.tickets},
            synchronize_session=False,
        )

        db.commit()
        db.expire_all()
        updated_booking = db.query(Booking).filter(Booking.id == booking_id).first()
        if updated_booking is None:
            raise BookingNotFoundError("Booking not found.")
        return updated_booking
    except Exception:
        db.rollback()
        raise
