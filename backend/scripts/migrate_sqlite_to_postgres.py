r"""Safely migrate all users, events, and bookings from SQLite to PostgreSQL.

This script is read-only against the source SQLite database and idempotent against
the target PostgreSQL database (preserving primary keys and resetting sequences).

Usage (from `backend/`):
    $env:DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/event_booking"
    .\.venv\Scripts\python.exe scripts/migrate_sqlite_to_postgres.py
"""

import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.database import Base, DATABASE_URL, normalize_database_url
from app.models import Booking, Event, User


def _ensure_utc_aware(dt: datetime) -> datetime:
    """Convert naive SQLite timestamps into timezone-aware UTC datetimes."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _reset_postgres_sequences(pg_session) -> None:
    """Synchronize PostgreSQL serial/identity sequences after explicit-ID inserts."""
    for table_name in ("users", "events", "bookings"):
        pg_session.execute(
            text(
                f"SELECT setval(pg_get_serial_sequence('{table_name}', 'id'), "
                f"COALESCE((SELECT MAX(id) FROM {table_name}), 1), "
                f"(SELECT COUNT(*) > 0 FROM {table_name}))"
            )
        )


def migrate_data(source_sqlite_path: Path, target_url: str) -> dict[str, dict[str, int]]:
    """Copy users, events, and bookings from SQLite to PostgreSQL idempotently."""
    if not source_sqlite_path.exists():
        raise FileNotFoundError(f"Source SQLite database not found: {source_sqlite_path}")

    normalized_target = normalize_database_url(target_url)
    if not normalized_target.startswith("postgresql"):
        raise ValueError(
            "Target DATABASE_URL must point to PostgreSQL "
            "(e.g. postgresql+psycopg://user:pass@host:5432/dbname)."
        )

    source_engine = create_engine(
        f"sqlite:///{source_sqlite_path}",
        connect_args={"check_same_thread": False},
    )
    target_engine = create_engine(normalized_target, pool_pre_ping=True)

    Base.metadata.create_all(bind=target_engine)

    SourceSession = sessionmaker(autocommit=False, autoflush=False, bind=source_engine)
    TargetSession = sessionmaker(autocommit=False, autoflush=False, bind=target_engine)

    summary: dict[str, dict[str, int]] = {}

    try:
        with SourceSession() as src, TargetSession() as dst:
            src_users = src.query(User).order_by(User.id.asc()).all()
            src_events = src.query(Event).order_by(Event.id.asc()).all()
            src_bookings = src.query(Booking).order_by(Booking.id.asc()).all()

            existing_user_ids = {row[0] for row in dst.query(User.id).all()}
            existing_event_ids = {row[0] for row in dst.query(Event.id).all()}
            existing_booking_ids = {row[0] for row in dst.query(Booking.id).all()}

            inserted_users = 0
            for u in src_users:
                if u.id in existing_user_ids:
                    continue
                dst.add(
                    User(
                        id=u.id,
                        name=u.name,
                        email=u.email,
                        hashed_password=u.hashed_password,
                        role=u.role,
                    )
                )
                inserted_users += 1

            inserted_events = 0
            for ev in src_events:
                if ev.id in existing_event_ids:
                    continue
                dst.add(
                    Event(
                        id=ev.id,
                        event_code=ev.event_code,
                        name=ev.name,
                        description=ev.description,
                        venue=ev.venue,
                        category=ev.category,
                        date_time=_ensure_utc_aware(ev.date_time),
                        ticket_price=ev.ticket_price,
                        available_seats=ev.available_seats,
                    )
                )
                inserted_events += 1

            dst.flush()

            inserted_bookings = 0
            for b in src_bookings:
                if b.id in existing_booking_ids:
                    continue
                dst.add(
                    Booking(
                        id=b.id,
                        user_id=b.user_id,
                        event_id=b.event_id,
                        tickets=b.tickets,
                        price_per_ticket_at_booking=b.price_per_ticket_at_booking,
                        total_price=b.total_price,
                        status=b.status,
                        created_at=_ensure_utc_aware(b.created_at),
                    )
                )
                inserted_bookings += 1

            dst.flush()
            _reset_postgres_sequences(dst)
            dst.commit()

            summary = {
                "users": {
                    "source": len(src_users),
                    "inserted": inserted_users,
                    "target_total": dst.query(User).count(),
                },
                "events": {
                    "source": len(src_events),
                    "inserted": inserted_events,
                    "target_total": dst.query(Event).count(),
                },
                "bookings": {
                    "source": len(src_bookings),
                    "inserted": inserted_bookings,
                    "target_total": dst.query(Booking).count(),
                },
            }
    finally:
        source_engine.dispose()
        target_engine.dispose()

    return summary


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Migrate EventPulse data from SQLite to PostgreSQL safely."
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=BACKEND_ROOT / "event_booking.db",
        help="Path to the source SQLite database file.",
    )
    parser.add_argument(
        "--target",
        type=str,
        default=DATABASE_URL,
        help="Target PostgreSQL SQLAlchemy connection URL.",
    )
    args = parser.parse_args()

    result = migrate_data(args.source, args.target)
    for table_name, stats in result.items():
        print(
            f"{table_name}: source={stats['source']}, "
            f"inserted={stats['inserted']}, target_total={stats['target_total']}"
        )


if __name__ == "__main__":
    main()
