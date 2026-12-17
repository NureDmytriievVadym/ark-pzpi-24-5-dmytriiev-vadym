"""Team audit-log endpoint."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select

from app.api.deps import DbSession, team_role_dependency
from app.models import AuditLog
from app.schemas import AuditLogRead

router = APIRouter(tags=["audit"])

ReaderDep = Depends(team_role_dependency())


@router.get("/teams/{team_id}/audit", response_model=list[AuditLogRead])
def list_audit(
    team_id: uuid.UUID,
    db: DbSession,
    _membership=ReaderDep,
    entity_type: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[AuditLog]:
    query = select(AuditLog).where(AuditLog.team_id == team_id)
    if entity_type:
        query = query.where(AuditLog.entity_type == entity_type)
    return list(
        db.scalars(
            query.order_by(AuditLog.created_at.desc()).limit(limit).offset(offset)
        ).all()
    )
