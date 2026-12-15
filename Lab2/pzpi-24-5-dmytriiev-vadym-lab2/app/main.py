"""FastAPI application entry point for the Calure server."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routers import (
    audit,
    auth,
    calendar,
    documents,
    plans,
    tasks,
    teams,
    time_sessions,
    users,
)
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description=(
        "REST API for collaborative study planning: teams, tasks, dependencies, "
        "calendar, LLM extraction confirmation, plans and time tracking."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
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
):
    app.include_router(router, prefix=settings.api_prefix)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name}
