"""Authentication and user account business logic."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    hash_password,
    verify_and_update_password,
)
from app.models import User
from app.schemas import UserCreate


class DuplicateEmailError(Exception):
    """Raised when attempting to register with an email that already exists."""


class InvalidCredentialsError(Exception):
    """Raised when login credentials do not match an active user."""


def register_user(db: Session, user_data: UserCreate) -> User:
    """Create a new user with an Argon2id password hash and persist it."""
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user is not None:
        raise DuplicateEmailError("A user with this email already exists.")

    user = User(
        name=user_data.name,
        email=user_data.email,
        hashed_password=hash_password(user_data.password),
        role="user",
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateEmailError("A user with this email already exists.") from exc

    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User:
    """Verify credentials and upgrade legacy bcrypt hashes to Argon2id on login."""
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise InvalidCredentialsError("Invalid email or password.")

    is_valid, upgraded_hash = verify_and_update_password(
        password, user.hashed_password
    )
    if not is_valid:
        raise InvalidCredentialsError("Invalid email or password.")

    if upgraded_hash is not None:
        user.hashed_password = upgraded_hash
        db.commit()
        db.refresh(user)

    return user


def create_user_access_token(user: User) -> str:
    """Build a signed JWT access token containing standard user claims."""
    return create_access_token(
        subject=str(user.id),
        extra_claims={
            "user_id": user.id,
            "email": user.email,
            "role": user.role,
        },
    )
