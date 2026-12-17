"""Plan query helpers."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.enums import PlanStatus
from app.models import Plan


def latest_approved_plan_version(db: Session, team_id: uuid.UUID) -> int | None:
    """Return the newest approved plan version for a team, if any."""
    return db.scalar(
        select(Plan.version)
        .where(Plan.team_id == team_id, Plan.status == PlanStatus.APPROVED)
        .order_by(Plan.version.desc())
        .limit(1)
    )
