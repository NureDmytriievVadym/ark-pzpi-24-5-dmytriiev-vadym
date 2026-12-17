"""Business-logic endpoints: conflicts, priorities and plan/fact analytics."""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Query

from app.api.deps import DbSession, team_role_dependency
from app.models import TeamMember
from app.schemas import (
    ConflictReport,
    PlanFactReport,
    PriorityReport,
)
from app.services.admin import get_system_settings
from app.services.analytics import build_plan_fact
from app.services.conflicts import detect_conflicts, priority_report

router = APIRouter(tags=["business"])

ReaderDep = Depends(team_role_dependency())


@router.get("/teams/{team_id}/conflicts", response_model=ConflictReport)
def team_conflicts(
    team_id: uuid.UUID,
    db: DbSession,
    _membership: TeamMember = ReaderDep,
    capacity_minutes: int | None = Query(default=None, ge=30, le=1440),
) -> dict:
    capacity = capacity_minutes
    if capacity is None:
        capacity = int(get_system_settings(db)["daily_capacity_minutes"])
    return detect_conflicts(
        db,
        team_id,
        daily_capacity_minutes=capacity,
    )


@router.get("/teams/{team_id}/priority", response_model=PriorityReport)
def team_priority(
    team_id: uuid.UUID,
    db: DbSession,
    _membership: TeamMember = ReaderDep,
) -> dict:
    return priority_report(db, team_id)


@router.get("/teams/{team_id}/analytics/plan-fact", response_model=PlanFactReport)
def team_plan_fact(
    team_id: uuid.UUID,
    db: DbSession,
    _membership: TeamMember = ReaderDep,
    start: datetime | None = None,
    end: datetime | None = None,
) -> dict:
    return build_plan_fact(db, team_id, start=start, end=end)
