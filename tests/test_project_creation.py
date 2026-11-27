from sqlalchemy import select

from app import main
from app.models import Project, User
from app.security import hash_password


def _create_and_sign_in_user(client, username: str, email: str) -> User:
    database = client.app.state.testing_session_local()
    try:
        user = User(
            username=username,
            email=email,
            hashed_password=hash_password("test-password"),
        )
        database.add(user)
        database.commit()
        user_id = user.id
    finally:
        database.close()

    response = client.post(
        "/login",
        data={"username": username, "password": "test-password"},
        follow_redirects=False,
    )
    assert response.status_code == 303

    database = client.app.state.testing_session_local()
    try:
        return database.get(User, user_id)
    finally:
        database.close()


def test_signed_in_user_can_create_project(client):
    user = _create_and_sign_in_user(client, "project-user", "project@example.com")

    response = client.post(
        "/projects/new",
        data={
            "name": "Website refresh",
            "description": "Update the public site",
            "owner_id": "9999",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/dashboard"
    database = client.app.state.testing_session_local()
    try:
        project = database.scalar(
            select(Project).where(Project.name == "Website refresh")
        )
        assert project is not None
        assert project.description == "Update the public site"
        assert project.owner_id == user.id
    finally:
        database.close()


def test_project_creation_form_redirects_unauthenticated_visitor(client):
    response = client.get("/projects/new", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/login"


def test_project_creation_submission_redirects_unauthenticated_visitor(client):
    response = client.post(
        "/projects/new",
        data={"name": "Private project"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/login"
    database = client.app.state.testing_session_local()
    try:
        assert database.scalar(select(Project)) is None
    finally:
        database.close()
