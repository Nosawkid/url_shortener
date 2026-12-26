from uuid import uuid4
from unittest.mock import Mock
from app.redis_client import get_redis
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.database import engine, get_db
from app.main import app


if engine.url.database != "uri_shortener_test":
    raise RuntimeError(
        "Tests must use the isolated uri_shortener_test database. Set DATABASE_URL "
        "to postgresql://postgres:test-only-password@localhost:5434/uri_shortener_test."
    )


@pytest.fixture
def db_session():
    """Give each test an outer transaction that route commits cannot persist."""
    connection = engine.connect()
    transaction = connection.begin()
    test_session_factory = sessionmaker(
        bind=connection,
        autoflush=False,
        join_transaction_mode="create_savepoint",
    )
    session = test_session_factory()
    try:
        yield session
    finally:
        session.close()
        if transaction.is_active:
            transaction.rollback()
        connection.close()


@pytest.fixture
def client(db_session):
    def override_get_db():
        # A distinct Session per request; both use the test's rollback transaction.
        request_session = Session(
            bind=db_session.connection(),
            autoflush=False,
            join_transaction_mode="create_savepoint",
        )
        try:
            yield request_session
        finally:
            request_session.close()

    app.dependency_overrides[get_db] = override_get_db
    cache = Mock()
    cache.get.return_value = None
    app.dependency_overrides[get_redis] = lambda: cache
    try:
        with TestClient(app, client=(uuid4().hex, 50000)) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_redis, None)


@pytest.fixture
def user(db_session):
    from app.helpers.auth import hash_password
    from app.models.users import Users

    record = Users(
        name="Test User",
        email="user@example.com",
        hashed_password=hash_password("correct-password"),
    )
    db_session.add(record)
    db_session.flush()
    return record


@pytest.fixture
def auth_settings(monkeypatch):
    import app.helpers.auth as auth_helpers
    import app.routes.auth as auth_routes

    monkeypatch.setattr(
        auth_helpers, "JWT_SECRET", "test-jwt-secret-key-long-enough-for-hs256"
    )
    monkeypatch.setattr(auth_helpers, "JWT_ALGORITHM", "HS256")
    monkeypatch.setattr(auth_helpers, "SECRET_KEY_EXPIRY_MINUTES", 30)
    monkeypatch.setattr(auth_routes, "SECRET_KEY_EXPIRY_MINUTES", "30")


@pytest.fixture
def token(user, auth_settings):
    from app.helpers.auth import create_access_token

    return create_access_token({"sub": user.email})
