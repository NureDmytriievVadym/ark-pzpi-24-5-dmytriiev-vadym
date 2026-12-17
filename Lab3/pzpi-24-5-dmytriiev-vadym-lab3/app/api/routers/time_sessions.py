"""Time-session tracking and plan/fact summary endpoints."""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select

from app.api.deps import (
    CurrentUser,
    DbSession,
    require_team_member,
    team_role_dependency,
)
from app.enums import TeamRole
from app.models import Task, TeamMember, TimeSession
from app.schemas import TimeSessionCreate, TimeSessionRead, TimeSessionSummary
from app.services.audit import record_audit

router = APIRouter(tags=["time"])

WriterDep = Depends(team_role_dependency({TeamRole.OWNER, TeamRole.ADMIN, TeamRole.MEMBER}))
ReaderDep = Depends(team_role_dependency())


@router.post(
    "/teams/{team_id}/time-sessions",
    response_model=TimeSessionRead,
    status_code=status.HTTP_201_CREATED,
)
def create_time_session(
    team_id: uuid.UUID,
    payload: TimeSessionCreate,
    user: CurrentUser,
    db: DbSession,
    _membership: TeamMember = WriterDep,
) -> TimeSession:
    if payload.task_id is not None:
        task = db.get(Task, payload.task_id)
        if task is None or task.team_id != team_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Task must belong to the same team",
            )
    duration_seconds = int((payload.ended_at - payload.started_at).total_seconds())
    session = TimeSession(
        team_id=team_id,
        task_id=payload.task_id,
        user_id=user.id,
        source=payload.source,
        started_at=payload.started_at,
        ended_at=payload.ended_at,
        duration_seconds=duration_seconds,
        note=payload.note,
    )
    db.add(session)
    db.flush()
    record_audit(
        db,
        team_id=team_id,
        actor_id=user.id,
        entity_type="time_session",
        entity_id=session.id,
        action="created",
        payload={
            "task_id": str(session.task_id) if session.task_id else None,
            "duration_seconds": session.duration_seconds,
            "source": session.source.value,
        },
    )
    db.commit()
    db.refresh(session)
    return session


@router.get("/teams/{team_id}/time-sessions", response_model=list[TimeSessionRead])
def list_time_sessions(
    team_id: uuid.UUID,
    db: DbSession,
    _membership: TeamMember = ReaderDep,
    task_id: uuid.UUID | None = None,
    user_id: uuid.UUID | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
) -> list[TimeSession]:
    query = select(TimeSession).where(TimeSession.team_id == team_id)
    if task_id is not None:
        query = query.where(TimeSession.task_id == task_id)
    if user_id is not None:
        query = query.where(TimeSession.user_id == user_id)
    if start is not None:
        query = query.where(TimeSession.ended_at > start)
    if end is not None:
        query = query.where(TimeSession.started_at < end)
    return list(db.scalars(query.order_by(TimeSession.started_at.desc())).all())


@router.get(
    "/teams/{team_id}/time-sessions/summary",
    response_model=list[TimeSessionSummary],
)
def time_summary(
    team_id: uuid.UUID,
    db: DbSession,
    _membership: TeamMember = ReaderDep,
) -> list[TimeSessionSummary]:
    rows = db.execute(
        select(
            Task.id,
            Task.title,
            func.coalesce(Task.estimate_minutes, 0),
            func.coalesce(func.sum(TimeSession.duration_seconds), 0),
            func.count(TimeSession.id),
        )
        .outerjoin(TimeSession, TimeSession.task_id == Task.id)
        .where(Task.team_id == team_id)
        .group_by(Task.id, Task.title, Task.estimate_minutes)
        .order_by(Task.due_at.nulls_last(), Task.created_at)
    ).all()
    return [
        TimeSessionSummary(
            task_id=task_id,
            task_title=title,
            planned_minutes=int(planned or 0),
            actual_minutes=int(round(seconds / 60)),
            sessions_count=int(count),
        )
        for task_id, title, planned, seconds, count in rows
    ]


@router.get("/time-sessions/{session_id}", response_model=TimeSessionRead)
def get_time_session(
    session_id: uuid.UUID, user: CurrentUser, db: DbSession
) -> TimeSession:
    session = db.get(TimeSession, session_id)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Time session not found"
        )
    require_team_member(db, session.team_id, user)
    return session
