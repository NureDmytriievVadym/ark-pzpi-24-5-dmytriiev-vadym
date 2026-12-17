"""System-administration endpoints (superuser only)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import func, select

from app.api.deps import DbSession, Superuser
from app.models import AuditLog, BackupRecord, User
from app.schemas import (
    AdminStats,
    AdminUserUpdate,
    AuditLogRead,
    BackupCreate,
    BackupImportRequest,
    BackupRead,
    BackupRestoreRequest,
    SystemSettingsUpdate,
    UserRead,
)
from app.services.admin import (
    admin_stats,
    anonymize_user,
    backup_path,
    certificate_info,
    create_backup,
    delete_backup,
    export_payload,
    get_system_settings,
    restore_backup,
    restore_payload,
    system_audit,
    update_system_settings,
)

router = APIRouter(prefix="/admin", tags=["administration"])


def _get_user(db: DbSession, user_id: uuid.UUID) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


@router.get("/stats", response_model=AdminStats)
def get_stats(db: DbSession, _admin: Superuser) -> dict:
    return admin_stats(db)


@router.get("/users", response_model=list[UserRead])
def list_users(
    db: DbSession,
    _admin: Superuser,
    query: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[User]:
    statement = select(User).order_by(User.created_at)
    if query:
        pattern = f"%{query.strip().lower()}%"
        statement = statement.where(
            func.lower(User.email).like(pattern)
            | func.lower(User.display_name).like(pattern)
        )
    return list(db.scalars(statement.limit(limit).offset(offset)).all())


@router.patch("/users/{user_id}", response_model=UserRead)
def update_user(
    user_id: uuid.UUID,
    payload: AdminUserUpdate,
    db: DbSession,
    admin: Superuser,
) -> User:
    target = _get_user(db, user_id)
    data = payload.model_dump(exclude_unset=True)
    if target.id == admin.id and data.get("is_active") is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrator cannot deactivate own account",
        )
    if target.is_superuser and data.get("is_superuser") is False:
        other_superusers = db.scalar(
            select(func.count(User.id)).where(
                User.is_superuser.is_(True),
                User.is_active.is_(True),
                User.id != target.id,
            )
        )
        if not other_superusers:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="At least one active superuser must remain",
            )
    for field, value in data.items():
        setattr(target, field, value)
    system_audit(
        db,
        actor_id=admin.id,
        entity_type="user",
        entity_id=target.id,
        action="updated",
        payload={"fields": sorted(data)},
    )
    db.commit()
    db.refresh(target)
    return target


@router.post("/users/{user_id}/anonymize", status_code=status.HTTP_204_NO_CONTENT)
def anonymize_user_admin(
    user_id: uuid.UUID, db: DbSession, admin: Superuser
) -> None:
    target = _get_user(db, user_id)
    if target.id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrator cannot anonymize own account here",
        )
    if target.is_superuser:
        other_superusers = db.scalar(
            select(func.count(User.id)).where(
                User.is_superuser.is_(True),
                User.is_active.is_(True),
                User.id != target.id,
            )
        )
        if not other_superusers:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="At least one active superuser must remain",
            )
    try:
        anonymize_user(db, target, admin.id)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc
    db.commit()


@router.get("/settings")
def read_settings(db: DbSession, _admin: Superuser) -> dict:
    return get_system_settings(db)


@router.put("/settings")
def write_settings(
    payload: SystemSettingsUpdate, db: DbSession, admin: Superuser
) -> dict:
    changes = payload.model_dump(exclude_unset=True)
    return update_system_settings(db, changes, admin.id)


@router.get("/backups", response_model=list[BackupRead])
def list_backups(db: DbSession, _admin: Superuser) -> list[BackupRecord]:
    return list(
        db.scalars(select(BackupRecord).order_by(BackupRecord.created_at.desc())).all()
    )


@router.post("/backups", response_model=BackupRead, status_code=status.HTTP_201_CREATED)
def create_backup_endpoint(
    payload: BackupCreate, db: DbSession, admin: Superuser
) -> BackupRecord:
    return create_backup(db, admin.id, payload.note)


def _get_backup(db: DbSession, backup_id: uuid.UUID) -> BackupRecord:
    record = db.get(BackupRecord, backup_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Backup not found"
        )
    return record


@router.get("/backups/{backup_id}/download")
def download_backup(
    backup_id: uuid.UUID, db: DbSession, _admin: Superuser
) -> FileResponse:
    record = _get_backup(db, backup_id)
    path = backup_path(record)
    if not path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Backup file not found"
        )
    return FileResponse(path, media_type="application/json", filename=record.filename)


@router.post("/backups/{backup_id}/restore")
def restore_backup_endpoint(
    backup_id: uuid.UUID,
    payload: BackupRestoreRequest,
    db: DbSession,
    admin: Superuser,
) -> dict:
    if payload.confirmation != "RESTORE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Type RESTORE to confirm the operation",
        )
    record = _get_backup(db, backup_id)
    try:
        restored = restore_backup(db, record, admin.id)
    except (ValueError, FileNotFoundError) as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
    return {"restored": restored}


@router.delete("/backups/{backup_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_backup_endpoint(
    backup_id: uuid.UUID, db: DbSession, admin: Superuser
) -> None:
    record = _get_backup(db, backup_id)
    delete_backup(db, record, admin.id)


@router.get("/export")
def export_data(db: DbSession, _admin: Superuser) -> JSONResponse:
    return JSONResponse(export_payload(db))


@router.post("/import")
def import_data(
    payload: BackupImportRequest, db: DbSession, admin: Superuser
) -> dict:
    if payload.confirmation != "IMPORT":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Type IMPORT to confirm the operation",
        )
    try:
        restored = restore_payload(db, payload.payload)
    except (ValueError, KeyError, TypeError) as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
    system_audit(
        db,
        actor_id=admin.id,
        entity_type="backup",
        entity_id=uuid.UUID("00000000-0000-0000-0000-000000000002"),
        action="imported",
        payload={"counts": restored},
    )
    db.commit()
    return {"restored": restored}


@router.get("/audit", response_model=list[AuditLogRead])
def admin_audit(
    db: DbSession,
    _admin: Superuser,
    team_id: uuid.UUID | None = None,
    entity_type: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[AuditLog]:
    query = select(AuditLog)
    if team_id is not None:
        query = query.where(AuditLog.team_id == team_id)
    if entity_type:
        query = query.where(AuditLog.entity_type == entity_type)
    return list(
        db.scalars(
            query.order_by(AuditLog.created_at.desc()).limit(limit).offset(offset)
        ).all()
    )


@router.get("/certificates")
def certificates(_admin: Superuser) -> dict:
    return certificate_info()
