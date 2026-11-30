from datetime import date

import pytest
from sqlalchemy import select

from app.models import Project, Task, User
from app.security import hash_password


def _create_project(client, username: str, email: str) -> int:
    database = client.app.state.testing_session_local()
    try:
        user = User(
            username=username,
            email=email,
            hashed_password=hash_password("test-password"),
        )
        project = Project(name=f"{username}'s project", owner=user)
        database.add(project)
        database.commit()
        return project.id
    finally:
        database.close()


def _sign_in(client, username: str, email: str) -> None:
    database = client.app.state.testing_session_local()
    try:
        if database.scalar(select(User).where(User.username == username)) is None:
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


def test_project_owner_can_create_task_with_form_values(client):
    project_id = _create_project(client, "task-owner", "task-owner@example.com")
    _sign_in(client, "task-owner", "task-owner@example.com")

    response = client.post_with_csrf(
        f"/projects/{project_id}/tasks/new",
        data={
            "title": "Prepare release notes",
            "description": "Summarize the changes",
            "status": "in_progress",
            "priority": "high",
            "due_date": "2026-12-15",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == f"/projects/{project_id}"
    detail_response = client.get(f"/projects/{project_id}")
    assert "0 of 1 tasks completed" in detail_response.text
    assert "0% complete" in detail_response.text
    database = client.app.state.testing_session_local()
    try:
        task = database.scalar(
            select(Task).where(Task.title == "Prepare release notes")
        )
        assert task is not None
        assert task.description == "Summarize the changes"
        assert task.status == "in_progress"
        assert task.priority == "high"
        assert task.due_date == date(2026, 12, 15)
        assert task.project_id == project_id
    finally:
        database.close()


def test_unauthenticated_visitor_cannot_create_task(client):
    project_id = _create_project(client, "private-task-owner", "private-task@example.com")

    response = client.post_with_csrf(
        f"/projects/{project_id}/tasks/new",
        data={"title": "Should not be saved"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/login"
    database = client.app.state.testing_session_local()
    try:
        assert database.scalar(select(Task)) is None
    finally:
        database.close()


def test_user_cannot_create_task_in_another_users_project(client):
    project_id = _create_project(client, "different-owner", "different-owner@example.com")
    _sign_in(client, "task-visitor", "task-visitor@example.com")

    response = client.post_with_csrf(
        f"/projects/{project_id}/tasks/new",
        data={"title": "Unauthorized task"},
        follow_redirects=False,
    )

    assert response.status_code == 404
    database = client.app.state.testing_session_local()
    try:
        assert database.scalar(select(Task)) is None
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
def test_invalid_task_form_is_rendered_with_error(client, form_values, message):
    project_id = _create_project(client, "validation-owner", "validation@example.com")
    _sign_in(client, "validation-owner", "validation@example.com")

    response = client.post_with_csrf(f"/projects/{project_id}/tasks/new", data=form_values)

    assert response.status_code == 400
    assert message in response.text
    database = client.app.state.testing_session_local()
    try:
        assert database.scalar(select(Task)) is None
    finally:
        database.close()
