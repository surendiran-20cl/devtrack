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

## Planned technology stack

These technologies are planned for upcoming milestones. Only FastAPI, Uvicorn, and Jinja2 are currently listed as dependencies for the homepage milestone; database and testing dependencies have not been added yet.

- Python and FastAPI for the backend.
- SQLAlchemy ORM for database access.
- SQLite for initial local development.
- Jinja2 templates, HTML, CSS, and minimal JavaScript for the web interface.
- Pytest and FastAPI `TestClient` for automated tests.

## Development status

**Homepage foundation implemented.** The project now has a minimal FastAPI application, a Jinja2-rendered homepage, and responsive CSS. Authentication, database models, projects, tasks, dashboard calculations, and tests have not been implemented yet.

## Planned folder structure

The structure below is a plan and may be adjusted as implementation develops.

```text
devtrack/
|-- app/
|   |-- __init__.py
|   |-- main.py
|   |-- templates/
|   |   `-- home.html
|   `-- static/
|       `-- css/
|           `-- styles.css
|-- requirements.txt
|-- .env.example
|-- .gitignore
|-- AGENTS.md
|-- README.md
```

## Installation and running

For this homepage milestone, open PowerShell in the project folder and run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Then visit <http://127.0.0.1:8000>. Authentication, database setup, and account-specific pages are not part of this milestone yet.

## Tests

**Upcoming:** Tests have not been created yet. The plan is to use Pytest with FastAPI `TestClient` and a separate temporary SQLite database, then document the test command here when the test suite exists.
