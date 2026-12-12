"""Tests for user login endpoint (`POST /api/auth/login`)."""

import time

import pytest
from jose import jwt

from tests.test_auth import REGISTER_URL, _valid_registration_payload, client  # noqa: F401

LOGIN_URL = "/api/auth/login"


@pytest.fixture()
def registered_user(client):
    """Register a user and return both credentials and created user metadata."""
    payload = _valid_registration_payload(
        name="Alice Johnson",
        email="alice.login@example.com",
        password="StrongPass123!",
    )
    response = client.post(REGISTER_URL, json=payload)
    assert response.status_code == 201
    return {
        "user": response.json(),
        "email": payload["email"],
        "password": payload["password"],
    }


def test_login_valid_credentials_returns_200(client, registered_user):
    """Logging in with valid email and password returns HTTP 200."""
    response = client.post(
        LOGIN_URL,
        json={
            "email": registered_user["email"],
            "password": registered_user["password"],
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data.get("token_type", "").lower() == "bearer"
    assert isinstance(data.get("access_token"), str)
    assert len(data["access_token"]) > 0


def test_login_incorrect_password_returns_401(client, registered_user):
    """Logging in with a wrong password is rejected with HTTP 401."""
    response = client.post(
        LOGIN_URL,
        json={
            "email": registered_user["email"],
            "password": "WrongPassword999!",
        },
    )

    assert response.status_code == 401
    assert "detail" in response.json()


def test_login_unregistered_email_returns_401(client):
    """Logging in with an email that does not exist is rejected with HTTP 401."""
    response = client.post(
        LOGIN_URL,
        json={
            "email": "nobody@example.com",
            "password": "SomePassword123!",
        },
    )

    assert response.status_code == 401
    assert "detail" in response.json()


def test_login_missing_email_returns_422(client):
    """Login request without an email field fails validation with HTTP 422."""
    response = client.post(
        LOGIN_URL,
        json={"password": "StrongPass123!"},
    )

    assert response.status_code == 422


def test_login_missing_password_returns_422(client):
    """Login request without a password field fails validation with HTTP 422."""
    response = client.post(
        LOGIN_URL,
        json={"email": "alice.login@example.com"},
    )

    assert response.status_code == 422


def test_login_returns_valid_jwt_access_token(client, registered_user):
    """Successful login issues a well-formed JWT with expected header and claims."""
    response = client.post(
        LOGIN_URL,
        json={
            "email": registered_user["email"],
            "password": registered_user["password"],
        },
    )

    assert response.status_code == 200
    data = response.json()
    token = data.get("access_token")
    assert isinstance(token, str)

    parts = token.split(".")
    assert len(parts) == 3
    assert all(parts)

    header = jwt.get_unverified_header(token)
    assert header.get("alg") == "HS256"

    claims = jwt.get_unverified_claims(token)
    assert claims.get("sub") in {
        registered_user["email"],
        str(registered_user["user"]["id"]),
    }
    assert isinstance(claims.get("exp"), (int, float))
    assert claims["exp"] > time.time()


def test_login_never_exposes_password_in_response(client, registered_user):
    """Neither the plain-text password nor its hash may appear in login responses."""
    response = client.post(
        LOGIN_URL,
        json={
            "email": registered_user["email"],
            "password": registered_user["password"],
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert "password" not in data
    assert "hashed_password" not in data
    if isinstance(data.get("user"), dict):
        assert "password" not in data["user"]
        assert "hashed_password" not in data["user"]
    assert registered_user["password"] not in response.text
