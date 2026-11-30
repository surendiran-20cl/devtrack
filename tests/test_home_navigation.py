from app.models import Project, User
from app.security import hash_password


def test_logged_out_homepage_shows_register_and_login_links(client):
    response = client.get("/")

    assert response.status_code == 200
    assert "/register" in response.text
    assert "/login" in response.text
    assert "Dashboard" not in response.text
    assert "Log out" not in response.text
    assert 'href="#features"' in response.text


def test_logged_in_homepage_shows_dashboard_and_post_logout(client):
    database = client.app.state.testing_session_local()
    try:
        database.add(
            User(
                username="homepage-user",
                email="homepage@example.com",
                hashed_password=hash_password("test-password"),
            )
        )
        database.commit()
    finally:
        database.close()

    login_response = client.post_with_csrf(
        "/login",
        data={"username": "homepage-user", "password": "test-password"},
        follow_redirects=False,
    )
    response = client.get("/")

    assert login_response.status_code == 303
    assert response.status_code == 200
    assert "/dashboard" in response.text
    assert 'method="post"' in response.text
    assert "/logout" in response.text
    assert "Log out" in response.text
    assert "Register" not in response.text
    assert "Log in" not in response.text
    assert 'href="#features"' in response.text


def test_authenticated_pages_show_dashboard_and_logout_navigation(client):
    database = client.app.state.testing_session_local()
    try:
        user = User(
            username="workspace-user",
            email="workspace@example.com",
            hashed_password=hash_password("test-password"),
        )
        project = Project(name="Workspace project", owner=user)
        database.add(project)
        database.commit()
        project_id = project.id
    finally:
        database.close()

    login_response = client.post_with_csrf(
        "/login",
        data={"username": "workspace-user", "password": "test-password"},
        follow_redirects=False,
    )
    assert login_response.status_code == 303
    assert login_response.headers["location"] == "/dashboard"

    protected_pages = [
        "/dashboard",
        "/projects/new",
        f"/projects/{project_id}",
        f"/projects/{project_id}/edit",
    ]
    for page in protected_pages:
        response = client.get(page)

        assert response.status_code == 200
        assert "/dashboard" in response.text
        assert "/logout" in response.text
        assert "Log out" in response.text
