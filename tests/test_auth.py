from app.helpers.auth import (
    authenticate_user,
    create_access_token,
    get_user,
    hash_password,
    verify_password,
)


def test_register_normalizes_email_and_hides_password(client):
    response = client.post(
        "/auth/register",
        json={"name": "Ada", "email": "ADA@Example.com", "password": "secret"},
    )

    assert response.status_code == 201
    assert response.json() == {
        "status": True,
        "name": "Ada",
        "email": "ada@example.com",
    }
    assert "hashed_password" not in response.json()


def test_register_rejects_duplicate_email(client, user):
    response = client.post(
        "/auth/register",
        json={"name": "Another User", "email": "USER@example.com", "password": "secret"},
    )

    assert response.status_code == 409


def test_register_rejects_invalid_email(client):
    response = client.post(
        "/auth/register",
        json={"name": "Ada", "email": "not-an-email", "password": "secret"},
    )
    assert response.status_code == 422


def test_login_returns_bearer_token(client, user, auth_settings):
    response = client.post(
        "/auth/login",
        data={"username": " USER@example.com ", "password": "correct-password"},
    )

    assert response.status_code == 200
    assert response.json()["status"] is True
    assert response.json()["token_type"] == "Bearer"
    assert response.json()["access_token"]


def test_login_rejects_wrong_password(client, user, auth_settings):
    response = client.post(
        "/auth/login",
        data={"username": user.email, "password": "wrong-password"},
    )
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_login_rejects_unknown_user(client, auth_settings):
    response = client.post(
        "/auth/login",
        data={"username": "missing@example.com", "password": "secret"},
    )
    assert response.status_code == 401


def test_password_hash_round_trip():
    hashed = hash_password("secret")
    assert hashed != "secret"
    assert verify_password("secret", hashed)
    assert not verify_password("incorrect", hashed)


def test_password_helpers_require_pepper(monkeypatch):
    import app.helpers.auth as auth_helpers

    monkeypatch.setattr(auth_helpers, "PEPPER_SECRET", None)
    try:
        hash_password("secret")
    except ValueError as exc:
        assert str(exc) == "Pepper not set"
    else:
        raise AssertionError("hash_password should reject a missing pepper")

    try:
        verify_password("secret", "unused")
    except ValueError as exc:
        assert str(exc) == "Pepper not set"
    else:
        raise AssertionError("verify_password should reject a missing pepper")


def test_get_user_and_authenticate_user(db_session, user):
    assert get_user(db_session, user.email).id == user.id
    assert authenticate_user(db_session, user.email, "correct-password").id == user.id
    assert authenticate_user(db_session, user.email, "wrong-password") is False
    assert authenticate_user(db_session, "missing@example.com", "secret") is False


def test_create_access_token_has_subject_and_expiry(auth_settings):
    import jwt

    token = create_access_token({"sub": "user@example.com"})
    payload = jwt.decode(
        token,
        "test-jwt-secret-key-long-enough-for-hs256",
        algorithms=["HS256"],
    )
    assert payload["sub"] == "user@example.com"
    assert isinstance(payload["exp"], int)
