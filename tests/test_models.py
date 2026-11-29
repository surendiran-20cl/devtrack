from datetime import date

from sqlalchemy import select

from app.models import Project, Task, User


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


def test_task_has_defaults_optional_fields_and_project_relationship(client):
    database = client.app.state.testing_session_local()
    try:
        user = User(
            username="task-owner",
            email="task-owner@example.com",
            hashed_password="hash",
        )
        project = Project(name="Task project", owner=user)
        task = Task(title="Write tests", due_date=date(2026, 12, 1))
        project.tasks.append(task)
        database.add(project)
        database.commit()

        saved_task = database.scalar(select(Task).where(Task.title == "Write tests"))
        saved_project = database.scalar(
            select(Project).where(Project.name == "Task project")
        )

        assert saved_task is not None
        assert saved_task.id is not None
        assert saved_task.description is None
        assert saved_task.status == "todo"
        assert saved_task.priority == "medium"
        assert saved_task.due_date == date(2026, 12, 1)
        assert saved_task.project_id == saved_project.id
        assert saved_task.project.name == "Task project"
        assert saved_project.tasks == [saved_task]
    finally:
        database.close()


def test_deleting_project_deletes_its_tasks(client):
    database = client.app.state.testing_session_local()
    try:
        user = User(
            username="cascade-owner",
            email="cascade-owner@example.com",
            hashed_password="hash",
        )
        project = Project(
            name="Project with tasks",
            owner=user,
            tasks=[Task(title="First task"), Task(title="Second task")],
        )
        database.add(project)
        database.commit()

        database.delete(project)
        database.commit()

        assert database.scalar(select(Project).where(Project.name == "Project with tasks")) is None
        assert database.scalars(select(Task)).all() == []
    finally:
        database.close()
