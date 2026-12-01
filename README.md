# DevTrack

DevTrack is a personal project and task management web app. It helps users organize projects, manage their tasks, and see progress and deadlines in one place. Each account can access only its own projects and tasks.

**Live demo:** [devtrack-qore.onrender.com](https://devtrack-qore.onrender.com/)

## Screenshots

### Dashboard

![DevTrack dashboard](screenshots/dashboard.png)

### Project details

![Project details with progress and deadlines](screenshots/project-details.png)

### Tasks

![Tasks within a project](screenshots/tasks.png)

## Key features

- Account registration, login, and logout.
- Create, view, edit, and delete personal projects and tasks.
- Track task status and priority, project progress, and project/task due dates.
- See completed and pending task counts on project details, with overdue indicators for unfinished tasks.
- Protected pages and server-side ownership checks for project and task actions.

## Technology stack

- **Backend:** Python, FastAPI, SQLAlchemy
- **Pages:** Jinja2 templates, HTML, CSS
- **Database:** SQLite for local development; PostgreSQL with Psycopg for production
- **Authentication:** signed-cookie sessions and Argon2 password hashing
- **Testing:** pytest and FastAPI TestClient

## Application architecture

The app is a server-rendered FastAPI application. Routes in `app/main.py` handle page requests and HTML form submissions. Dependencies provide the signed-in user and a SQLAlchemy database session; models in `app/models.py` define users, projects, and tasks. Routes render Jinja2 templates from `app/templates/`, while `app/static/css/styles.css` supplies the styling. Project progress is calculated from completed tasks rather than stored as a separate editable value.

A typical request flows from a browser form to a FastAPI route, which checks the session, validates the request and ownership, reads or updates data through SQLAlchemy, then renders a page or redirects after a successful change.

The following diagram shows the main components involved in handling a typical page request.

![DevTrack application architecture](screenshots/mermaid-diagram.png)

## Run locally

From the project folder, use PowerShell to create and activate a virtual environment and install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Generate a session secret:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Create a root-level `.env` file and set `DEVTRACK_SESSION_SECRET` to the generated value. `.env` is ignored by Git; do not commit it or share its contents. Alternatively, set the secret in the current PowerShell session:

```powershell
$env:DEVTRACK_SESSION_SECRET = (python -c "import secrets; print(secrets.token_urlsafe(32))")
```

Start the app:

```powershell
python -m uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000> and register an account. The local SQLite database, `devtrack.db`, is created in the project root at startup. Startup also adds the project `due_date` column to an older SQLite database when needed.

## Environment variables

The app loads `.env` from the project root at startup. A shell or deployment environment variable takes precedence over a value in `.env`.

| Variable | Required | Purpose |
|---|---|---|
| `DEVTRACK_SESSION_SECRET` | Yes | Signs the session cookie. Keep it private and stable to preserve existing sessions. |
| `DEVTRACK_DATABASE_URL` | No | SQLAlchemy database URL. If unset, the app uses the local `devtrack.db` SQLite file. For PostgreSQL, use the `postgresql+psycopg://` driver prefix. |
| `DEVTRACK_SESSION_HTTPS_ONLY` | No | Set to `true` for HTTPS deployments to mark the session cookie `Secure`. Leave unset for local HTTP development. |

## Run tests

Run the full test suite with:

```powershell
python -m pytest
```

Tests use an isolated in-memory SQLite database rather than the local `devtrack.db`. The suite covers registration and login, session and CSRF behavior, project and task creation/editing/deletion, ownership checks, validation, dashboard and project progress, and database initialization. This README does not claim a test run result.

## Security measures

- Passwords are stored as Argon2 hashes.
- Signed-cookie sessions expire after 30 minutes and use `SameSite=Lax`; the `Secure` cookie flag can be enabled for HTTPS deployments.
- State-changing forms validate a session CSRF token.
- Project and task reads and changes check the signed-in user's ownership.
- User-submitted fields are validated on the server, and Jinja2 templates use default escaping.

## Production deployment and operations

The live app is deployed on Render and uses Neon PostgreSQL. Configure `DEVTRACK_DATABASE_URL` in Render with the `postgresql+psycopg://` prefix. Set `DEVTRACK_SESSION_SECRET` as a private environment variable and set `DEVTRACK_SESSION_HTTPS_ONLY=true` for the HTTPS deployment. Do not put secrets or database URLs in source code, this README, or logs.

### Manual Neon backup

Install PostgreSQL client tools. In the Neon Console, open **Connect**, turn **Connection pooling** off, and copy the direct connection URL. `pg_dump` needs the standard `postgresql://` URL, not the app's SQLAlchemy `postgresql+psycopg://` URL.

Create the `DevTrackBackups` folder in your Windows user directory before running these commands. The secure prompt does not display the URL or place it in command history; the URL is briefly held in the current process environment while `pg_dump` runs:

```powershell
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\DevTrackBackups"

$secureUrl = Read-Host "Paste the direct Neon URL" -AsSecureString
$env:NEON_BACKUP_URL = [System.Net.NetworkCredential]::new("", $secureUrl).Password
pg_dump -Fc -d $env:NEON_BACKUP_URL -f "$env:USERPROFILE\DevTrackBackups\devtrack-backup.dump"
Remove-Item Env:NEON_BACKUP_URL
Remove-Variable secureUrl
```

Restore a custom-format archive with `pg_restore` into an appropriate target database. Keep backup files secure and outside the repository; do not commit them or connection details. See Neon’s [backup guide](https://github.com/neondatabase/website/blob/main/content/docs/manage/backup-pg-dump.md) for details.

## Known limitations and possible improvements

- The dashboard does not show task totals across all projects.
- There is no general database migration system yet; startup handles only missing tables and the existing SQLite project-deadline column update.

Possible next steps include adding dashboard-wide task totals and adopting a migration tool for future schema changes.

## Project structure

```text
devtrack/
|-- app/
|   |-- database.py       # Database engine and session setup
|   |-- dependencies.py   # Current-user dependency
|   |-- main.py           # FastAPI routes, sessions, and form handling
|   |-- models.py         # SQLAlchemy models
|   |-- security.py       # Password hashing and verification
|   |-- static/css/styles.css
|   `-- templates/        # Jinja2 pages
|-- screenshots/          # Deployed application screenshots
|-- tests/                # pytest suite
|-- requirements.txt
`-- README.md
```

## License

No license is currently specified in this repository.