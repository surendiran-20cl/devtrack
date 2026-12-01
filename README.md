# DevTrack

DevTrack is a personal project and task management web application built with FastAPI, SQLAlchemy, SQLite, Jinja2, and HTML/CSS. Users can register, sign in, and manage their own projects and the tasks in those projects.

## Current features

- User registration with unique usernames and email addresses. Passwords are stored as Argon2 hashes.
- Login uses a signed-cookie session. Successful login redirects to `/dashboard`; invalid credentials show a generic error on the login page.
- Logout clears the session using `POST /logout`.
- The protected dashboard lists only the signed-in user's projects, shows each project's task-based progress and optional deadline, and provides an empty state when there are no projects.
- Users can create, view, edit, and delete their own projects. Project lookups and changes check ownership; another user's project returns a not-found response.
- Users can create, view, edit, and delete tasks from their project detail page. Each task belongs to one project and has a required title, optional description, status (`todo`, `in_progress`, or `completed`), priority (`low`, `medium`, or `high`), and optional calendar due date.
- Project detail pages show task-based progress, completed and pending task counts, the optional project deadline, and an empty state when there are no tasks. Tasks past their due date are marked overdue unless completed.
- Task lists show the title, status, priority, and due date, with an empty state for projects without tasks. New tasks default to `todo` status and `medium` priority.
- Task pages and actions require sign-in and verify ownership through the parent project. A task ID by itself does not grant access; another user's project or tasks return a not-found response. Task forms validate required titles, status, priority, and due dates on the server.
- Homepage navigation shows Register and Log in when signed out, and Dashboard and Log out when signed in.

Task totals across all projects are not shown on the dashboard.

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

## Production operations

In Render, set `DEVTRACK_DATABASE_URL` to the Neon connection URL with the `postgresql+psycopg://` prefix. Keep it and `DEVTRACK_SESSION_SECRET` in Render’s private environment settings; don’t put either value in source code, the README, or logs. Generate a random session secret and keep it stable so existing sessions remain valid. Set `DEVTRACK_SESSION_HTTPS_ONLY=true` for the HTTPS deployment.

To make a manual backup, install PostgreSQL client tools. In the Neon Console, open **Connect**, turn **Connection pooling** off, and copy the direct connection URL. For `pg_dump`, use the standard `postgresql://` URL shown by Neon, not the app’s SQLAlchemy `postgresql+psycopg://` URL.

Create the `DevTrackBackups` folder in your Windows user directory before running these commands. They prompt without displaying the URL or saving it in command history. The URL is briefly held in the current process environment while `pg_dump` runs:

```powershell
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\DevTrackBackups"

$secureUrl = Read-Host "Paste the direct Neon URL" -AsSecureString
$env:NEON_BACKUP_URL = [System.Net.NetworkCredential]::new("", $secureUrl).Password
pg_dump -Fc -d $env:NEON_BACKUP_URL -f "$env:USERPROFILE\DevTrackBackups\devtrack-backup.dump"
Remove-Item Env:NEON_BACKUP_URL
Remove-Variable secureUrl
```

Restore a custom-format backup with `pg_restore` into an appropriate target database. Keep backup files secure and outside the repository; don’t commit them or connection details. Neon’s [backup guide](https://github.com/neondatabase/website/blob/main/content/docs/manage/backup-pg-dump.md) recommends using a direct, unpooled connection for dumps.
## Initialize the local database

The SQLite file `devtrack.db` is stored in the project root and ignored by Git. At startup, the app creates any missing tables for the models in `app/models.py`, including the tasks table. For an older database without the project `due_date` column, startup adds that column while preserving existing data. There is no general migration system yet, so future schema changes will need a deliberate migration.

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
