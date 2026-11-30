from datetime import date

from sqlalchemy import select

from app.models import Project, User
from app.security import hash_password


def _create_user(client, username: str, email: str) -> int:
    database = client.app.state.testing_session_local()
    try:
        user = User(
            username=username,
            email=email,
            hashed_password=hash_password("test-password"),
        )
        database.add(user)
        database.commit()
        return user.id
    finally:
        database.close()


def _create_project(client, owner_id: int, name: str = "Original project") -> int:
    database = client.app.state.testing_session_local()
    try:
        project = Project(
            name=name,
            description="Original description",
            due_date=date(2026, 11, 30),
            owner_id=owner_id,
        )
        database.add(project)
        database.commit()
        return project.id
    finally:
        database.close()


def _sign_in(client, username: str) -> None:
    response = client.post_with_csrf(
        "/login",
        data={"username": username, "password": "test-password"},
        follow_redirects=False,
    )
    assert response.status_code == 303


def _create_user_and_project(client, username: str, email: str) -> int:
    owner_id = _create_user(client, username, email)
    return _create_project(client, owner_id)


def test_user_can_edit_own_project(client):
    project_id = _create_user_and_project(client, "edit-owner", "edit@example.com")
    _sign_in(client, "edit-owner")

    form_response = client.get(f"/projects/{project_id}/edit")

    assert form_response.status_code == 200
    assert 'value="Original project"' in form_response.text
    assert "Original description</textarea>" in form_response.text
    assert 'value="2026-11-30"' in form_response.text

    update_response = client.post_with_csrf(
        f"/projects/{project_id}/edit",
        data={
            "name": "Updated project",
            "description": "Updated description",
            "due_date": "2027-01-05",
        },
        follow_redirects=False,
    )

    assert update_response.status_code == 303
    assert update_response.headers["location"] == f"/projects/{project_id}"
    detail_response = client.get(f"/projects/{project_id}")
    assert "Updated project" in detail_response.text
    assert "Updated description" in detail_response.text

    database = client.app.state.testing_session_local()
    try:
        project = database.scalar(select(Project).where(Project.id == project_id))
        assert project is not None
        assert project.owner_id is not None
        assert project.due_date == date(2027, 1, 5)
    finally:
        database.close()


def test_user_can_clear_own_project_due_date(client):
    project_id = _create_user_and_project(client, "clear-date-owner", "clear-date@example.com")
    _sign_in(client, "clear-date-owner")

    response = client.post_with_csrf(
        f"/projects/{project_id}/edit",
        data={
            "name": "Original project",
            "description": "Original description",
            "due_date": "",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303
    database = client.app.state.testing_session_local()
    try:
        project = database.scalar(select(Project).where(Project.id == project_id))
        assert project is not None
        assert project.due_date is None
    finally:
        database.close()


def test_invalid_project_due_date_is_rejected_without_saving(client):
    project_id = _create_user_and_project(client, "invalid-edit-date", "invalid-edit-date@example.com")
    _sign_in(client, "invalid-edit-date")

    response = client.post_with_csrf(
        f"/projects/{project_id}/edit",
        data={
            "name": "Changed project",
            "description": "Changed description",
            "due_date": "not-a-date",
        },
    )

    assert response.status_code == 400
    assert "Please enter a valid due date." in response.text
    database = client.app.state.testing_session_local()
    try:
        project = database.scalar(select(Project).where(Project.id == project_id))
        assert project is not None
        assert project.name == "Original project"
        assert project.description == "Original description"
        assert project.due_date == date(2026, 11, 30)
    finally:
        database.close()


def test_user_cannot_edit_another_users_project(client):
    project_id = _create_user_and_project(client, "project-owner", "owner@example.com")
    _create_user(client, "different-user", "different@example.com")
    _sign_in(client, "different-user")

    form_response = client.get(f"/projects/{project_id}/edit")
    update_response = client.post_with_csrf(
        f"/projects/{project_id}/edit",
        data={"name": "Stolen project", "description": "Changed by another user"},
    )

    assert form_response.status_code == 404
    assert update_response.status_code == 404
    database = client.app.state.testing_session_local()
    try:
        project = database.scalar(select(Project).where(Project.id == project_id))
        assert project is not None
        assert project.name == "Original project"
    finally:
        database.close()


def test_nonexistent_project_cannot_be_edited(client):
    _create_user(client, "existing-user", "existing@example.com")
    _sign_in(client, "existing-user")

    form_response = client.get("/projects/99999/edit")
    update_response = client.post_with_csrf(
        "/projects/99999/edit",
        data={"name": "No project", "description": "Nothing to update"},
    )

    assert form_response.status_code == 404
    assert update_response.status_code == 404


def test_unauthenticated_user_cannot_access_edit_form_or_submit_changes(client):
    form_response = client.get("/projects/1/edit", follow_redirects=False)
    update_response = client.post_with_csrf(
        "/projects/1/edit",
        data={"name": "Changed", "description": "Changed"},
        follow_redirects=False,
    )

    assert form_response.status_code == 303
    assert form_response.headers["location"] == "/login"
    assert update_response.status_code == 303
    assert update_response.headers["location"] == "/login"


def test_empty_project_name_is_rejected(client):
    project_id = _create_user_and_project(client, "blank-name-user", "blank@example.com")
    _sign_in(client, "blank-name-user")

    response = client.post_with_csrf(
        f"/projects/{project_id}/edit",
        data={"name": "   ", "description": "Keep this description"},
    )

    assert response.status_code == 400
    assert "Please enter a project name." in response.text
    assert "Keep this description</textarea>" in response.text
    database = client.app.state.testing_session_local()
    try:
        project = database.scalar(select(Project).where(Project.id == project_id))
        assert project is not None
        assert project.name == "Original project"
    finally:
        database.close()
