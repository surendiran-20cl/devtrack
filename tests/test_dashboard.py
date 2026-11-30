from datetime import date

from sqlalchemy import select

from app.main import app
from app.models import Project, Task, User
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

    login_response = client.post_with_csrf(
        "/login",
        data={"username": "dashboard-user", "password": "test-password"},
        follow_redirects=False,
    )
    response = client.get("/dashboard")

    assert login_response.status_code == 303
    assert response.status_code == 200
    assert "Welcome, dashboard-user" in response.text


def test_dashboard_displays_only_signed_in_users_projects(client):
    database = app.state.testing_session_local()
    try:
        dashboard_user = User(
            username="dashboard-owner",
            email="dashboard-owner@example.com",
            hashed_password=hash_password("test-password"),
        )
        other_user = User(
            username="other-owner",
            email="other-owner@example.com",
            hashed_password=hash_password("test-password"),
        )
        dashboard_user.projects = [
            Project(name="My website", description="Refresh the public site")
        ]
        other_user.projects = [Project(name="Someone else's project")]
        database.add_all([dashboard_user, other_user])
        database.commit()
    finally:
        database.close()

    login_response = client.post_with_csrf(
        "/login",
        data={"username": "dashboard-owner", "password": "test-password"},
        follow_redirects=False,
    )
    response = client.get("/dashboard")

    assert login_response.status_code == 303
    assert response.status_code == 200
    assert "My website" in response.text
    assert "Refresh the public site" in response.text
    assert "Someone else's project" not in response.text
    database = app.state.testing_session_local()
    try:
        project = database.scalar(
            select(Project).where(Project.name == "My website")
        )
        assert project is not None
        assert f"/projects/{project.id}" in response.text
    finally:
        database.close()


def test_dashboard_shows_empty_state_when_user_has_no_projects(client):
    database = app.state.testing_session_local()
    try:
        database.add(
            User(
                username="new-dashboard-user",
                email="new-dashboard@example.com",
                hashed_password=hash_password("test-password"),
            )
        )
        database.commit()
    finally:
        database.close()

    client.post_with_csrf(
        "/login",
        data={"username": "new-dashboard-user", "password": "test-password"},
        follow_redirects=False,
    )
    response = client.get("/dashboard")

    assert response.status_code == 200
    assert "You don't have any projects yet." in response.text


def test_dashboard_shows_project_progress_and_deadline(client):
    database = app.state.testing_session_local()
    try:
        user = User(
            username="progress-dashboard-user",
            email="progress-dashboard@example.com",
            hashed_password=hash_password("test-password"),
        )
        project = Project(
            name="Dashboard progress project",
            due_date=date(2026, 12, 31),
            owner=user,
            tasks=[
                Task(title="Finished task", status="completed"),
                Task(title="Unfinished task", status="in_progress"),
            ],
        )
        database.add(project)
        database.commit()
    finally:
        database.close()

    client.post_with_csrf(
        "/login",
        data={"username": "progress-dashboard-user", "password": "test-password"},
        follow_redirects=False,
    )
    response = client.get("/dashboard")

    assert response.status_code == 200
    assert "50% complete" in response.text
    assert "Deadline: Dec 31, 2026" in response.text


def test_dashboard_shows_zero_progress_and_no_deadline_for_empty_project(client):
    database = app.state.testing_session_local()
    try:
        user = User(
            username="empty-progress-user",
            email="empty-progress@example.com",
            hashed_password=hash_password("test-password"),
        )
        database.add(Project(name="Empty dashboard project", owner=user))
        database.commit()
    finally:
        database.close()

    client.post_with_csrf(
        "/login",
        data={"username": "empty-progress-user", "password": "test-password"},
        follow_redirects=False,
    )
    response = client.get("/dashboard")

    assert response.status_code == 200
    assert "0% complete" in response.text
    assert "No deadline set" in response.text
