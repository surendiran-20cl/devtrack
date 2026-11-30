import re

from sqlalchemy import select

from app.main import app
from app.models import Project, Task, User
from app.security import hash_password


CSRF_INPUT = re.compile(
    r'<input type="hidden" name="csrf_token" value="([^"]+)"'
)


def _csrf_token(page_text: str) -> str:
    match = CSRF_INPUT.search(page_text)
    assert match is not None, "The rendered form did not include a CSRF token"
    return match.group(1)


def _create_signed_in_owner(client) -> tuple[int, int]:
    database = client.app.state.testing_session_local()
    try:
        user = User(
            username="csrf-owner",
            email="csrf-owner@example.com",
            hashed_password=hash_password("test-password"),
        )
        project = Project(name="CSRF project", owner=user)
        task = Task(title="CSRF task", project=project)
        database.add(project)
        database.commit()
        project_id = project.id
        task_id = task.id
    finally:
        database.close()

    response = client.post_with_csrf(
        "/login",
        data={"username": "csrf-owner", "password": "test-password"},
        follow_redirects=False,
    )
    assert response.status_code == 303
    return project_id, task_id


def test_all_state_changing_routes_reject_missing_and_incorrect_tokens(client):
    project_id, task_id = _create_signed_in_owner(client)
    protected_posts = [
        (
            "/register",
            {"username": "forged-user", "email": "forged@example.com", "password": "pw"},
        ),
        (
            "/login",
            {"username": "csrf-owner", "password": "test-password"},
        ),
        (f"/projects/{project_id}/tasks/{task_id}/edit", {"title": "Forged task edit"}),
        (f"/projects/{project_id}/edit", {"name": "Forged project edit"}),
        ("/projects/new", {"name": "Forged project create"}),
        (f"/projects/{project_id}/tasks/new", {"title": "Forged task create"}),
        (f"/projects/{project_id}/tasks/{task_id}/delete", {}),
        (f"/projects/{project_id}/delete", {}),
        ("/logout", {}),
    ]

    for path, form_data in protected_posts:
        missing_token_response = client.post(path, data=form_data)
        incorrect_token_response = client.post(
            path,
            data={**form_data, "csrf_token": "incorrect-token"},
        )

        assert missing_token_response.status_code == 403, path
        assert incorrect_token_response.status_code == 403, path

    database = app.state.testing_session_local()
    try:
        assert database.scalar(
            select(User).where(User.username == "forged-user")
        ) is None
        project = database.get(Project, project_id)
        assert project is not None
        assert project.name == "CSRF project"
        assert len(project.tasks) == 1
        assert project.tasks[0].title == "CSRF task"
    finally:
        database.close()

    assert client.get("/dashboard").status_code == 200


def test_every_rendered_post_form_contains_a_csrf_token(client):
    project_id, task_id = _create_signed_in_owner(client)
    page_paths = [
        "/",
        "/dashboard",
        "/register",
        "/login",
        "/projects/new",
        f"/projects/{project_id}",
        f"/projects/{project_id}/edit",
        f"/projects/{project_id}/tasks/new",
        f"/projects/{project_id}/tasks/{task_id}/edit",
    ]

    for path in page_paths:
        response = client.get(path)
        assert response.status_code == 200, path
        forms = re.findall(r"<form\b[\s\S]*?</form>", response.text)
        post_forms = [form for form in forms if 'method="post"' in form]
        assert post_forms, path
        assert all(CSRF_INPUT.search(form) for form in post_forms), path


def test_registration_validation_error_renders_a_usable_token(client):
    invalid_response = client.post_with_csrf(
        "/register",
        data={"username": "retry-user", "email": "", "password": "test-password"},
    )
    assert invalid_response.status_code == 400
    csrf_token = _csrf_token(invalid_response.text)

    retry_response = client.post(
        "/register",
        data={
            "username": "retry-user",
            "email": "retry@example.com",
            "password": "test-password",
            "csrf_token": csrf_token,
        },
        follow_redirects=False,
    )

    assert retry_response.status_code == 303


def test_login_validation_error_renders_a_fresh_usable_token(client):
    database = client.app.state.testing_session_local()
    try:
        database.add(
            User(
                username="login-retry-user",
                email="login-retry@example.com",
                hashed_password=hash_password("test-password"),
            )
        )
        database.commit()
    finally:
        database.close()

    invalid_response = client.post_with_csrf(
        "/login",
        data={"username": "login-retry-user", "password": "wrong-password"},
    )
    assert invalid_response.status_code == 400
    fresh_token = _csrf_token(invalid_response.text)

    retry_response = client.post(
        "/login",
        data={
            "username": "login-retry-user",
            "password": "test-password",
            "csrf_token": fresh_token,
        },
        follow_redirects=False,
    )

    assert retry_response.status_code == 303
    assert retry_response.headers["location"] == "/dashboard"


def test_project_and_task_validation_errors_render_usable_tokens(client):
    project_id, task_id = _create_signed_in_owner(client)

    invalid_project_create = client.post_with_csrf(
        "/projects/new",
        data={"name": "   "},
    )
    assert invalid_project_create.status_code == 400
    project_create_token = _csrf_token(invalid_project_create.text)
    assert client.post(
        "/projects/new",
        data={"name": "Created after error", "csrf_token": project_create_token},
        follow_redirects=False,
    ).status_code == 303

    invalid_project_edit = client.post_with_csrf(
        f"/projects/{project_id}/edit",
        data={"name": "   "},
    )
    assert invalid_project_edit.status_code == 400
    project_edit_token = _csrf_token(invalid_project_edit.text)
    assert client.post(
        f"/projects/{project_id}/edit",
        data={"name": "Edited after error", "csrf_token": project_edit_token},
        follow_redirects=False,
    ).status_code == 303

    invalid_task_create = client.post_with_csrf(
        f"/projects/{project_id}/tasks/new",
        data={"title": "   "},
    )
    assert invalid_task_create.status_code == 400
    task_create_token = _csrf_token(invalid_task_create.text)
    assert client.post(
        f"/projects/{project_id}/tasks/new",
        data={"title": "Created after error", "csrf_token": task_create_token},
        follow_redirects=False,
    ).status_code == 303

    invalid_task_edit = client.post_with_csrf(
        f"/projects/{project_id}/tasks/{task_id}/edit",
        data={"title": "   "},
    )
    assert invalid_task_edit.status_code == 400
    task_edit_token = _csrf_token(invalid_task_edit.text)
    assert client.post(
        f"/projects/{project_id}/tasks/{task_id}/edit",
        data={"title": "Edited after error", "csrf_token": task_edit_token},
        follow_redirects=False,
    ).status_code == 303
