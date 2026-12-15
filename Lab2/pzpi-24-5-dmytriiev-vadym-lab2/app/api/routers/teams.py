"""Team and membership endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select

from app.api.deps import CurrentUser, DbSession, team_role_dependency
from app.enums import TeamRole
from app.models import Team, TeamMember, User
from app.schemas import (
    TeamCreate,
    TeamMemberAdd,
    TeamMemberRead,
    TeamMemberUpdate,
    TeamRead,
    TeamUpdate,
)
from app.services.audit import record_audit

router = APIRouter(prefix="/teams", tags=["teams"])

MemberDep = Depends(team_role_dependency())
AdminDep = Depends(team_role_dependency({TeamRole.OWNER, TeamRole.ADMIN}))
OwnerDep = Depends(team_role_dependency({TeamRole.OWNER}))


@router.post("", response_model=TeamRead, status_code=status.HTTP_201_CREATED)
def create_team(payload: TeamCreate, user: CurrentUser, db: DbSession) -> Team:
    team = Team(
        name=payload.name.strip(),
        description=payload.description,
        owner_id=user.id,
    )
    db.add(team)
    db.flush()
    db.add(TeamMember(team_id=team.id, user_id=user.id, role=TeamRole.OWNER))
    record_audit(
        db,
        team_id=team.id,
        actor_id=user.id,
        entity_type="team",
        entity_id=team.id,
        action="created",
        payload={"name": team.name},
    )
    db.commit()
    db.refresh(team)
    return team


@router.get("", response_model=list[TeamRead])
def list_teams(user: CurrentUser, db: DbSession) -> list[Team]:
    return list(
        db.scalars(
            select(Team)
            .join(TeamMember, TeamMember.team_id == Team.id)
            .where(TeamMember.user_id == user.id)
            .order_by(Team.created_at)
        ).all()
    )


@router.get("/{team_id}", response_model=TeamRead)
def get_team(
    team_id: uuid.UUID,
    db: DbSession,
    _membership: TeamMember = MemberDep,
) -> Team:
    team = db.get(Team, team_id)
    if team is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")
    return team


@router.patch("/{team_id}", response_model=TeamRead)
def update_team(
    team_id: uuid.UUID,
    payload: TeamUpdate,
    user: CurrentUser,
    db: DbSession,
    _membership: TeamMember = AdminDep,
) -> Team:
    team = db.get(Team, team_id)
    if team is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(team, field, value)
    record_audit(
        db,
        team_id=team.id,
        actor_id=user.id,
        entity_type="team",
        entity_id=team.id,
        action="updated",
        payload={"fields": sorted(data)},
    )
    db.commit()
    db.refresh(team)
    return team


@router.delete("/{team_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_team(
    team_id: uuid.UUID,
    user: CurrentUser,
    db: DbSession,
    _membership: TeamMember = OwnerDep,
) -> None:
    team = db.get(Team, team_id)
    if team is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")
    db.delete(team)
    db.commit()


@router.get("/{team_id}/members", response_model=list[TeamMemberRead])
def list_members(
    team_id: uuid.UUID,
    db: DbSession,
    _membership: TeamMember = MemberDep,
) -> list[TeamMember]:
    return list(
        db.scalars(
            select(TeamMember)
            .where(TeamMember.team_id == team_id)
            .order_by(TeamMember.joined_at)
        ).all()
    )


@router.post(
    "/{team_id}/members",
    response_model=TeamMemberRead,
    status_code=status.HTTP_201_CREATED,
)
def add_member(
    team_id: uuid.UUID,
    payload: TeamMemberAdd,
    user: CurrentUser,
    db: DbSession,
    _membership: TeamMember = AdminDep,
) -> TeamMember:
    if payload.role == TeamRole.OWNER:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Owner role cannot be assigned",
        )
    member_user = db.scalar(
        select(User).where(func.lower(User.email) == payload.email.lower())
    )
    if member_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    existing = db.get(TeamMember, (team_id, member_user.id))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User is already a team member",
        )
    membership = TeamMember(
        team_id=team_id,
        user_id=member_user.id,
        role=payload.role,
    )
    db.add(membership)
    record_audit(
        db,
        team_id=team_id,
        actor_id=user.id,
        entity_type="team_member",
        entity_id=member_user.id,
        action="added",
        payload={"role": payload.role.value},
    )
    db.commit()
    db.refresh(membership)
    return membership


@router.patch("/{team_id}/members/{user_id}", response_model=TeamMemberRead)
def update_member(
    team_id: uuid.UUID,
    user_id: uuid.UUID,
    payload: TeamMemberUpdate,
    actor: CurrentUser,
    db: DbSession,
    membership: TeamMember = AdminDep,
) -> TeamMember:
    if payload.role == TeamRole.OWNER:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Owner role cannot be assigned",
        )
    team = db.get(Team, team_id)
    if team is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")
    if user_id == team.owner_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Team owner role cannot be changed",
        )
    target = db.get(TeamMember, (team_id, user_id))
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found")
    target.role = payload.role
    record_audit(
        db,
        team_id=team_id,
        actor_id=actor.id,
        entity_type="team_member",
        entity_id=user_id,
        action="role_updated",
        payload={"role": payload.role.value},
    )
    db.commit()
    db.refresh(target)
    return target


@router.delete("/{team_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(
    team_id: uuid.UUID,
    user_id: uuid.UUID,
    actor: CurrentUser,
    db: DbSession,
    _membership: TeamMember = AdminDep,
) -> None:
    team = db.get(Team, team_id)
    if team is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")
    if user_id == team.owner_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Team owner cannot be removed",
        )
    target = db.get(TeamMember, (team_id, user_id))
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found")
    db.delete(target)
    record_audit(
        db,
        team_id=team_id,
        actor_id=actor.id,
        entity_type="team_member",
        entity_id=user_id,
        action="removed",
        payload={},
    )
    db.commit()
