# DevTrack

DevTrack is a personal project and task management web application built with FastAPI, SQLAlchemy, SQLite, Jinja2, and HTML/CSS.

## Current features

- User registration with unique usernames and email addresses. Passwords are stored as Argon2 hashes.
- Login checks credentials and creates a signed-cookie session. Invalid credentials receive a generic error.
- Logout clears the session.
- A protected `/dashboard` page welcomes the signed-in user by username. Visitors without a valid session are redirected to `/login`.
- A public homepage describing the planned app.

Project and task creation, editing, deletion, and dashboard totals are **not implemented yet**.

## Install and configure

From the project folder, use PowerShell to create and activate a virtual environment and install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Set a private session-signing secret in the current PowerShell session. This example generates a random value; do not commit the secret or use a fixed example value in production.

```powershell
$env:DEVTRACK_SESSION_SECRET = (python -c "import secrets; print(secrets.token_urlsafe(32))")
```

Keep the same secret while you want existing browser sessions to remain valid. For HTTPS deployments, also set `$env:DEVTRACK_SESSION_HTTPS_ONLY = "true"` so the session cookie uses the `Secure` flag. Leave that setting unset for local HTTP development.

## Initialize the local database

The SQLite file `devtrack.db` is stored in the project root and ignored by Git. When the app starts, it creates any missing tables for the models in `app/models.py`. Existing tables and data are left in place; this setup does not alter existing table schemas. A migration system has not been added yet.

Start the app as described below to initialize the database.

## Start the app

With the virtual environment active and `DEVTRACK_SESSION_SECRET` set:

```powershell
python -m uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000>. Registration is at `/register`, login is at `/login`, and a signed-in user can visit `/dashboard`. Logout is handled by `POST /logout`.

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
|       `-- register.html
|-- tests/
|-- requirements.txt
|-- AGENTS.md
`-- README.md
```
