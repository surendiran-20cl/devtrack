import base64
import json

from itsdangerous import TimestampSigner
from sqlalchemy import select

from app.main import app
from app.models import User
from app.security import hash_password


def _create_user(client, username: str, password: str) -> None:
    database = app.state.testing_session_local()
    try:
        database.add(
            User(
                username=username,
                email=f"{username}@example.com",
                hashed_password=hash_password(password),
            )
        )
        database.commit()
    finally:
        database.close()


def test_login_page_displays_form(client):
    response = client.get("/login")

    assert response.status_code == 200
    assert 'name="username"' in response.text
    assert 'name="password"' in response.text


def test_login_verifies_correct_credentials(client):
    _create_user(client, "testuser", "correct-password")

    response = client.post_with_csrf(
        "/login",
        data={"username": "testuser", "password": "correct-password"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/dashboard"
    assert "Username or password is incorrect." not in response.text
    assert "session" in client.cookies

    session_middleware = next(
        middleware
        for middleware in app.user_middleware
        if middleware.cls.__name__ == "SessionMiddleware"
    )
    signed_session = TimestampSigner(session_middleware.kwargs["secret_key"]).unsign(
        client.cookies["session"]
    )
    session_data = json.loads(base64.b64decode(signed_session))
    database = app.state.testing_session_local()
    try:
        user = database.scalar(select(User).where(User.username == "testuser"))
        assert user is not None
        assert set(session_data) == {"user_id", "csrf_token"}
        assert session_data["user_id"] == user.id
        assert isinstance(session_data["csrf_token"], str)
    finally:
        database.close()


def test_login_shows_same_generic_error_for_invalid_credentials(client):
    _create_user(client, "testuser", "correct-password")
    wrong_password_response = client.post_with_csrf(
        "/login",
        data={"username": "testuser", "password": "wrong-password"},
    )
    unknown_username_response = client.post_with_csrf(
        "/login",
        data={"username": "unknown", "password": "wrong-password"},
    )

    expected_error = "Username or password is incorrect."
    assert wrong_password_response.status_code == 400
    assert unknown_username_response.status_code == 400
    assert expected_error in wrong_password_response.text
    assert expected_error in unknown_username_response.text
    assert "testuser" not in unknown_username_response.text
    assert client.get("/dashboard", follow_redirects=False).status_code == 303


def test_logout_clears_authenticated_session(client):
    _create_user(client, "testuser", "correct-password")
    client.post_with_csrf(
        "/login",
        data={"username": "testuser", "password": "correct-password"},
    )
    assert "session" in client.cookies

    response = client.post_with_csrf("/logout", follow_redirects=True)

    assert response.status_code == 200
    assert "session" in client.cookies  # Login page has a fresh anonymous CSRF token.
    assert client.get("/dashboard", follow_redirects=False).status_code == 303
