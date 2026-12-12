r"""Development-only script to seed 5 sample upcoming events into SQLite.

Usage (from the `backend/` directory):
    .\.venv\Scripts\python.exe scripts/seed_events.py
"""

from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import sys

# Allow running directly as `python scripts/seed_events.py` from `backend/`.
BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.database import Base, DATABASE_URL, SessionLocal, engine
from app.models import Event
from app.schemas import EventCreate
from app.services.event_service import DuplicateEventCodeError, create_event


def _ensure_development_environment() -> None:
    """Abort if executed against a production or unsupported database environment."""
    env_name = os.getenv("APP_ENV", os.getenv("ENVIRONMENT", "development")).lower()
    if env_name == "production":
        raise RuntimeError(
            "Refusing to run development seed script in a production environment."
        )
    if not (
        DATABASE_URL.startswith("sqlite")
        or DATABASE_URL.startswith("postgresql")
    ):
        raise RuntimeError(
            "Development seed script only supports SQLite or PostgreSQL databases."
        )


def _sample_events() -> list[dict]:
    """Build 5 sample upcoming events across diverse categories."""
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    return [
        {
            "event_code": "EVT-CONF-2027-01",
            "name": "Incubyte Cloud & AI Summit 2027",
            "description": (
                "Full-day technology conference covering distributed architectures, "
                "applied AI engineering, and clean code practices."
            ),
            "venue": "Bengaluru International Convention Centre",
            "category": "conference",
            "date_time": now + timedelta(days=14, hours=4),
            "ticket_price": 149.0,
            "available_seats": 250,
        },
        {
            "event_code": "EVT-CONC-2027-02",
            "name": "Midnight Indie & Symphony Live",
            "description": (
                "An open-air live music concert blending indie rock ensembles "
                "with a 30-piece orchestral arrangement."
            ),
            "venue": "Mumbai Jio World Garden",
            "category": "concert",
            "date_time": now + timedelta(days=21, hours=14),
            "ticket_price": 79.5,
            "available_seats": 400,
        },
        {
            "event_code": "EVT-SPRT-2027-03",
            "name": "Premier T20 Floodlight Clash",
            "description": (
                "High-energy evening T20 cricket showdown featuring top "
                "franchises under stadium floodlights."
            ),
            "venue": "Wankhede Stadium, Mumbai",
            "category": "sports",
            "date_time": now + timedelta(days=28, hours=13),
            "ticket_price": 55.0,
            "available_seats": 800,
        },
        {
            "event_code": "EVT-THTR-2027-04",
            "name": "The Glass Orchestra — Stage Play",
            "description": (
                "Acclaimed contemporary theatre performance exploring music, "
                "memory, and human resilience."
            ),
            "venue": "NCPA Jamshed Bhabha Theatre, Mumbai",
            "category": "theatre",
            "date_time": now + timedelta(days=35, hours=12),
            "ticket_price": 65.0,
            "available_seats": 180,
        },
        {
            "event_code": "EVT-WKSP-2027-05",
            "name": "FastAPI & TDD Production Workshop",
            "description": (
                "Hands-on developer workshop on test-driven API design, "
                "SQLAlchemy transactions, and JWT security."
            ),
            "venue": "Pune Innovation Hub",
            "category": "workshop",
            "date_time": now + timedelta(days=42, hours=5),
            "ticket_price": 95.0,
            "available_seats": 60,
        },
    ]


def seed_sample_events() -> tuple[int, int]:
    """Insert sample events idempotently; returns (inserted_count, skipped_count)."""
    _ensure_development_environment()
    Base.metadata.create_all(bind=engine)

    inserted = 0
    skipped = 0

    with SessionLocal() as db:
        for item in _sample_events():
            validated = EventCreate(**item)
            existing = (
                db.query(Event)
                .filter(Event.event_code == validated.event_code)
                .first()
            )
            if existing is not None:
                skipped += 1
                continue

            try:
                create_event(db, validated)
                inserted += 1
            except DuplicateEventCodeError:
                skipped += 1

    return inserted, skipped


if __name__ == "__main__":
    created_count, skipped_count = seed_sample_events()
    print(
        f"Seed complete: {created_count} event(s) inserted, "
        f"{skipped_count} existing event(s) skipped."
    )
