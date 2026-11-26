from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import hash_password


APP_DIR = Path(__file__).resolve().parent

app = FastAPI(title="DevTrack")
app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
templates = Jinja2Templates(directory=APP_DIR / "templates")


@app.get("/", name="home")
def home(request: Request):
    """Render the public DevTrack homepage."""
    return templates.TemplateResponse(
        request=request,
        name="home.html",
        context={"request": request},
    )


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
