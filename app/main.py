import os
import secrets
from datetime import date
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv

APP_DIR = Path(__file__).resolve().parent

# Load database and session settings before importing app modules that read them.
load_dotenv(APP_DIR.parent / ".env")

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.database import Base, engine, get_db, migrate_project_due_date
from app.dependencies import get_current_user
from app.models import Project, Task, User
from app.security import hash_password, verify_password

SESSION_SECRET = os.environ.get("DEVTRACK_SESSION_SECRET")
if not SESSION_SECRET:
    raise RuntimeError(
        "Set the DEVTRACK_SESSION_SECRET environment variable before starting DevTrack."
    )

SESSION_COOKIE_SECURE = os.environ.get("DEVTRACK_SESSION_HTTPS_ONLY", "").lower() in {
    "1",
    "true",
    "yes",
}

@asynccontextmanager
async def lifespan(_: FastAPI):
    """Create missing database tables when the local app starts."""
    Base.metadata.create_all(bind=engine)
    if engine.dialect.name == "sqlite":
        migrate_project_due_date(engine)
    yield


app = FastAPI(title="DevTrack", lifespan=lifespan)
app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET,
    max_age=30 * 60,
    same_site="lax",
    https_only=SESSION_COOKIE_SECURE,
)
app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")


def csrf_template_context(request: Request) -> dict[str, str]:
    """Make a per-session CSRF token available to every rendered form."""
    csrf_token = request.session.get("csrf_token")
    if not isinstance(csrf_token, str):
        csrf_token = secrets.token_urlsafe(32)
        request.session["csrf_token"] = csrf_token
    return {"csrf_token": csrf_token}


templates = Jinja2Templates(
    directory=APP_DIR / "templates",
    context_processors=[csrf_template_context],
)


async def validate_csrf_token(request: Request) -> None:
    """Reject a form submission without the token stored in this session."""
    form_data = await request.form()
    submitted_token = form_data.get("csrf_token")
    expected_token = request.session.get("csrf_token")
    if (
        not isinstance(submitted_token, str)
        or not isinstance(expected_token, str)
        or not secrets.compare_digest(submitted_token, expected_token)
    ):
        raise HTTPException(status_code=403, detail="Invalid CSRF token")


@app.get("/", name="home")
def home(
    request: Request,
    current_user: User | None = Depends(get_current_user),
):
    """Render the public DevTrack homepage."""
    return templates.TemplateResponse(
        request=request,
        name="home.html",
        context={"request": request, "current_user": current_user},
    )


@app.get("/dashboard", name="dashboard")
def dashboard(
    request: Request,
    current_user: User | None = Depends(get_current_user),
    database: Session = Depends(get_db),
):
    """Show the current user's dashboard and projects."""
    if current_user is None:
        return RedirectResponse(url="/login", status_code=303)

    projects = database.scalars(
        select(Project)
        .options(selectinload(Project.tasks))
        .where(Project.owner_id == current_user.id)
        .order_by(Project.id)
    ).all()
    project_progress = {
        project.id: (
            sum(1 for task in project.tasks if task.status == "completed")
            / len(project.tasks)
            * 100
            if project.tasks
            else 0
        )
        for project in projects
    }

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "request": request,
            "username": current_user.username,
            "projects": projects,
            "project_progress": project_progress,
        },
    )


@app.get("/projects/new", name="project_create")
def project_create_page(
    request: Request,
    current_user: User | None = Depends(get_current_user),
):
    """Display the form for creating a project."""
    if current_user is None:
        return RedirectResponse(url="/login", status_code=303)

    return templates.TemplateResponse(
        request=request,
        name="project_create.html",
        context={
            "request": request,
            "error": None,
            "name": "",
            "description": "",
            "due_date": "",
        },
    )


@app.post("/projects/new", name="project_create_submit")
async def create_project(
    request: Request,
    current_user: User | None = Depends(get_current_user),
    database: Session = Depends(get_db),
):
    """Create a project owned by the signed-in user."""
    if current_user is None:
        return RedirectResponse(url="/login", status_code=303)

    await validate_csrf_token(request)
    form_data = await request.form()
    name = str(form_data.get("name", "")).strip()
    description = str(form_data.get("description", "")).strip() or None
    due_date_value = str(form_data.get("due_date", "")).strip()
    due_date = None
    error = None

    if not name:
        error = "Please enter a project name."
    elif due_date_value:
        try:
            due_date = date.fromisoformat(due_date_value)
        except ValueError:
            error = "Please enter a valid due date."

    if error:
        return templates.TemplateResponse(
            request=request,
            name="project_create.html",
            context={
                "request": request,
                "error": error,
                "name": name,
                "description": description or "",
                "due_date": due_date_value,
            },
            status_code=400,
        )

    project = Project(
        name=name,
        description=description,
        due_date=due_date,
        owner=current_user,
    )
    database.add(project)
    database.commit()
    return RedirectResponse(url="/dashboard", status_code=303)


@app.get("/projects/{project_id}/tasks/new", name="task_create")
def task_create_page(
    project_id: int,
    request: Request,
    current_user: User | None = Depends(get_current_user),
    database: Session = Depends(get_db),
):
    """Display a task form for a project owned by the signed-in user."""
    if current_user is None:
        return RedirectResponse(url="/login", status_code=303)

    project = database.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.owner_id == current_user.id,
        )
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    return templates.TemplateResponse(
        request=request,
        name="task_create.html",
        context={
            "request": request,
            "project": project,
            "error": None,
            "title": "",
            "description": "",
            "status": "todo",
            "priority": "medium",
            "due_date": "",
        },
    )


@app.post("/projects/{project_id}/tasks/new", name="task_create_submit")
async def create_task(
    project_id: int,
    request: Request,
    current_user: User | None = Depends(get_current_user),
    database: Session = Depends(get_db),
):
    """Create a task only inside a project owned by the signed-in user."""
    if current_user is None:
        return RedirectResponse(url="/login", status_code=303)

    project = database.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.owner_id == current_user.id,
        )
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    await validate_csrf_token(request)
    form_data = await request.form()
    title = str(form_data.get("title", "")).strip()
    description = str(form_data.get("description", "")).strip() or None
    status = str(form_data.get("status", "todo")).strip()
    priority = str(form_data.get("priority", "medium")).strip()
    due_date_value = str(form_data.get("due_date", "")).strip()

    error = None
    due_date = None
    if not title:
        error = "Please enter a task title."
    elif status not in {"todo", "in_progress", "completed"}:
        error = "Please choose a valid task status."
    elif priority not in {"low", "medium", "high"}:
        error = "Please choose a valid task priority."
    elif due_date_value:
        try:
            due_date = date.fromisoformat(due_date_value)
        except ValueError:
            error = "Please enter a valid due date."

    if error:
        return templates.TemplateResponse(
            request=request,
            name="task_create.html",
            context={
                "request": request,
                "project": project,
                "error": error,
                "title": title,
                "description": description or "",
                "status": status,
                "priority": priority,
                "due_date": due_date_value,
            },
            status_code=400,
        )

    database.add(
        Task(
            title=title,
            description=description,
            status=status,
            priority=priority,
            due_date=due_date,
            project=project,
        )
    )
    database.commit()
    return RedirectResponse(url=f"/projects/{project.id}", status_code=303)


@app.get(
    "/projects/{project_id}/tasks/{task_id}/edit",
    name="task_edit",
)
def task_edit_page(
    project_id: int,
    task_id: int,
    request: Request,
    current_user: User | None = Depends(get_current_user),
    database: Session = Depends(get_db),
):
    """Display an edit form for a task in the signed-in user's project."""
    if current_user is None:
        return RedirectResponse(url="/login", status_code=303)

    task = database.scalar(
        select(Task)
        .join(Project, Task.project_id == Project.id)
        .where(
            Task.id == task_id,
            Task.project_id == project_id,
            Project.owner_id == current_user.id,
        )
    )
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    return templates.TemplateResponse(
        request=request,
        name="task_edit.html",
        context={
            "request": request,
            "project": task.project,
            "task": task,
            "error": None,
            "title": task.title,
            "description": task.description or "",
            "status": task.status,
            "priority": task.priority,
            "due_date": task.due_date.isoformat() if task.due_date else "",
        },
    )


@app.post(
    "/projects/{project_id}/tasks/{task_id}/edit",
    name="task_edit_submit",
)
async def update_task(
    project_id: int,
    task_id: int,
    request: Request,
    current_user: User | None = Depends(get_current_user),
    database: Session = Depends(get_db),
):
    """Update a task only when its project belongs to the signed-in user."""
    if current_user is None:
        return RedirectResponse(url="/login", status_code=303)

    task = database.scalar(
        select(Task)
        .join(Project, Task.project_id == Project.id)
        .where(
            Task.id == task_id,
            Task.project_id == project_id,
            Project.owner_id == current_user.id,
        )
    )
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    await validate_csrf_token(request)
    form_data = await request.form()
    title = str(form_data.get("title", "")).strip()
    description = str(form_data.get("description", "")).strip() or None
    status = str(form_data.get("status", "todo")).strip()
    priority = str(form_data.get("priority", "medium")).strip()
    due_date_value = str(form_data.get("due_date", "")).strip()

    error = None
    due_date = None
    if not title:
        error = "Please enter a task title."
    elif status not in {"todo", "in_progress", "completed"}:
        error = "Please choose a valid task status."
    elif priority not in {"low", "medium", "high"}:
        error = "Please choose a valid task priority."
    elif due_date_value:
        try:
            due_date = date.fromisoformat(due_date_value)
        except ValueError:
            error = "Please enter a valid due date."

    if error:
        return templates.TemplateResponse(
            request=request,
            name="task_edit.html",
            context={
                "request": request,
                "project": task.project,
                "task": task,
                "error": error,
                "title": title,
                "description": description or "",
                "status": status,
                "priority": priority,
                "due_date": due_date_value,
            },
            status_code=400,
        )

    task.title = title
    task.description = description
    task.status = status
    task.priority = priority
    task.due_date = due_date
    database.commit()
    return RedirectResponse(url=f"/projects/{project_id}", status_code=303)


@app.get("/projects/{project_id}", name="project_detail")
def project_detail(
    project_id: int,
    request: Request,
    current_user: User | None = Depends(get_current_user),
    database: Session = Depends(get_db),
):
    """Show a project only when it belongs to the signed-in user."""
    if current_user is None:
        return RedirectResponse(url="/login", status_code=303)

    project = database.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.owner_id == current_user.id,
        )
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    tasks = database.scalars(
        select(Task).where(Task.project_id == project.id).order_by(Task.id)
    ).all()
    total_tasks = len(tasks)
    completed_tasks = sum(1 for task in tasks if task.status == "completed")
    pending_tasks = sum(
        1 for task in tasks if task.status in {"todo", "in_progress"}
    )
    progress_percentage = (
        completed_tasks / total_tasks * 100 if total_tasks else 0
    )

    return templates.TemplateResponse(
        request=request,
        name="project_detail.html",
        context={
            "request": request,
            "project": project,
            "tasks": tasks,
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "pending_tasks": pending_tasks,
            "progress_percentage": progress_percentage,
            "today": date.today(),
        },
    )


@app.get("/projects/{project_id}/edit", name="project_edit")
def project_edit_page(
    project_id: int,
    request: Request,
    current_user: User | None = Depends(get_current_user),
    database: Session = Depends(get_db),
):
    """Display the edit form for a project owned by the signed-in user."""
    if current_user is None:
        return RedirectResponse(url="/login", status_code=303)

    project = database.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.owner_id == current_user.id,
        )
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    return templates.TemplateResponse(
        request=request,
        name="project_edit.html",
        context={
            "request": request,
            "project": project,
            "error": None,
            "name": project.name,
            "description": project.description or "",
            "due_date": project.due_date.isoformat() if project.due_date else "",
        },
    )


@app.post("/projects/{project_id}/edit", name="project_edit_submit")
async def update_project(
    project_id: int,
    request: Request,
    current_user: User | None = Depends(get_current_user),
    database: Session = Depends(get_db),
):
    """Update a project owned by the signed-in user."""
    if current_user is None:
        return RedirectResponse(url="/login", status_code=303)

    project = database.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.owner_id == current_user.id,
        )
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    await validate_csrf_token(request)
    form_data = await request.form()
    name = str(form_data.get("name", "")).strip()
    description = str(form_data.get("description", "")).strip() or None
    due_date_value = str(form_data.get("due_date", "")).strip()
    due_date = None
    error = None

    if not name:
        error = "Please enter a project name."
    elif due_date_value:
        try:
            due_date = date.fromisoformat(due_date_value)
        except ValueError:
            error = "Please enter a valid due date."

    if error:
        return templates.TemplateResponse(
            request=request,
            name="project_edit.html",
            context={
                "request": request,
                "project": project,
                "error": error,
                "name": name,
                "description": description or "",
                "due_date": due_date_value,
            },
            status_code=400,
        )

    project.name = name
    project.description = description
    project.due_date = due_date
    database.commit()
    return RedirectResponse(url=f"/projects/{project.id}", status_code=303)


@app.post("/projects/{project_id}/delete", name="project_delete")
async def delete_project(
    project_id: int,
    request: Request,
    current_user: User | None = Depends(get_current_user),
    database: Session = Depends(get_db),
):
    """Delete a project owned by the signed-in user."""
    if current_user is None:
        return RedirectResponse(url="/login", status_code=303)

    project = database.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.owner_id == current_user.id,
        )
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    await validate_csrf_token(request)
    database.delete(project)
    database.commit()
    return RedirectResponse(url="/dashboard", status_code=303)


@app.post(
    "/projects/{project_id}/tasks/{task_id}/delete",
    name="task_delete",
)
async def delete_task(
    project_id: int,
    task_id: int,
    request: Request,
    current_user: User | None = Depends(get_current_user),
    database: Session = Depends(get_db),
):
    """Delete a task only when it belongs to the signed-in user's project."""
    if current_user is None:
        return RedirectResponse(url="/login", status_code=303)

    task = database.scalar(
        select(Task)
        .join(Project, Task.project_id == Project.id)
        .where(
            Task.id == task_id,
            Task.project_id == project_id,
            Project.owner_id == current_user.id,
        )
    )
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    await validate_csrf_token(request)
    database.delete(task)
    database.commit()
    return RedirectResponse(url=f"/projects/{project_id}", status_code=303)


@app.get("/register", name="register")
def register_page(request: Request, registered: bool = False):
    """Display the user registration form."""
    return templates.TemplateResponse(
        request=request,
        name="register.html",
        context={
            "request": request,
            "error": None,
            "username": "",
            "email": "",
            "registered": registered,
        },
    )


@app.post("/register", name="register_submit")
async def register_user(request: Request, database: Session = Depends(get_db)):
    """Validate and save a new user with a hashed password."""
    await validate_csrf_token(request)
    form_data = await request.form()
    username = str(form_data.get("username", "")).strip()
    email = str(form_data.get("email", "")).strip()
    password = str(form_data.get("password", ""))

    if not username or not email or not password:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={
                "request": request,
                "error": "Please fill in your username, email, and password.",
                "username": username,
                "email": email,
                "registered": False,
            },
            status_code=400,
        )

    existing_user = database.scalar(
        select(User).where((User.username == username) | (User.email == email))
    )
    if existing_user is not None:
        if existing_user.username == username and existing_user.email == email:
            error = "That username and email are already registered."
        elif existing_user.username == username:
            error = "That username is already registered."
        else:
            error = "That email is already registered."
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={
                "request": request,
                "error": error,
                "username": username,
                "email": email,
                "registered": False,
            },
            status_code=400,
        )

    database.add(
        User(
            username=username,
            email=email,
            hashed_password=hash_password(password),
        )
    )
    try:
        database.commit()
    except IntegrityError:
        database.rollback()
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={
                "request": request,
                "error": "That username or email is already registered.",
                "username": username,
                "email": email,
                "registered": False,
            },
            status_code=400,
        )

    return RedirectResponse(url="/register?registered=true", status_code=303)


@app.get("/login", name="login")
def login_page(request: Request, verified: bool = False):
    """Display the login form."""
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={
            "request": request,
            "error": None,
            "username": "",
            "verified": verified,
        },
    )


@app.post("/login", name="login_submit")
async def verify_login(request: Request, database: Session = Depends(get_db)):
    """Verify submitted credentials without creating a login session."""
    await validate_csrf_token(request)
    form_data = await request.form()
    username = str(form_data.get("username", "")).strip()
    password = str(form_data.get("password", ""))

    user = database.scalar(select(User).where(User.username == username)) if username else None
    if user is None or not password or not verify_password(password, user.hashed_password):
        request.session.clear()
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "request": request,
                "error": "Username or password is incorrect.",
                "username": username,
                "verified": False,
            },
            status_code=400,
        )

    request.session.clear()
    request.session["user_id"] = user.id
    request.session["csrf_token"] = secrets.token_urlsafe(32)
    return RedirectResponse(url="/dashboard", status_code=303)


@app.post("/logout", name="logout")
async def logout(request: Request):
    """Clear the current signed-cookie session."""
    await validate_csrf_token(request)
    request.session.clear()
    return RedirectResponse(url="/login", status_code=303)
