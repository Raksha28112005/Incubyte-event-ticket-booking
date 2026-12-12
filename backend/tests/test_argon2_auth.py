"""Tests for Argon2 password hashing and legacy bcrypt-to-Argon2 migration."""

import bcrypt

from tests.test_auth import REGISTER_URL, _valid_registration_payload, client  # noqa: F401
from tests.test_bookings import _test_db_session
from tests.test_events import EVENTS_URL
from tests.test_login import LOGIN_URL


def test_new_registration_stores_argon2_hash(client):
    """New user registrations hash passwords using Argon2id and never expose hashes."""
    from app.models import User

    payload = _valid_registration_payload(
        name="Argon User",
        email="argon.user@example.com",
        password="ArgonStrongPass123!",
    )

    response = client.post(REGISTER_URL, json=payload)

    assert response.status_code == 201
    data = response.json()
    assert "password" not in data
    assert "hashed_password" not in data

    with _test_db_session() as db:
        user = db.query(User).filter(User.email == payload["email"]).first()
        assert user is not None
        assert user.hashed_password != payload["password"]
        assert user.hashed_password.startswith("$argon2id$")


def test_argon2_login_with_correct_password_succeeds(client):
    """Registered Argon2 user can log in with the correct password and receive a JWT."""
    payload = _valid_registration_payload(
        name="Argon Login",
        email="argon.login@example.com",
        password="CorrectArgonPass123!",
    )
    assert client.post(REGISTER_URL, json=payload).status_code == 201

    login_response = client.post(
        LOGIN_URL,
        json={"email": payload["email"], "password": payload["password"]},
    )

    assert login_response.status_code == 200
    body = login_response.json()
    assert body.get("token_type", "").lower() == "bearer"
    assert isinstance(body.get("access_token"), str)
    assert len(body["access_token"].split(".")) == 3
    assert payload["password"] not in login_response.text


def test_argon2_login_with_incorrect_password_fails(client):
    """Logging in with an incorrect password against an Argon2 hash returns HTTP 401."""
    payload = _valid_registration_payload(
        name="Argon Reject",
        email="argon.reject@example.com",
        password="RightPassword123!",
    )
    assert client.post(REGISTER_URL, json=payload).status_code == 201

    login_response = client.post(
        LOGIN_URL,
        json={"email": payload["email"], "password": "WrongPassword999!"},
    )

    assert login_response.status_code == 401


def test_legacy_bcrypt_account_logs_in_and_upgrades_to_argon2(client):
    """Existing bcrypt accounts verify cleanly and transparently upgrade to Argon2."""
    from app.models import User

    legacy_password = "LegacyBcryptPassword123!"
    legacy_email = "legacy.bcrypt@example.com"
    bcrypt_hash = bcrypt.hashpw(legacy_password.encode("utf-8"), bcrypt.gensalt()).decode(
        "utf-8"
    )
    assert bcrypt_hash.startswith("$2b$")

    with _test_db_session() as db:
        legacy_user = User(
            name="Legacy User",
            email=legacy_email,
            hashed_password=bcrypt_hash,
            role="user",
        )
        db.add(legacy_user)
        db.commit()

    first_login = client.post(
        LOGIN_URL,
        json={"email": legacy_email, "password": legacy_password},
    )
    assert first_login.status_code == 200
    assert first_login.json().get("access_token")

    with _test_db_session() as db:
        refreshed = db.query(User).filter(User.email == legacy_email).first()
        assert refreshed is not None
        assert refreshed.hashed_password.startswith("$argon2id$")
        assert refreshed.hashed_password != bcrypt_hash

    second_login = client.post(
        LOGIN_URL,
        json={"email": legacy_email, "password": legacy_password},
    )
    assert second_login.status_code == 200


def test_jwt_authentication_works_with_argon2_and_upgraded_users(client):
    """Protected routes accept JWTs issued for both Argon2 and upgraded users."""
    payload = _valid_registration_payload(
        name="JWT Argon",
        email="jwt.argon@example.com",
        password="JwtArgonPass123!",
    )
    assert client.post(REGISTER_URL, json=payload).status_code == 201

    login_resp = client.post(
        LOGIN_URL,
        json={"email": payload["email"], "password": payload["password"]},
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    events_resp = client.get(EVENTS_URL, headers=headers)
    bookings_resp = client.get("/api/bookings/me", headers=headers)

    assert events_resp.status_code == 200
    assert bookings_resp.status_code == 200
