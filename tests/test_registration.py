from sqlalchemy import select

from app.models import User
from app.security import verify_password


def _get_users(client):
    database = client.app.state.testing_session_local()
    try:
        return list(database.scalars(select(User)).all())
    finally:
        database.close()


def test_registration_page_displays_form(client):
    response = client.get("/register")

    assert response.status_code == 200
    assert 'name="username"' in response.text
    assert 'name="email"' in response.text
    assert 'name="password"' in response.text


def test_registration_creates_user_with_hashed_password(client):
    response = client.post_with_csrf(
        "/register",
        data={"username": "newuser", "email": "new@example.com", "password": "secret123"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert "Your account was created successfully." in response.text
    users = _get_users(client)
    assert len(users) == 1
    assert users[0].username == "newuser"
    assert users[0].email == "new@example.com"
    assert users[0].hashed_password != "secret123"
    assert verify_password("secret123", users[0].hashed_password)


def test_registration_rejects_duplicate_username(saved_user):
    response = saved_user.post_with_csrf(
        "/register",
        data={"username": "existing", "email": "different@example.com", "password": "secret123"},
    )

    assert response.status_code == 400
    assert "username is already registered" in response.text


def test_registration_rejects_duplicate_email(saved_user):
    response = saved_user.post_with_csrf(
        "/register",
        data={"username": "different", "email": "existing@example.com", "password": "secret123"},
    )

    assert response.status_code == 400
    assert "email is already registered" in response.text


def test_registration_requires_all_fields(client):
    response = client.post_with_csrf(
        "/register",
        data={"username": "newuser", "email": "", "password": "secret123"},
    )

    assert response.status_code == 400
    assert "Please fill in" in response.text
