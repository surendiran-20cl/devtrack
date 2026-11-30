import os
import re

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

from app import main
from app.database import Base, get_db
from app.models import User

app = main.app


class CsrfTestClient(TestClient):
    """Test client helper for submitting the same token that forms render."""

    def post_with_csrf(self, url, *, data=None, **kwargs):
        login_page = super().get("/login")
        match = re.search(
            r'<input type="hidden" name="csrf_token" value="([^"]+)"',
            login_page.text,
        )
        if match is None:
            raise AssertionError("The login page did not render a CSRF token")

        form_data = dict(data or {})
        form_data["csrf_token"] = match.group(1)
        return super().post(url, data=form_data, **kwargs)


@pytest.fixture
def client(monkeypatch):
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
    monkeypatch.setattr(main, "engine", test_engine)
    app.state.testing_session_local = TestingSessionLocal
    app.state.testing_engine = test_engine

    def override_get_db():
        database = TestingSessionLocal()
        try:
            yield database
        finally:
            database.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with CsrfTestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()
        del app.state.testing_session_local
        del app.state.testing_engine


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
