from app.main import app
from app.models import User
from app.security import hash_password


def test_dashboard_redirects_unauthenticated_visitor(client):
    response = client.get("/dashboard", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/login"


def test_dashboard_displays_signed_in_users_username(client):
    database = app.state.testing_session_local()
    try:
        database.add(
            User(
                username="dashboard-user",
                email="dashboard@example.com",
                hashed_password=hash_password("test-password"),
            )
        )
        database.commit()
    finally:
        database.close()

    login_response = client.post(
        "/login",
        data={"username": "dashboard-user", "password": "test-password"},
        follow_redirects=False,
    )
    response = client.get("/dashboard")

    assert login_response.status_code == 303
    assert response.status_code == 200
    assert "Welcome, dashboard-user" in response.text
