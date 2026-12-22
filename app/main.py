from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

from .config import ROOT_DIR, settings
from .db import init_db
from .routes import auth, inference, workspace

@asynccontextmanager
async def lifespan(application: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Airmox Studio API",
    version="1.0.0",
    description="Self-hosted training studio for small GPT-style language models.",
    docs_url="/api-docs",
    redoc_url=None,
    lifespan=lifespan,
)
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.secret_key,
    session_cookie="airmox_session",
    same_site="lax",
    https_only=settings.cookie_secure,
    max_age=60 * 60 * 24 * 7,
)
app.mount("/static", StaticFiles(directory=str(ROOT_DIR / "app" / "static")), name="static")
templates = Jinja2Templates(directory=str(ROOT_DIR / "app" / "templates"))

app.include_router(auth.router)
app.include_router(workspace.router)
app.include_router(inference.router)


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    if not request.session.get("user_id"):
        return RedirectResponse(url="/login", status_code=303)
    return templates.TemplateResponse(request, "studio.html", {"max_upload_mb": settings.max_upload_mb})


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    if request.session.get("user_id"):
        return RedirectResponse(url="/", status_code=303)
    return templates.TemplateResponse(request, "login.html", {"allow_registration": settings.allow_registration})


@app.get("/health")
def health():
    return {"ok": True, "service": "Airmox Studio", "version": "1.0.0"}


@app.get("/robots.txt")
def robots():
    return HTMLResponse("User-agent: *\nDisallow: /\n", media_type="text/plain")
