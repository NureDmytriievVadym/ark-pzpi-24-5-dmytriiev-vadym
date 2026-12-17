"""Plan draft, approval and rejection endpoints."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select, update

from app.api.deps import (
    CurrentUser,
    DbSession,
    require_team_member,
    team_role_dependency,
)
from app.enums import PlanStatus, TeamRole
from app.models import Plan, PlanComment, TeamMember
from app.schemas import (
    PlanCommentCreate,
    PlanCommentRead,
    PlanCreate,
    PlanGenerateRequest,
    PlanRead,
    PlanRejectRequest,
)
from app.services.audit import record_audit
from app.services.conflicts import generate_schedule

router = APIRouter(tags=["plans"])

WriterDep = Depends(team_role_dependency({TeamRole.OWNER, TeamRole.ADMIN, TeamRole.MEMBER}))


def _get_plan(db: Session, plan_id: uuid.UUID) -> Plan:
    plan = db.get(Plan, plan_id)
    if plan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found")
    return plan


@router.post(
    "/teams/{team_id}/plans/generate",
    response_model=PlanRead,
    status_code=status.HTTP_201_CREATED,
)
def generate_plan(
    team_id: uuid.UUID,
    payload: PlanGenerateRequest,
    user: CurrentUser,
    db: DbSession,
    _membership: TeamMember = WriterDep,
) -> Plan:
    schedule = generate_schedule(
        db,
        team_id,
        start_date=payload.start_date,
        daily_capacity_minutes=payload.daily_capacity_minutes,
        workday_start_hour=payload.workday_start_hour,
    )
    current_max = db.scalar(
        select(func.coalesce(func.max(Plan.version), 0)).where(Plan.team_id == team_id)
    )
    plan = Plan(
        team_id=team_id,
        version=int(current_max or 0) + 1,
        status=PlanStatus.DRAFT,
        snapshot={"schedule": schedule},
        notes=payload.notes or "Чернетку плану сформовано автоматично з урахуванням залежностей.",
        created_by_id=user.id,
    )
    db.add(plan)
    db.flush()
    record_audit(
        db,
        team_id=team_id,
        actor_id=user.id,
        entity_type="plan",
        entity_id=plan.id,
        action="generated",
        payload={
            "version": plan.version,
            "entries": len(schedule["entries"]),
            "unscheduled": len(schedule["unscheduled"]),
        },
    )
    db.commit()
    db.refresh(plan)
    return plan


@router.post(
    "/teams/{team_id}/plans",
    response_model=PlanRead,
    status_code=status.HTTP_201_CREATED,
)
def create_plan(
    team_id: uuid.UUID,
    payload: PlanCreate,
    user: CurrentUser,
    db: DbSession,
    _membership: TeamMember = WriterDep,
) -> Plan:
    current_max = db.scalar(
        select(func.coalesce(func.max(Plan.version), 0)).where(Plan.team_id == team_id)
    )
    plan = Plan(
        team_id=team_id,
        version=int(current_max or 0) + 1,
        status=PlanStatus.DRAFT,
        snapshot=payload.snapshot,
        notes=payload.notes,
        created_by_id=user.id,
    )
    db.add(plan)
    db.flush()
    record_audit(
        db,
        team_id=team_id,
        actor_id=user.id,
        entity_type="plan",
        entity_id=plan.id,
        action="created",
        payload={"version": plan.version},
    )
    db.commit()
    db.refresh(plan)
    return plan


@router.get("/teams/{team_id}/plans", response_model=list[PlanRead])
def list_plans(
    team_id: uuid.UUID,
    db: DbSession,
    _membership: TeamMember = Depends(team_role_dependency()),
) -> list[Plan]:
    return list(
        db.scalars(
            select(Plan)
            .where(Plan.team_id == team_id)
            .order_by(Plan.version.desc())
        ).all()
    )


@router.get("/plans/{plan_id}", response_model=PlanRead)
def get_plan(plan_id: uuid.UUID, user: CurrentUser, db: DbSession) -> Plan:
    plan = _get_plan(db, plan_id)
    require_team_member(db, plan.team_id, user)
    return plan


@router.post("/plans/{plan_id}/approve", response_model=PlanRead)
def approve_plan(
    plan_id: uuid.UUID,
    user: CurrentUser,
    db: DbSession,
) -> Plan:
    plan = _get_plan(db, plan_id)
    require_team_member(db, plan.team_id, user, {TeamRole.OWNER, TeamRole.ADMIN})
    if plan.status == PlanStatus.APPROVED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Plan is already approved"
        )
    db.execute(
        update(Plan)
        .where(
            Plan.team_id == plan.team_id,
            Plan.status == PlanStatus.APPROVED,
            Plan.id != plan.id,
        )
        .values(status=PlanStatus.SUPERSEDED)
    )
    plan.status = PlanStatus.APPROVED
    plan.approved_by_id = user.id
    plan.approved_at = datetime.now(timezone.utc)
    record_audit(
        db,
        team_id=plan.team_id,
        actor_id=user.id,
        entity_type="plan",
        entity_id=plan.id,
        action="approved",
        payload={"version": plan.version},
    )
    db.commit()
    db.refresh(plan)
    return plan


@router.post("/plans/{plan_id}/reject", response_model=PlanRead)
def reject_plan(
    plan_id: uuid.UUID,
    payload: PlanRejectRequest,
    user: CurrentUser,
    db: DbSession,
) -> Plan:
    plan = _get_plan(db, plan_id)
    require_team_member(db, plan.team_id, user, {TeamRole.OWNER, TeamRole.ADMIN})
    if plan.status == PlanStatus.APPROVED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Approved plan cannot be rejected",
        )
    plan.status = PlanStatus.REJECTED
    if payload.notes:
        plan.notes = payload.notes
    record_audit(
        db,
        team_id=plan.team_id,
        actor_id=user.id,
        entity_type="plan",
        entity_id=plan.id,
        action="rejected",
        payload={"version": plan.version, "notes": payload.notes},
    )
    db.commit()
    db.refresh(plan)
    return plan


@router.get("/plans/{plan_id}/comments", response_model=list[PlanCommentRead])
def list_plan_comments(
    plan_id: uuid.UUID,
    user: CurrentUser,
    db: DbSession,
) -> list[PlanComment]:
    plan = _get_plan(db, plan_id)
    require_team_member(db, plan.team_id, user)
    return list(
        db.scalars(
            select(PlanComment)
            .where(PlanComment.plan_id == plan_id)
            .order_by(PlanComment.created_at)
        ).all()
    )


@router.post(
    "/plans/{plan_id}/comments",
    response_model=PlanCommentRead,
    status_code=status.HTTP_201_CREATED,
)
def add_plan_comment(
    plan_id: uuid.UUID,
    payload: PlanCommentCreate,
    user: CurrentUser,
    db: DbSession,
) -> PlanComment:
    plan = _get_plan(db, plan_id)
    require_team_member(
        db, plan.team_id, user, {TeamRole.OWNER, TeamRole.ADMIN, TeamRole.MEMBER}
    )
    comment = PlanComment(
        plan_id=plan.id,
        team_id=plan.team_id,
        author_id=user.id,
        body=payload.body.strip(),
    )
    db.add(comment)
    db.flush()
    record_audit(
        db,
        team_id=plan.team_id,
        actor_id=user.id,
        entity_type="plan_comment",
        entity_id=comment.id,
        action="created",
        payload={"plan_id": str(plan.id), "version": plan.version},
    )
    db.commit()
    db.refresh(comment)
    return comment
