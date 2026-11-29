from sqlalchemy import select

from app.models import Project, User
from app.security import hash_password


def _create_user_and_project(client, username: str, email: str) -> int:
    database = client.app.state.testing_session_local()
    try:
        user = User(
            username=username,
            email=email,
            hashed_password=hash_password("test-password"),
        )
        project = Project(
            name=f"{username}'s project",
            description="A project description",
            owner=user,
        )
        database.add(project)
        database.commit()
        return project.id
    finally:
        database.close()


def _create_and_sign_in_user(client, username: str, email: str) -> None:
    database = client.app.state.testing_session_local()
    try:
        user = database.scalar(select(User).where(User.username == username))
        if user is None:
            database.add(
                User(
                    username=username,
                    email=email,
                    hashed_password=hash_password("test-password"),
                )
            )
            database.commit()
    finally:
        database.close()

    response = client.post(
        "/login",
        data={"username": username, "password": "test-password"},
        follow_redirects=False,
    )
    assert response.status_code == 303


def test_signed_in_user_can_view_own_project(client):
    project_id = _create_user_and_project(client, "detail-owner", "owner@example.com")
    _create_and_sign_in_user(client, "detail-owner", "owner@example.com")

    response = client.get(f"/projects/{project_id}")

    assert response.status_code == 200
    assert "detail-owner&#39;s project" in response.text
    assert "A project description" in response.text
    assert ">Back to dashboard</a>" in response.text


def test_user_cannot_view_another_users_project(client):
    project_id = _create_user_and_project(client, "private-owner", "private@example.com")
    _create_and_sign_in_user(client, "different-user", "different@example.com")

    response = client.get(f"/projects/{project_id}")

    assert response.status_code == 404


def test_nonexistent_project_returns_404(client):
    _create_and_sign_in_user(client, "detail-user", "detail@example.com")

    response = client.get("/projects/99999")

    assert response.status_code == 404


def test_project_detail_redirects_unauthenticated_visitor(client):
    response = client.get("/projects/1", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/login"
