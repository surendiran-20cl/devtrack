# DevTrack

DevTrack is a planned personal project and task management web application. Users will be able to organize projects and manage the tasks that belong to each project.

## The problem DevTrack aims to solve

Personal projects and their to-do items can end up scattered across notes, spreadsheets, or separate tools. DevTrack aims to give each user one simple place to see their projects, track task status, and understand overall progress.

## Planned MVP features

- User registration, login, and logout.
- Private project and task data: each user can access and manage only their own records.
- Create, view, edit, and delete projects. A project will have a required name, optional description and due date, and progress calculated from its completed tasks.
- Create, view, edit, and delete tasks inside projects. A task will have a required title, optional description and due date, a status (To Do, In Progress, or Completed), and a priority (Low, Medium, or High).
- A dashboard showing total projects, total tasks, completed tasks, pending tasks, and recently updated projects.
- A clean, simple interface designed to work on desktop and mobile screens.

These are planned features; they are not implemented yet.

## Technology stack

- Python and FastAPI for the backend.
- SQLAlchemy ORM for database access.
- SQLite for initial local development.
- Jinja2 templates, HTML, CSS, and minimal JavaScript for the web interface.
- Pytest and FastAPI `TestClient` for automated tests.

## Development status

**Planning stage.** The project requirements and agent guidance have been documented. Application code, database models, pages, and tests have not been created yet.

## Planned folder structure

The structure below is a plan and may be adjusted as implementation develops.

```text
devtrack/
|-- app/
|   |-- main.py
|   |-- database.py
|   |-- models.py
|   |-- auth.py
|   |-- dependencies.py
|   |-- routes/
|   |-- services/
|   |-- templates/
|   `-- static/
|-- tests/
|-- .env.example
|-- .gitignore
|-- AGENTS.md
|-- README.md
`-- requirements.txt
```

## Installation and running

**Upcoming:** The application and dependency list do not exist yet, so DevTrack cannot be installed or run at this stage. Once the initial app and `requirements.txt` are added, setup instructions will be documented here. The intended local workflow is to create a Python virtual environment, install the listed dependencies, configure local settings, and start the FastAPI development server.

## Tests

**Upcoming:** Tests have not been created yet. The plan is to use Pytest with FastAPI `TestClient` and a separate temporary SQLite database, then document the test command here when the test suite exists.
