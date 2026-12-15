"""Task and dependency endpoints."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import (
    CurrentUser,
    DbSession,
    require_team_member,
    team_role_dependency,
)
from app.enums import TaskStatus, TeamRole
from app.models import Task, TaskDependency, TeamMember
from app.schemas import (
    DependencyCreate,
    TaskCreate,
    TaskDependencyRead,
    TaskRead,
    TaskUpdate,
)
from app.services.audit import record_audit
from app.services.dependencies import dependency_would_cycle

router = APIRouter(tags=["tasks"])

WriterDep = Depends(team_role_dependency({TeamRole.OWNER, TeamRole.ADMIN, TeamRole.MEMBER}))
ReaderDep = Depends(team_role_dependency())


def _get_task(db: Session, task_id: uuid.UUID) -> Task:
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


def _require_task_access(
    db: DbSession,
    task: Task,
    user: CurrentUser,
    roles: set[TeamRole] | None = None,
) -> TeamMember:
    return require_team_member(db, task.team_id, user, roles)


@router.post(
    "/teams/{team_id}/tasks",
    response_model=TaskRead,
    status_code=status.HTTP_201_CREATED,
)
def create_task(
    team_id: uuid.UUID,
    payload: TaskCreate,
    user: CurrentUser,
    db: DbSession,
    _membership: TeamMember = WriterDep,
) -> Task:
    if payload.assignee_id is not None:
        if db.get(TeamMember, (team_id, payload.assignee_id)) is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Assignee is not a team member",
            )
    task = Task(
        team_id=team_id,
        title=payload.title.strip(),
        description=payload.description,
        status=payload.status,
        priority=payload.priority,
        assignee_id=payload.assignee_id,
        created_by_id=user.id,
        estimate_minutes=payload.estimate_minutes,
        due_at=payload.due_at,
    )
    if task.status == TaskStatus.DONE:
        task.completed_at = datetime.now(timezone.utc)
    db.add(task)
    db.flush()
    record_audit(
        db,
        team_id=team_id,
        actor_id=user.id,
        entity_type="task",
        entity_id=task.id,
        action="created",
        payload={"title": task.title},
    )
    db.commit()
    db.refresh(task)
    return task


@router.get("/teams/{team_id}/tasks", response_model=list[TaskRead])
def list_tasks(
    team_id: uuid.UUID,
    db: DbSession,
    _membership: TeamMember = ReaderDep,
    status_filter: TaskStatus | None = Query(default=None, alias="status"),
    assignee_id: uuid.UUID | None = None,
    due_before: datetime | None = None,
) -> list[Task]:
    query = select(Task).where(Task.team_id == team_id)
    if status_filter is not None:
        query = query.where(Task.status == status_filter)
    if assignee_id is not None:
        query = query.where(Task.assignee_id == assignee_id)
    if due_before is not None:
        query = query.where(Task.due_at <= due_before)
    return list(db.scalars(query.order_by(Task.due_at.nulls_last(), Task.created_at)).all())


@router.get("/tasks/{task_id}", response_model=TaskRead)
def get_task(task_id: uuid.UUID, user: CurrentUser, db: DbSession) -> Task:
    task = _get_task(db, task_id)
    _require_task_access(db, task, user)
    return task


@router.patch("/tasks/{task_id}", response_model=TaskRead)
def update_task(
    task_id: uuid.UUID,
    payload: TaskUpdate,
    user: CurrentUser,
    db: DbSession,
) -> Task:
    task = _get_task(db, task_id)
    _require_task_access(
        db, task, user, {TeamRole.OWNER, TeamRole.ADMIN, TeamRole.MEMBER}
    )
    data = payload.model_dump(exclude_unset=True)
    if "assignee_id" in data and data["assignee_id"] is not None:
        if db.get(TeamMember, (task.team_id, data["assignee_id"])) is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Assignee is not a team member",
            )
    for field, value in data.items():
        setattr(task, field, value)
    if task.status == TaskStatus.DONE and task.completed_at is None:
        task.completed_at = datetime.now(timezone.utc)
    elif task.status != TaskStatus.DONE:
        task.completed_at = None
    task.version += 1
    record_audit(
        db,
        team_id=task.team_id,
        actor_id=user.id,
        entity_type="task",
        entity_id=task.id,
        action="updated",
        payload={"fields": sorted(data), "version": task.version},
    )
    db.commit()
    db.refresh(task)
    return task


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: uuid.UUID, user: CurrentUser, db: DbSession) -> None:
    task = _get_task(db, task_id)
    _require_task_access(db, task, user, {TeamRole.OWNER, TeamRole.ADMIN})
    team_id = task.team_id
    record_audit(
        db,
        team_id=team_id,
        actor_id=user.id,
        entity_type="task",
        entity_id=task.id,
        action="deleted",
        payload={"title": task.title},
    )
    db.delete(task)
    db.commit()


@router.post(
    "/tasks/{task_id}/dependencies",
    response_model=TaskDependencyRead,
    status_code=status.HTTP_201_CREATED,
)
def add_dependency(
    task_id: uuid.UUID,
    payload: DependencyCreate,
    user: CurrentUser,
    db: DbSession,
) -> TaskDependency:
    task = _get_task(db, task_id)
    _require_task_access(
        db, task, user, {TeamRole.OWNER, TeamRole.ADMIN, TeamRole.MEMBER}
    )
    if payload.depends_on_task_id == task.id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Task cannot depend on itself",
        )
    dependency = db.get(TaskDependency, (task.id, payload.depends_on_task_id))
    if dependency is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Dependency already exists",
        )
    predecessor = db.get(Task, payload.depends_on_task_id)
    if predecessor is None or predecessor.team_id != task.team_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Predecessor must belong to the same team",
        )
    if dependency_would_cycle(
        db,
        team_id=task.team_id,
        task_id=task.id,
        depends_on_task_id=payload.depends_on_task_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Dependency would create a cycle",
        )
    dependency = TaskDependency(
        task_id=task.id, depends_on_task_id=payload.depends_on_task_id
    )
    db.add(dependency)
    record_audit(
        db,
        team_id=task.team_id,
        actor_id=user.id,
        entity_type="task_dependency",
        entity_id=task.id,
        action="created",
        payload={"depends_on_task_id": str(payload.depends_on_task_id)},
    )
    db.commit()
    db.refresh(dependency)
    return dependency


@router.get("/tasks/{task_id}/dependencies", response_model=list[TaskDependencyRead])
def list_dependencies(
    task_id: uuid.UUID, user: CurrentUser, db: DbSession
) -> list[TaskDependency]:
    task = _get_task(db, task_id)
    _require_task_access(db, task, user)
    return list(
        db.scalars(
            select(TaskDependency)
            .where(TaskDependency.task_id == task_id)
            .order_by(TaskDependency.created_at)
        ).all()
    )


@router.delete(
    "/tasks/{task_id}/dependencies/{depends_on_task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_dependency(
    task_id: uuid.UUID,
    depends_on_task_id: uuid.UUID,
    user: CurrentUser,
    db: DbSession,
) -> None:
    task = _get_task(db, task_id)
    _require_task_access(
        db, task, user, {TeamRole.OWNER, TeamRole.ADMIN, TeamRole.MEMBER}
    )
    dependency = db.get(TaskDependency, (task_id, depends_on_task_id))
    if dependency is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Dependency not found"
        )
    db.delete(dependency)
    record_audit(
        db,
        team_id=task.team_id,
        actor_id=user.id,
        entity_type="task_dependency",
        entity_id=task.id,
        action="deleted",
        payload={"depends_on_task_id": str(depends_on_task_id)},
    )
    db.commit()
