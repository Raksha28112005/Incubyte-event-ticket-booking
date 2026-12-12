"""Database configuration, URL normalization, SQLAlchemy base, and session helpers."""

import os
from pathlib import Path
import sqlite3
from collections.abc import Generator
from datetime import datetime, timezone

from dotenv import load_dotenv
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def normalize_database_url(url: str) -> str:
    """Normalize PostgreSQL URLs to use the SQLAlchemy psycopg v3 driver."""
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


DATABASE_URL = normalize_database_url(
    os.getenv("DATABASE_URL", "sqlite:///./event_booking.db")
)

IS_SQLITE = DATABASE_URL.startswith("sqlite")

connect_args = {"check_same_thread": False, "timeout": 30} if IS_SQLITE else {}

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=not IS_SQLITE,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@event.listens_for(Engine, "connect")
def _configure_db_connection(dbapi_connection, _connection_record) -> None:
    """Configure SQLite pragmas and PostgreSQL UTC session timezone."""
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=30000")
        cursor.close()
    elif dbapi_connection.__class__.__module__.startswith("psycopg"):
        with dbapi_connection.cursor() as cursor:
            cursor.execute("SET TIME ZONE 'UTC'")


def _is_sqlite_session(db: Session) -> bool:
    """Return True when the active session is bound to a SQLite dialect."""
    bind = db.get_bind()
    return bind is not None and bind.dialect.name == "sqlite"


def db_utc_now(db: Session) -> datetime:
    """Return current UTC datetime formatted appropriately for the active dialect."""
    now = datetime.now(timezone.utc)
    return now.replace(tzinfo=None) if _is_sqlite_session(db) else now


def to_db_datetime(db: Session, dt: datetime) -> datetime:
    """Normalize a datetime to UTC (naive for SQLite, timezone-aware for PostgreSQL)."""
    utc_dt = (
        dt.replace(tzinfo=timezone.utc)
        if dt.tzinfo is None
        else dt.astimezone(timezone.utc)
    )
    return utc_dt.replace(tzinfo=None) if _is_sqlite_session(db) else utc_dt


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def get_db() -> Generator[Session, None, None]:
    """Yield a SQLAlchemy database session and close it after use."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
