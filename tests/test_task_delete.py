from sqlalchemy import select

from app.models import Project, Task, User
from app.security import hash_password


def _create_project_with_tasks(client, username: str, email: str) -> tuple[int, int, int]:
    database = client.app.state.testing_session_local()
    try:
        user = User(
            username=username,
            email=email,
            hashed_password=hash_password("test-password"),
        )
        project = Project(name=f"{username}'s project", owner=user)
        task_to_delete = Task(title="Task to delete", project=project)
        task_to_keep = Task(title="Task to keep", project=project)
        database.add(project)
        database.commit()
        return project.id, task_to_delete.id, task_to_keep.id
    finally:
        database.close()


def _sign_in(client, username: str, email: str) -> None:
    response = client.post_with_csrf(
        "/login",
        data={"username": username, "password": "test-password"},
        follow_redirects=False,
    )
    assert response.status_code == 303


def test_project_owner_can_delete_one_task_and_keep_sibling_tasks(client):
    project_id, task_id, remaining_task_id = _create_project_with_tasks(
        client, "delete-task-owner", "delete-task@example.com"
    )
    _sign_in(client, "delete-task-owner", "delete-task@example.com")

    detail_response = client.get(f"/projects/{project_id}")
    response = client.post_with_csrf(
        f"/projects/{project_id}/tasks/{task_id}/delete",
        follow_redirects=False,
    )

    assert 'method="post"' in detail_response.text
    assert "confirm('Delete this task?" in detail_response.text
    assert response.status_code == 303
    assert response.headers["location"] == f"/projects/{project_id}"
    detail_after_delete = client.get(f"/projects/{project_id}")
    assert "0 of 1 tasks completed" in detail_after_delete.text
    assert "0% complete" in detail_after_delete.text
    database = client.app.state.testing_session_local()
    try:
        assert database.scalar(select(Task).where(Task.id == task_id)) is None
        remaining_task = database.scalar(select(Task).where(Task.id == remaining_task_id))
        assert remaining_task is not None
        assert remaining_task.title == "Task to keep"
        assert remaining_task.project_id == project_id
    finally:
        database.close()


def test_unauthenticated_user_cannot_delete_task(client):
    project_id, task_id, _ = _create_project_with_tasks(
        client, "unauth-delete-owner", "unauth-delete@example.com"
    )

    response = client.post_with_csrf(
        f"/projects/{project_id}/tasks/{task_id}/delete",
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/login"
    database = client.app.state.testing_session_local()
    try:
        assert database.scalar(select(Task).where(Task.id == task_id)) is not None
    finally:
        database.close()


def test_user_cannot_delete_task_in_another_users_project(client):
    project_id, task_id, _ = _create_project_with_tasks(
        client, "private-delete-owner", "private-delete@example.com"
    )
    database = client.app.state.testing_session_local()
    try:
        database.add(
            User(
                username="delete-visitor",
                email="delete-visitor@example.com",
                hashed_password=hash_password("test-password"),
            )
        )
        database.commit()
    finally:
        database.close()
    _sign_in(client, "delete-visitor", "delete-visitor@example.com")

    response = client.post_with_csrf(f"/projects/{project_id}/tasks/{task_id}/delete")

    assert response.status_code == 404
    database = client.app.state.testing_session_local()
    try:
        task = database.scalar(select(Task).where(Task.id == task_id))
        assert task is not None
        assert task.title == "Task to delete"
    finally:
        database.close()


def test_task_deletion_does_not_accept_get(client):
    project_id, task_id, _ = _create_project_with_tasks(
        client, "get-delete-owner", "get-delete@example.com"
    )
    _sign_in(client, "get-delete-owner", "get-delete@example.com")

    response = client.get(f"/projects/{project_id}/tasks/{task_id}/delete")

    assert response.status_code == 405
