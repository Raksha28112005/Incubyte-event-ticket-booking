"""Database-layer tests for relationships, constraints, atomicity, and concurrency."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import Booking, Event, User
from app.services.booking_service import (
    BookingAlreadyCancelledError,
    InsufficientSeatsError,
    book_tickets,
    cancel_booking,
)


@pytest.fixture()
def db_session_factory(tmp_path):
    """Provide an isolated file-backed SQLite sessionmaker for database tests."""
    db_path = tmp_path / "test_db_layer.db"
    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False, "timeout": 30},
    )
    SessionFactory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    try:
        yield SessionFactory
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def _create_user(db, *, email: str = "dbuser@example.com", name: str = "DB User") -> User:
    """Persist and return a User row."""
    user = User(
        name=name,
        email=email,
        hashed_password="hashed-password-placeholder",
        role="user",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _create_event(
    db,
    *,
    event_code: str = "EVT-DB-001",
    available_seats: int = 10,
    ticket_price: float = 50.0,
) -> Event:
    """Persist and return an upcoming Event row."""
    event = Event(
        event_code=event_code,
        name="Database Test Event",
        description="Testing constraints",
        venue="Test Hall",
        category="conference",
        date_time=(datetime.now(timezone.utc) + timedelta(days=10)).replace(tzinfo=None),
        ticket_price=ticket_price,
        available_seats=available_seats,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def test_orm_relationships_between_user_event_and_booking(db_session_factory):
    """Verify one-to-many User->Bookings, Event->Bookings, and many-to-one links."""
    with db_session_factory() as db:
        user = _create_user(db, email="rel.user@example.com")
        event_one = _create_event(db, event_code="EVT-REL-1", available_seats=10)
        event_two = _create_event(db, event_code="EVT-REL-2", available_seats=10)
        second_user = _create_user(db, email="rel.user2@example.com", name="Second User")

        booking_a = book_tickets(db, user.id, event_one.id, 2)
        booking_b = book_tickets(db, user.id, event_two.id, 3)
        booking_c = book_tickets(db, second_user.id, event_one.id, 1)

        db.refresh(user)
        db.refresh(event_one)

        assert len(user.bookings) == 2
        assert {b.id for b in user.bookings} == {booking_a.id, booking_b.id}
        assert len(event_one.bookings) == 2
        assert {b.id for b in event_one.bookings} == {booking_a.id, booking_c.id}
        assert booking_a.user.id == user.id
        assert booking_a.event.id == event_one.id


def test_foreign_key_constraints_enforced_in_sqlite(db_session_factory):
    """Inserting a booking with invalid user_id or event_id fails with IntegrityError."""
    with db_session_factory() as db:
        user = _create_user(db)
        event = _create_event(db)

        bad_user_booking = Booking(
            user_id=99999,
            event_id=event.id,
            tickets=1,
            price_per_ticket_at_booking=50.0,
            total_price=50.0,
            status="confirmed",
        )
        db.add(bad_user_booking)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        bad_event_booking = Booking(
            user_id=user.id,
            event_id=99999,
            tickets=1,
            price_per_ticket_at_booking=50.0,
            total_price=50.0,
            status="confirmed",
        )
        db.add(bad_event_booking)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()


def test_unique_email_and_event_code_constraints(db_session_factory):
    """Duplicate User.email and Event.event_code are rejected at database level."""
    with db_session_factory() as db:
        _create_user(db, email="unique@example.com")
        db.add(
            User(
                name="Another",
                email="unique@example.com",
                hashed_password="hash",
                role="user",
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        _create_event(db, event_code="EVT-UNIQ-DB")
        db.add(
            Event(
                event_code="EVT-UNIQ-DB",
                name="Duplicate Code",
                venue="Venue",
                category="concert",
                date_time=(datetime.now(timezone.utc) + timedelta(days=5)).replace(
                    tzinfo=None
                ),
                ticket_price=10.0,
                available_seats=10,
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()


def test_check_constraints_for_seats_price_tickets_and_status(db_session_factory):
    """Check constraints block negative seats/prices, non-positive tickets, and bad status."""
    with db_session_factory() as db:
        user = _create_user(db)
        event = _create_event(db, available_seats=10, ticket_price=25.0)

        db.add(
            Event(
                event_code="EVT-NEG-SEATS",
                name="Negative Seats",
                venue="Hall",
                category="concert",
                date_time=(datetime.now(timezone.utc) + timedelta(days=5)).replace(
                    tzinfo=None
                ),
                ticket_price=20.0,
                available_seats=-1,
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        db.add(
            Event(
                event_code="EVT-NEG-PRICE",
                name="Negative Price",
                venue="Hall",
                category="concert",
                date_time=(datetime.now(timezone.utc) + timedelta(days=5)).replace(
                    tzinfo=None
                ),
                ticket_price=-5.0,
                available_seats=10,
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        db.add(
            Booking(
                user_id=user.id,
                event_id=event.id,
                tickets=0,
                price_per_ticket_at_booking=25.0,
                total_price=0.0,
                status="confirmed",
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        db.add(
            Booking(
                user_id=user.id,
                event_id=event.id,
                tickets=2,
                price_per_ticket_at_booking=25.0,
                total_price=50.0,
                status="pending",
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()


def test_booking_transaction_rolls_back_seat_update_on_failure(db_session_factory):
    """If booking insert fails (e.g. invalid user FK), seat decrement is rolled back."""
    with db_session_factory() as db:
        event = _create_event(db, event_code="EVT-ROLLBACK", available_seats=10)

        with pytest.raises(IntegrityError):
            book_tickets(db, user_id=99999, event_id=event.id, tickets=4)

        db.expire_all()
        refreshed = db.query(Event).filter(Event.id == event.id).first()
        assert refreshed is not None
        assert refreshed.available_seats == 10
        assert db.query(Booking).filter(Booking.event_id == event.id).count() == 0


def test_simultaneous_booking_requests_prevent_overselling(db_session_factory):
    """Concurrent bookings never oversell or drive available_seats negative."""
    with db_session_factory() as db:
        user = _create_user(db, email="concurrent@example.com")
        event = _create_event(db, event_code="EVT-CONC", available_seats=5)
        user_id = user.id
        event_id = event.id

    def attempt_booking(_idx: int) -> str:
        with db_session_factory() as thread_db:
            try:
                book_tickets(thread_db, user_id=user_id, event_id=event_id, tickets=2)
                return "success"
            except InsufficientSeatsError:
                return "rejected"

    with ThreadPoolExecutor(max_workers=4) as executor:
        outcomes = list(executor.map(attempt_booking, range(4)))

    assert outcomes.count("success") == 2
    assert outcomes.count("rejected") == 2

    with db_session_factory() as db:
        refreshed_event = db.query(Event).filter(Event.id == event_id).first()
        assert refreshed_event is not None
        assert refreshed_event.available_seats == 1
        assert refreshed_event.available_seats >= 0
        assert db.query(Booking).filter(Booking.event_id == event_id).count() == 2


def test_simultaneous_cancellations_restore_seats_only_once(db_session_factory):
    """Concurrent cancellation attempts on one booking restore seats exactly once."""
    with db_session_factory() as db:
        user = _create_user(db, email="cancel.conc@example.com")
        event = _create_event(db, event_code="EVT-CANCEL-CONC", available_seats=10)
        booking = book_tickets(db, user_id=user.id, event_id=event.id, tickets=4)
        user_id = user.id
        event_id = event.id
        booking_id = booking.id

    def attempt_cancel(_idx: int) -> str:
        with db_session_factory() as thread_db:
            try:
                cancel_booking(thread_db, user_id=user_id, booking_id=booking_id)
                return "cancelled"
            except BookingAlreadyCancelledError:
                return "already_cancelled"

    with ThreadPoolExecutor(max_workers=3) as executor:
        outcomes = list(executor.map(attempt_cancel, range(3)))

    assert outcomes.count("cancelled") == 1
    assert outcomes.count("already_cancelled") == 2

    with db_session_factory() as db:
        refreshed_event = db.query(Event).filter(Event.id == event_id).first()
        refreshed_booking = db.query(Booking).filter(Booking.id == booking_id).first()
        assert refreshed_event is not None
        assert refreshed_booking is not None
        assert refreshed_booking.status == "cancelled"
        assert refreshed_event.available_seats == 10


def test_normalize_database_url_supports_postgres_and_sqlite():
    """PostgreSQL URLs normalize to psycopg v3 while SQLite URLs stay unchanged."""
    from app.database import normalize_database_url

    assert (
        normalize_database_url("postgres://user:pass@host:5432/db")
        == "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert (
        normalize_database_url("postgresql://user:pass@host:5432/db")
        == "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert (
        normalize_database_url("postgresql+psycopg://user:pass@host:5432/db")
        == "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert (
        normalize_database_url("sqlite:///./event_booking.db")
        == "sqlite:///./event_booking.db"
    )
