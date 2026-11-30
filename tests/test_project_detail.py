from datetime import date, timedelta

from sqlalchemy import select

from app.models import Project, Task, User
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

    response = client.post_with_csrf(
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


def test_project_owner_can_see_project_tasks(client):
    project_id = _create_user_and_project(client, "task-list-owner", "task-list@example.com")
    database = client.app.state.testing_session_local()
    try:
        project = database.get(Project, project_id)
        project.due_date = date(2026, 12, 31)
        project.tasks.append(
            Task(
                title="Review design",
                status="in_progress",
                priority="high",
                due_date=date(2026, 12, 20),
            )
        )
        project.tasks.append(Task(title="Ship feature", status="completed"))
        database.commit()
    finally:
        database.close()
    _create_and_sign_in_user(client, "task-list-owner", "task-list@example.com")

    response = client.get(f"/projects/{project_id}")

    assert response.status_code == 200
    assert "Project deadline: Dec 31, 2026" in response.text
    assert "Review design" in response.text
    assert "Status: In Progress" in response.text
    assert "1 of 2 tasks completed" in response.text
    assert "50% complete" in response.text
    assert 'style="width: 50.0%;"' in response.text
    assert "Priority: High" in response.text
    assert "Due: Dec 20, 2026" in response.text


def test_project_without_tasks_displays_empty_state(client):
    project_id = _create_user_and_project(client, "empty-owner", "empty@example.com")
    _create_and_sign_in_user(client, "empty-owner", "empty@example.com")

    response = client.get(f"/projects/{project_id}")

    assert response.status_code == 200
    assert "No deadline set" in response.text
    assert "No tasks yet. Create a task to get started." in response.text
    assert "0 of 0 tasks completed" in response.text
    assert "0 pending tasks" in response.text
    assert "0% complete" in response.text
    assert 'style="width: 0%;"' in response.text


def test_project_detail_counts_todo_and_in_progress_tasks_as_pending(client):
    project_id = _create_user_and_project(client, "pending-owner", "pending@example.com")
    database = client.app.state.testing_session_local()
    try:
        project = database.get(Project, project_id)
        project.tasks.extend(
            [
                Task(title="Not started", status="todo"),
                Task(title="In progress", status="in_progress"),
                Task(title="Finished", status="completed"),
            ]
        )
        database.commit()
    finally:
        database.close()
    _create_and_sign_in_user(client, "pending-owner", "pending@example.com")

    response = client.get(f"/projects/{project_id}")

    assert response.status_code == 200
    assert "2 pending tasks" in response.text


def test_overdue_task_displays_overdue_label(client):
    project_id = _create_user_and_project(client, "overdue-owner", "overdue@example.com")
    database = client.app.state.testing_session_local()
    try:
        project = database.get(Project, project_id)
        project.tasks.append(
            Task(
                title="Past due task",
                due_date=date.today() - timedelta(days=1),
                status="todo",
            )
        )
        database.commit()
    finally:
        database.close()
    _create_and_sign_in_user(client, "overdue-owner", "overdue@example.com")

    response = client.get(f"/projects/{project_id}")

    assert response.status_code == 200
    assert "Overdue" in response.text


def test_task_due_today_does_not_display_overdue_label(client):
    project_id = _create_user_and_project(client, "today-owner", "today@example.com")
    database = client.app.state.testing_session_local()
    try:
        project = database.get(Project, project_id)
        project.tasks.append(Task(title="Due today", due_date=date.today(), status="todo"))
        database.commit()
    finally:
        database.close()
    _create_and_sign_in_user(client, "today-owner", "today@example.com")

    response = client.get(f"/projects/{project_id}")

    assert response.status_code == 200
    assert "Due today" in response.text
    assert "Overdue" not in response.text


def test_task_without_due_date_does_not_display_overdue_label(client):
    project_id = _create_user_and_project(client, "no-date-owner", "no-date@example.com")
    database = client.app.state.testing_session_local()
    try:
        project = database.get(Project, project_id)
        project.tasks.append(Task(title="No due date task", status="todo"))
        database.commit()
    finally:
        database.close()
    _create_and_sign_in_user(client, "no-date-owner", "no-date@example.com")

    response = client.get(f"/projects/{project_id}")

    assert response.status_code == 200
    assert "No due date task" in response.text
    assert "No due date" in response.text
    assert "Overdue" not in response.text


def test_completed_task_with_past_due_date_does_not_display_overdue_label(client):
    project_id = _create_user_and_project(client, "completed-owner", "completed@example.com")
    database = client.app.state.testing_session_local()
    try:
        project = database.get(Project, project_id)
        project.tasks.append(
            Task(
                title="Completed past due task",
                due_date=date.today() - timedelta(days=1),
                status="completed",
            )
        )
        database.commit()
    finally:
        database.close()
    _create_and_sign_in_user(client, "completed-owner", "completed@example.com")

    response = client.get(f"/projects/{project_id}")

    assert response.status_code == 200
    assert "Completed past due task" in response.text
    assert "Overdue" not in response.text


def test_tasks_from_another_users_project_are_not_shown(client):
    own_project_id = _create_user_and_project(client, "own-user", "own-user@example.com")
    other_project_id = _create_user_and_project(
        client, "other-user", "other-user@example.com"
    )
    database = client.app.state.testing_session_local()
    try:
        other_project = database.get(Project, other_project_id)
        other_project.tasks.append(Task(title="Another user's private task"))
        database.commit()
    finally:
        database.close()
    _create_and_sign_in_user(client, "own-user", "own-user@example.com")

    response = client.get(f"/projects/{own_project_id}")

    assert response.status_code == 200
    assert "Another user&#39;s private task" not in response.text


def test_user_cannot_view_another_users_project_or_its_tasks(client):
    project_id = _create_user_and_project(client, "secret-user", "secret@example.com")
    database = client.app.state.testing_session_local()
    try:
        project = database.get(Project, project_id)
        project.tasks.append(Task(title="Secret task"))
        database.commit()
    finally:
        database.close()
    _create_and_sign_in_user(client, "not-secret-user", "not-secret@example.com")

    response = client.get(f"/projects/{project_id}")

    assert response.status_code == 404
    assert "Secret task" not in response.text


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
