# DevTrack

DevTrack is a personal project and task management web application built with FastAPI, SQLAlchemy, SQLite, Jinja2, and HTML/CSS. Users can register, sign in, and manage their own projects and the tasks in those projects.

## Current features

- User registration with unique usernames and email addresses. Passwords are stored as Argon2 hashes.
- Login uses a signed-cookie session. Successful login redirects to `/dashboard`; invalid credentials show a generic error on the login page.
- Logout clears the session using `POST /logout`.
- The protected dashboard lists the signed-in user's projects and provides an empty state when there are none.
- Users can create, view, edit, and delete their own projects. Project lookups and changes check ownership; another user's project returns a not-found response.
- Users can create, view, edit, and delete tasks from their project detail page. Each task belongs to one project and has a required title, optional description, status (`todo`, `in_progress`, or `completed`), priority (`low`, `medium`, or `high`), and optional calendar due date.
- Task lists show the title, status, priority, and due date, with an empty state for projects without tasks. New tasks default to `todo` status and `medium` priority.
- Task pages and actions require sign-in and verify ownership through the parent project. A task ID by itself does not grant access; another user's project or tasks return a not-found response. Task forms validate required titles, status, priority, and due dates on the server.
- Homepage navigation shows Register and Log in when signed out, and Dashboard and Log out when signed in.

Project due dates, task-based project progress, and dashboard task totals are not implemented.

## Install and configure

From the project folder, use PowerShell to create and activate a virtual environment and install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

DevTrack requires a private session-signing secret in `DEVTRACK_SESSION_SECRET`. The app loads a `.env` file from the project root when it starts. To create a `.env` file, generate a random value and copy the output:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

To use a root-level `.env` file instead, copy the generated value into it:

```dotenv
DEVTRACK_SESSION_SECRET=paste-your-generated-value-here
```

Replace the example text with the generated value. `.env` is ignored by Git; do not commit it or share its contents. You can also set the secret in the current PowerShell session instead:

```powershell
$env:DEVTRACK_SESSION_SECRET = (python -c "import secrets; print(secrets.token_urlsafe(32))")
```

A shell environment variable takes precedence over the `.env` value. Keep the same secret while you want existing browser sessions to remain valid. For HTTPS deployments, set `DEVTRACK_SESSION_HTTPS_ONLY=true` so the session cookie uses the `Secure` flag. Leave it unset for local HTTP development.

## Initialize the local database

The SQLite file `devtrack.db` is stored in the project root and ignored by Git. At startup, the app creates any missing tables for the models in `app/models.py`, including the tasks table. Existing tables and data are left in place; this does not update existing table schemas. A migration system has not been added yet.

Start the app as described below to initialize the database.

## Start the app

With the virtual environment active and `DEVTRACK_SESSION_SECRET` configured in the shell or `.env` file:

```powershell
python -m uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000>. Register at `/register` and sign in at `/login`. The dashboard at `/dashboard` links to your projects. Open a project to create, view, edit, and delete its tasks; task actions are available only to the owner of that project.

## Run tests

The tests use a separate temporary SQLite database and do not use the local `devtrack.db` file.

```powershell
python -m pytest
```

## Project structure

```text
devtrack/
|-- app/
|   |-- database.py
|   |-- dependencies.py
|   |-- main.py
|   |-- models.py
|   |-- security.py
|   |-- static/css/styles.css
|   `-- templates/
|       |-- dashboard.html
|       |-- home.html
|       |-- login.html
|       |-- project_create.html
|       |-- project_detail.html
|       |-- project_edit.html
|       |-- task_create.html
|       |-- task_edit.html
|       `-- register.html
|-- tests/
|-- requirements.txt
|-- AGENTS.md
`-- README.md
```
