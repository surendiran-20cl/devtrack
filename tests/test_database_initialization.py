from sqlalchemy import inspect


def test_app_startup_creates_project_table(client):
    table_names = inspect(client.app.state.testing_engine).get_table_names()

    assert "users" in table_names
    assert "projects" in table_names
