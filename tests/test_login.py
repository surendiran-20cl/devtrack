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

    response = client.post(
        "/login",
        data={"username": "testuser", "password": "correct-password"},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert "Credentials verified." in response.text
    assert "Username or password is incorrect." not in response.text


def test_login_shows_same_generic_error_for_invalid_credentials(client):
    _create_user(client, "testuser", "correct-password")
    wrong_password_response = client.post(
        "/login",
        data={"username": "testuser", "password": "wrong-password"},
    )
    unknown_username_response = client.post(
        "/login",
        data={"username": "unknown", "password": "wrong-password"},
    )

    expected_error = "Username or password is incorrect."
    assert wrong_password_response.status_code == 400
    assert unknown_username_response.status_code == 400
    assert expected_error in wrong_password_response.text
    assert expected_error in unknown_username_response.text
    assert "testuser" not in unknown_username_response.text
