from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates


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
