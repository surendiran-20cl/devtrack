import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Keep tests runnable without a developer secret; this value is only for tests.
if not os.environ.get("DEVTRACK_SESSION_SECRET"):
    os.environ["DEVTRACK_SESSION_SECRET"] = (
        "devtrack-test-only-session-secret-do-not-use-in-production"
    )

from app.database import Base, get_db
from app.main import app
from app.models import User


@pytest.fixture
def client():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autocommit=False,
        autoflush=False,
    )
    Base.metadata.create_all(bind=test_engine)
    app.state.testing_session_local = TestingSessionLocal

    def override_get_db():
        database = TestingSessionLocal()
        try:
            yield database
        finally:
            database.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()
        del app.state.testing_session_local


@pytest.fixture
def saved_user(client):
    database = app.state.testing_session_local()
    try:
        user = User(
            username="existing",
            email="existing@example.com",
            hashed_password="hash",
        )
        database.add(user)
        database.commit()
    finally:
        database.close()
    return client
