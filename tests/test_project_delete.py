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
        project = Project(name="Project to delete", owner=user)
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

    response = client.post_with_csrf(
        "/login",
        data={"username": username, "password": "test-password"},
        follow_redirects=False,
    )
    assert response.status_code == 303


def test_user_can_delete_own_project(client):
    project_id = _create_user_and_project(client, "delete-owner", "delete@example.com")
    _create_and_sign_in_user(client, "delete-owner", "delete@example.com")

    detail_response = client.get(f"/projects/{project_id}")
    response = client.post_with_csrf(f"/projects/{project_id}/delete", follow_redirects=False)

    assert detail_response.status_code == 200
    assert 'method="post"' in detail_response.text
    assert "confirm('Delete this project?" in detail_response.text
    assert response.status_code == 303
    assert response.headers["location"] == "/dashboard"
    database = client.app.state.testing_session_local()
    try:
        assert database.scalar(select(Project).where(Project.id == project_id)) is None
    finally:
        database.close()


def test_user_cannot_delete_another_users_project(client):
    project_id = _create_user_and_project(client, "project-owner", "owner@example.com")
    _create_and_sign_in_user(client, "different-user", "different@example.com")

    response = client.post_with_csrf(f"/projects/{project_id}/delete")

    assert response.status_code == 404
    database = client.app.state.testing_session_local()
    try:
        assert database.scalar(select(Project).where(Project.id == project_id)) is not None
    finally:
        database.close()


def test_deleting_nonexistent_project_returns_404(client):
    _create_and_sign_in_user(client, "delete-user", "delete-user@example.com")

    response = client.post_with_csrf("/projects/99999/delete")

    assert response.status_code == 404


def test_unauthenticated_user_cannot_delete_project(client):
    response = client.post_with_csrf("/projects/1/delete", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/login"


def test_project_deletion_does_not_accept_get(client):
    _create_and_sign_in_user(client, "get-user", "get-user@example.com")

    response = client.get("/projects/1/delete")

    assert response.status_code == 405
