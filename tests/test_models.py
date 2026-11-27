from sqlalchemy import select

from app.models import Project, User


def test_project_has_required_owner_and_optional_description(client):
    database = client.app.state.testing_session_local()
    try:
        user = User(
            username="project-owner",
            email="project-owner@example.com",
            hashed_password="hash",
        )
        project = Project(name="First project", owner=user)
        database.add(project)
        database.commit()

        saved_project = database.scalar(
            select(Project).where(Project.name == "First project")
        )

        assert saved_project is not None
        assert saved_project.id is not None
        assert saved_project.description is None
        assert saved_project.owner_id == user.id
        assert saved_project.owner.username == "project-owner"
        assert user.projects == [saved_project]
    finally:
        database.close()


def test_user_can_own_multiple_projects(client):
    database = client.app.state.testing_session_local()
    try:
        user = User(
            username="multi-project-owner",
            email="multi-project-owner@example.com",
            hashed_password="hash",
        )
        user.projects = [
            Project(name="First project"),
            Project(name="Second project", description="Project details"),
        ]
        database.add(user)
        database.commit()

        saved_user = database.scalar(
            select(User).where(User.username == "multi-project-owner")
        )

        assert saved_user is not None
        assert {project.name for project in saved_user.projects} == {
            "First project",
            "Second project",
        }
        assert all(project.owner_id == saved_user.id for project in saved_user.projects)
    finally:
        database.close()
