"""Current-user profile, data export and account deletion endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, DbSession
from app.models import Task, TeamMember, TimeSession, User
from app.schemas import UserRead, UserUpdate
from app.services.admin import anonymize_user

router = APIRouter(prefix="/users", tags=["users"])


@router.patch("/me", response_model=UserRead)
def update_me(payload: UserUpdate, user: CurrentUser, db: DbSession) -> User:
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return user


@router.get("/me/export")
def export_my_data(user: CurrentUser, db: DbSession) -> dict:
    memberships = list(
        db.scalars(select(TeamMember).where(TeamMember.user_id == user.id)).all()
    )
    created_tasks = list(
        db.scalars(select(Task).where(Task.created_by_id == user.id)).all()
    )
    assigned_tasks = list(
        db.scalars(select(Task).where(Task.assignee_id == user.id)).all()
    )
    sessions = list(
        db.scalars(select(TimeSession).where(TimeSession.user_id == user.id)).all()
    )
    return {
        "profile": {
            "id": str(user.id),
            "email": user.email,
            "display_name": user.display_name,
            "locale": user.locale,
            "timezone": user.timezone,
            "created_at": user.created_at.isoformat(),
            "last_login_at": user.last_login_at.isoformat()
            if user.last_login_at
            else None,
        },
        "team_memberships": [
            {
                "team_id": str(item.team_id),
                "role": item.role.value,
                "joined_at": item.joined_at.isoformat(),
            }
            for item in memberships
        ],
        "created_tasks": [
            {"id": str(task.id), "title": task.title, "due_at": task.due_at.isoformat() if task.due_at else None}
            for task in created_tasks
        ],
        "assigned_tasks": [
            {"id": str(task.id), "title": task.title, "status": task.status.value}
            for task in assigned_tasks
        ],
        "time_sessions": [
            {
                "id": str(item.id),
                "task_id": str(item.task_id) if item.task_id else None,
                "started_at": item.started_at.isoformat(),
                "ended_at": item.ended_at.isoformat(),
                "duration_seconds": item.duration_seconds,
                "source": item.source.value,
            }
            for item in sessions
        ],
    }


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_account(user: CurrentUser, db: DbSession) -> None:
    try:
        anonymize_user(db, user, user.id, self_delete=True)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc
    db.commit()
