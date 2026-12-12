"""Pydantic request and response schemas for the Event Ticket Booking System."""

import re
from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, StrictInt, computed_field, field_validator

EMAIL_REGEX = re.compile(
    r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$"
)


def _normalize_and_validate_email(value: str) -> str:
    """Strip, lowercase, and validate an email address string."""
    normalized = value.strip().lower()
    if not EMAIL_REGEX.match(normalized):
        raise ValueError("Invalid email address format.")
    return normalized


def _validate_non_blank(value: str, field_name: str) -> str:
    """Reject strings that contain only whitespace."""
    if not value.strip():
        raise ValueError(f"{field_name} must not be empty.")
    return value


def _ensure_utc(dt: datetime) -> datetime:
    """Normalize naive or offset datetimes to timezone-aware UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class APIBaseSchema(BaseModel):
    """Base Pydantic schema with ORM attribute support enabled."""

    model_config = ConfigDict(from_attributes=True)


class UserCreate(BaseModel):
    """Payload for registering a new user."""

    name: str = Field(..., min_length=1, max_length=255)
    email: str = Field(..., max_length=255)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        """Ensure user name is not blank."""
        return _validate_non_blank(value, "Name").strip()

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        """Normalize and validate email format."""
        return _normalize_and_validate_email(value)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        """Ensure password is not blank whitespace."""
        return _validate_non_blank(value, "Password")


class UserLogin(BaseModel):
    """Payload for authenticating an existing user."""

    email: str = Field(..., max_length=255)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        """Normalize and validate email format."""
        return _normalize_and_validate_email(value)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        """Ensure password is not blank whitespace."""
        return _validate_non_blank(value, "Password")


class UserResponse(APIBaseSchema):
    """Public representation of a registered user."""

    id: int
    name: str
    email: str
    role: str


class TokenResponse(BaseModel):
    """JWT access token response returned upon successful login."""

    access_token: str
    token_type: str = "bearer"


class EventCreate(BaseModel):
    """Payload for creating a new upcoming event."""

    event_code: str = Field(..., min_length=1, max_length=100)
    name: str = Field(..., min_length=1, max_length=255)
    description: str = Field(default="", max_length=1000)
    venue: str = Field(..., min_length=1, max_length=255)
    category: str = Field(..., min_length=1, max_length=100)
    date_time: datetime
    ticket_price: float = Field(..., ge=0)
    available_seats: StrictInt = Field(..., gt=0)

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str) -> str:
        """Trim surrounding whitespace from optional event description."""
        return value.strip()

    @field_validator("event_code", "name", "venue", "category")
    @classmethod
    def validate_non_empty_text(cls, value: str, info) -> str:
        """Strip surrounding whitespace and reject blank text fields."""
        return _validate_non_blank(value, info.field_name).strip()

    @field_validator("date_time")
    @classmethod
    def validate_future_date_time(cls, value: datetime) -> datetime:
        """Reject events scheduled in the past."""
        utc_dt = _ensure_utc(value)
        if utc_dt <= datetime.now(timezone.utc):
            raise ValueError("Event date_time must be in the future.")
        return utc_dt


class EventUpdate(BaseModel):
    """Payload for updating an existing event's details."""

    event_code: str | None = Field(default=None, min_length=1, max_length=100)
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    venue: str | None = Field(default=None, min_length=1, max_length=255)
    category: str | None = Field(default=None, min_length=1, max_length=100)
    date_time: datetime | None = None
    ticket_price: float | None = Field(default=None, ge=0)
    available_seats: StrictInt | None = Field(default=None, ge=0)

    @field_validator("description")
    @classmethod
    def normalize_optional_description(cls, value: str | None) -> str | None:
        """Trim surrounding whitespace when description is supplied."""
        return value.strip() if value is not None else None

    @field_validator("event_code", "name", "venue", "category")
    @classmethod
    def validate_optional_text(cls, value: str | None, info) -> str | None:
        """Strip whitespace and reject blank strings when supplied."""
        if value is None:
            return None
        return _validate_non_blank(value, info.field_name).strip()

    @field_validator("date_time")
    @classmethod
    def validate_optional_future_date_time(
        cls, value: datetime | None
    ) -> datetime | None:
        """Reject past datetimes when updating an event schedule."""
        if value is None:
            return None
        utc_dt = _ensure_utc(value)
        if utc_dt <= datetime.now(timezone.utc):
            raise ValueError("Event date_time must be in the future.")
        return utc_dt


class AddSeatsRequest(BaseModel):
    """Payload for adding seats to an event."""

    seats: StrictInt = Field(..., gt=0)


class EventResponse(APIBaseSchema):
    """Public representation of an event."""

    id: int
    event_code: str
    name: str
    description: str = ""
    venue: str
    category: str
    date_time: datetime
    ticket_price: float
    available_seats: int

    @field_validator("date_time", mode="before")
    @classmethod
    def normalize_output_datetime(cls, value: datetime) -> datetime:
        """Ensure serialized event datetimes carry explicit UTC timezone info."""
        if isinstance(value, datetime):
            return _ensure_utc(value)
        return value


class BookingCreate(BaseModel):
    """Payload for booking one or more tickets for an event."""

    tickets: StrictInt = Field(..., ge=1)


class BookingResponse(APIBaseSchema):
    """Public representation of a ticket booking."""

    id: int
    user_id: int
    event_id: int
    tickets: int
    price_per_ticket_at_booking: float
    total_price: float
    status: str
    created_at: datetime

    @field_validator("created_at", mode="before")
    @classmethod
    def normalize_created_at(cls, value: datetime) -> datetime:
        """Ensure serialized booking timestamps carry explicit UTC timezone info."""
        if isinstance(value, datetime):
            return _ensure_utc(value)
        return value

    @computed_field
    @property
    def booked_at(self) -> datetime:
        """Expose booking timestamp under the API contract's booked_at key."""
        return self.created_at
