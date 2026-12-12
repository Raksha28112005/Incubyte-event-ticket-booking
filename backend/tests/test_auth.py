"""Tests for user registration endpoint (`POST /api/auth/register`)."""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

REGISTER_URL = "/api/auth/register"


@pytest.fixture()
def client(tmp_path):
    """Provide a TestClient backed by an isolated test database (SQLite or TEST_DATABASE_URL)."""
    from app.database import Base, get_db, normalize_database_url
    from app.main import app

    test_db_url = os.getenv("TEST_DATABASE_URL", "").strip()
    if test_db_url:
        engine = create_engine(normalize_database_url(test_db_url), pool_pre_ping=True)
        Base.metadata.drop_all(bind=engine)
    else:
        test_db_path = tmp_path / "test_auth.db"
        engine = create_engine(
            f"sqlite:///{test_db_path}",
            connect_args={"check_same_thread": False},
        )
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def _valid_registration_payload(
    name: str = "Alice Johnson",
    email: str = "alice@example.com",
    password: str = "StrongPass123!",
) -> dict[str, str]:
    """Build a valid user registration request payload."""
    return {
        "name": name,
        "email": email,
        "password": password,
    }


def test_register_user_success(client):
    """Registering with valid details creates a user and hides password fields."""
    payload = _valid_registration_payload()

    response = client.post(REGISTER_URL, json=payload)

    assert response.status_code == 201
    data = response.json()
    assert isinstance(data.get("id"), int)
    assert data["name"] == payload["name"]
    assert data["email"] == payload["email"]
    assert data["role"] == "user"
    assert "password" not in data
    assert "hashed_password" not in data


def test_register_duplicate_email_rejected(client):
    """Registering a second user with an existing email is rejected."""
    payload = _valid_registration_payload(email="duplicate@example.com")

    first_response = client.post(REGISTER_URL, json=payload)
    assert first_response.status_code == 201

    second_payload = _valid_registration_payload(
        name="Bob Smith",
        email="duplicate@example.com",
        password="AnotherPass456!",
    )
    second_response = client.post(REGISTER_URL, json=second_payload)

    assert second_response.status_code in (400, 409)
    error_detail = second_response.json().get("detail", "")
    assert "email" in str(error_detail).lower() or "already" in str(error_detail).lower()


@pytest.mark.parametrize(
    "incomplete_payload",
    [
        {},
        {"email": "alice@example.com", "password": "StrongPass123!"},
        {"name": "Alice Johnson", "password": "StrongPass123!"},
        {"name": "Alice Johnson", "email": "alice@example.com"},
    ],
    ids=[
        "empty_payload",
        "missing_name",
        "missing_email",
        "missing_password",
    ],
)
def test_register_missing_required_fields_rejected(client, incomplete_payload):
    """Requests missing any required registration field fail validation."""
    response = client.post(REGISTER_URL, json=incomplete_payload)

    assert response.status_code == 422


@pytest.mark.parametrize(
    "invalid_email",
    [
        "not-an-email",
        "alice@",
        "@example.com",
        "alice@invalid",
        "alice smith@example.com",
    ],
)
def test_register_invalid_email_rejected(client, invalid_email):
    """Requests with a malformed email address are rejected with 422."""
    payload = _valid_registration_payload(email=invalid_email)

    response = client.post(REGISTER_URL, json=payload)

    assert response.status_code == 422
