from sqlalchemy import create_engine, inspect, select

from app.database import migrate_project_due_date
from app.models import Project


def test_app_startup_creates_project_table(client):
    database_engine = client.app.state.testing_engine
    table_names = inspect(database_engine).get_table_names()

    assert "users" in table_names
    assert "projects" in table_names
    project_columns = {
        column["name"] for column in inspect(database_engine).get_columns("projects")
    }
    assert "due_date" in project_columns


def test_project_due_date_migration_preserves_existing_projects_and_is_idempotent():
    database_engine = create_engine("sqlite://")
    try:
        with database_engine.begin() as connection:
            connection.exec_driver_sql(
                "CREATE TABLE projects ("
                "id INTEGER PRIMARY KEY, "
                "name VARCHAR(200) NOT NULL, "
                "description TEXT, "
                "owner_id INTEGER NOT NULL)"
            )
            connection.exec_driver_sql(
                "INSERT INTO projects (id, name, description, owner_id) "
                "VALUES (1, 'Existing project', 'Keep this description', 7)"
            )

        migrate_project_due_date(database_engine)
        migrate_project_due_date(database_engine)

        project_columns = {
            column["name"] for column in inspect(database_engine).get_columns("projects")
        }
        assert "due_date" in project_columns

        with database_engine.connect() as connection:
            saved_project = connection.execute(
                select(Project.__table__).where(Project.id == 1)
            ).mappings().one()

        assert saved_project["name"] == "Existing project"
        assert saved_project["description"] == "Keep this description"
        assert saved_project["owner_id"] == 7
        assert saved_project["due_date"] is None
    finally:
        database_engine.dispose()
