"""Audit-log helper."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.models import AuditLog


def record_audit(
    db: Session,
    *,
    team_id: uuid.UUID | None,
    actor_id: uuid.UUID | None,
    entity_type: str,
    entity_id: uuid.UUID,
    action: str,
    payload: dict | None = None,
) -> AuditLog:
    """Add an audit record to the current transaction."""
    entry = AuditLog(
        team_id=team_id,
        actor_id=actor_id,
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        payload=payload or {},
    )
    db.add(entry)
    return entry
