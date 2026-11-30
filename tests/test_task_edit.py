from datetime import date

import pytest
from sqlalchemy import select

from app.models import Project, Task, User
from app.security import hash_password


def _create_task(client, username: str, email: str) -> tuple[int, int]:
    database = client.app.state.testing_session_local()
    try:
        user = User(
            username=username,
            email=email,
            hashed_password=hash_password("test-password"),
        )
        project = Project(name=f"{username}'s project", owner=user)
        task = Task(
            title="Existing task",
            description="Existing description",
            status="in_progress",
            priority="high",
            due_date=date(2026, 12, 20),
            project=project,
        )
        database.add(project)
        database.commit()
        return project.id, task.id
    finally:
        database.close()


def _sign_in(client, username: str, email: str) -> None:
    response = client.post_with_csrf(
        "/login",
        data={"username": username, "password": "test-password"},
        follow_redirects=False,
    )
    assert response.status_code == 303


def test_project_owner_can_view_task_edit_form_with_current_values(client):
    project_id, task_id = _create_task(client, "edit-task-owner", "edit-task@example.com")
    _sign_in(client, "edit-task-owner", "edit-task@example.com")

    response = client.get(f"/projects/{project_id}/tasks/{task_id}/edit")

    assert response.status_code == 200
    assert 'value="Existing task"' in response.text
    assert "Existing description</textarea>" in response.text
    assert 'value="in_progress" selected' in response.text
    assert 'value="high" selected' in response.text
    assert 'value="2026-12-20"' in response.text


def test_project_owner_can_update_task_and_values_are_persisted(client):
    project_id, task_id = _create_task(client, "update-task-owner", "update-task@example.com")
    _sign_in(client, "update-task-owner", "update-task@example.com")

    response = client.post_with_csrf(
        f"/projects/{project_id}/tasks/{task_id}/edit",
        data={
            "title": "Updated task",
            "description": "Updated description",
            "status": "completed",
            "priority": "low",
            "due_date": "2027-01-05",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == f"/projects/{project_id}"
    detail_response = client.get(f"/projects/{project_id}")
    assert "1 of 1 tasks completed" in detail_response.text
    assert "100% complete" in detail_response.text
    database = client.app.state.testing_session_local()
    try:
        task = database.scalar(select(Task).where(Task.id == task_id))
        assert task is not None
        assert task.title == "Updated task"
        assert task.description == "Updated description"
        assert task.status == "completed"
        assert task.priority == "low"
        assert task.due_date == date(2027, 1, 5)
        assert task.project_id == project_id
    finally:
        database.close()


def test_unauthenticated_user_cannot_view_or_submit_task_edit(client):
    project_id, task_id = _create_task(client, "unauth-task-owner", "unauth-task@example.com")

    form_response = client.get(
        f"/projects/{project_id}/tasks/{task_id}/edit",
        follow_redirects=False,
    )
    update_response = client.post_with_csrf(
        f"/projects/{project_id}/tasks/{task_id}/edit",
        data={"title": "Unauthorized change"},
        follow_redirects=False,
    )

    assert form_response.status_code == 303
    assert form_response.headers["location"] == "/login"
    assert update_response.status_code == 303
    assert update_response.headers["location"] == "/login"


def test_user_cannot_view_or_edit_task_in_another_users_project(client):
    project_id, task_id = _create_task(client, "private-task-owner", "private-task@example.com")
    database = client.app.state.testing_session_local()
    try:
        database.add(
            User(
                username="other-task-user",
                email="other-task-user@example.com",
                hashed_password=hash_password("test-password"),
            )
        )
        database.commit()
    finally:
        database.close()
    _sign_in(client, "other-task-user", "other-task-user@example.com")

    form_response = client.get(f"/projects/{project_id}/tasks/{task_id}/edit")
    update_response = client.post_with_csrf(
        f"/projects/{project_id}/tasks/{task_id}/edit",
        data={"title": "Unauthorized change"},
    )

    assert form_response.status_code == 404
    assert update_response.status_code == 404
    database = client.app.state.testing_session_local()
    try:
        task = database.scalar(select(Task).where(Task.id == task_id))
        assert task is not None
        assert task.title == "Existing task"
    finally:
        database.close()


@pytest.mark.parametrize(
    ("form_values", "message"),
    [
        ({"title": "   "}, "Please enter a task title."),
        ({"title": "Task", "status": "blocked"}, "Please choose a valid task status."),
        ({"title": "Task", "priority": "urgent"}, "Please choose a valid task priority."),
        ({"title": "Task", "due_date": "not-a-date"}, "Please enter a valid due date."),
    ],
)
def test_invalid_task_edit_is_rejected_without_saving(client, form_values, message):
    project_id, task_id = _create_task(client, "invalid-edit-owner", "invalid-edit@example.com")
    _sign_in(client, "invalid-edit-owner", "invalid-edit@example.com")

    response = client.post_with_csrf(
        f"/projects/{project_id}/tasks/{task_id}/edit",
        data=form_values,
    )

    assert response.status_code == 400
    assert message in response.text
    database = client.app.state.testing_session_local()
    try:
        task = database.scalar(select(Task).where(Task.id == task_id))
        assert task is not None
        assert task.title == "Existing task"
        assert task.status == "in_progress"
        assert task.priority == "high"
    finally:
        database.close()
