"""FastAPI application entry point for the Calure server."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routers import (
    admin,
    audit,
    auth,
    business,
    calendar,
    devices,
    documents,
    plans,
    tasks,
    teams,
    time_sessions,
    users,
)
from app.core.config import settings

WEB_DIR = Path(__file__).resolve().parent / "web"

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description=(
        "Calure server: teams, tasks, dependencies, conflict detection, "
        "planning, plan/fact analytics, administration and IoT device sync."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (
    auth.router,
    users.router,
    teams.router,
    tasks.router,
    calendar.router,
    documents.router,
    plans.router,
    time_sessions.router,
    audit.router,
    business.router,
    devices.router,
    admin.router,
):
    app.include_router(router, prefix=settings.api_prefix)

if WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")

    @app.get("/", include_in_schema=False)
    def web_console() -> FileResponse:
        return FileResponse(WEB_DIR / "index.html")


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name}
