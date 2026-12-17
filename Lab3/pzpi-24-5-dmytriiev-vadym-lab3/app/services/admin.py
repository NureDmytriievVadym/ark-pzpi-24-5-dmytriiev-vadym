"""Administration services: settings, statistics, backups and certificates."""

from __future__ import annotations

import hashlib
import json
import ssl
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from pathlib import Path

from sqlalchemy import DateTime, Numeric, func, select, text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Session

from app.core.config import settings as app_settings
from app.models import (
    AuditLog,
    BackupRecord,
    CalendarEvent,
    Device,
    DeviceEvent,
    DevicePairingCode,
    Document,
    ExtractedField,
    Plan,
    PlanComment,
    SystemSetting,
    Task,
    TaskDependency,
    Team,
    TeamMember,
    TimeSession,
    User,
)
from app.services.audit import record_audit

SYSTEM_ENTITY_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")

DEFAULT_SYSTEM_SETTINGS: dict[str, object] = {
    "app_name": "Calure",
    "default_locale": "uk",
    "default_timezone": "Europe/Kyiv",
    "daily_capacity_minutes": 240,
    "max_upload_mb": 10,
    "llm_enabled": True,
    "maintenance_mode": False,
    "retention_months": 12,
    "support_email": "support@calure.local",
}

# Parent tables precede child tables for insertion; deletion uses reverse order.
BACKUP_MODELS = [
    User,
    Team,
    TeamMember,
    SystemSetting,
    Task,
    TaskDependency,
    CalendarEvent,
    Document,
    ExtractedField,
    Plan,
    PlanComment,
    TimeSession,
    Device,
    DevicePairingCode,
    DeviceEvent,
    AuditLog,
]


def get_system_settings(db: Session) -> dict[str, object]:
    row = db.get(SystemSetting, "system")
    values = dict(DEFAULT_SYSTEM_SETTINGS)
    if row is not None and isinstance(row.value, dict):
        values.update(row.value)
    return values


def update_system_settings(
    db: Session, changes: dict[str, object], actor_id: uuid.UUID
) -> dict[str, object]:
    values = get_system_settings(db)
    diff = {
        key: value
        for key, value in changes.items()
        if key in DEFAULT_SYSTEM_SETTINGS and value is not None
    }
    values.update(diff)
    row = db.get(SystemSetting, "system")
    if row is None:
        row = SystemSetting(key="system", value=values, updated_by_id=actor_id)
        db.add(row)
    else:
        row.value = values
        row.updated_by_id = actor_id
    record_audit(
        db,
        team_id=None,
        actor_id=actor_id,
        entity_type="system_settings",
        entity_id=SYSTEM_ENTITY_ID,
        action="updated",
        payload={"keys": sorted(diff)},
    )
    db.commit()
    return values


def system_audit(
    db: Session,
    *,
    actor_id: uuid.UUID | None,
    entity_type: str,
    entity_id: uuid.UUID,
    action: str,
    payload: dict | None = None,
) -> AuditLog:
    return record_audit(
        db,
        team_id=None,
        actor_id=actor_id,
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        payload=payload,
    )


def _serialize_value(column, value):
    if value is None:
        return None
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    return value


def _deserialize_value(column, value):
    if value is None:
        return None
    column_type = column.type
    if isinstance(column_type, SAEnum):
        enum_class = column_type.enum_class
        if enum_class is not None:
            return enum_class(value)
    if isinstance(column_type, PGUUID):
        return uuid.UUID(str(value))
    if isinstance(column_type, DateTime):
        parsed = datetime.fromisoformat(str(value))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed
    if isinstance(column_type, Numeric):
        return Decimal(str(value))
    return value


def export_payload(db: Session) -> dict:
    tables: dict[str, list[dict]] = {}
    counts: dict[str, int] = {}
    for model in BACKUP_MODELS:
        table = model.__table__
        rows = []
        for row in db.execute(select(table)).mappings():
            rows.append(
                {
                    column.name: _serialize_value(column, row[column.name])
                    for column in table.columns
                }
            )
        tables[table.name] = rows
        counts[table.name] = len(rows)
    return {
        "format": "calure-backup",
        "format_version": 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "tables": tables,
        "counts": counts,
    }


def ensure_backup_dir() -> Path:
    path = Path(app_settings.backup_dir)
    if not path.is_absolute():
        path = Path.cwd() / path
    path.mkdir(parents=True, exist_ok=True)
    return path


def create_backup(
    db: Session, actor_id: uuid.UUID | None, note: str | None = None
) -> BackupRecord:
    payload = export_payload(db)
    directory = ensure_backup_dir()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    filename = f"calure-backup-{stamp}-{uuid.uuid4().hex[:8]}.json"
    raw = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
    target = directory / filename
    target.write_bytes(raw)
    record = BackupRecord(
        filename=filename,
        kind="full",
        size_bytes=len(raw),
        sha256=hashlib.sha256(raw).hexdigest(),
        note=note,
        created_by_id=actor_id,
    )
    db.add(record)
    db.flush()
    system_audit(
        db,
        actor_id=actor_id,
        entity_type="backup",
        entity_id=record.id,
        action="created",
        payload={"filename": filename, "size_bytes": len(raw)},
    )
    db.commit()
    db.refresh(record)
    return record


def backup_path(record: BackupRecord) -> Path:
    return ensure_backup_dir() / record.filename


def restore_payload(db: Session, payload: dict) -> dict[str, int]:
    if payload.get("format") != "calure-backup":
        raise ValueError("Unsupported backup format")
    if int(payload.get("format_version", 0)) != 1:
        raise ValueError("Unsupported backup format version")
    tables = payload.get("tables")
    if not isinstance(tables, dict):
        raise ValueError("Backup does not contain tables")
    known = {model.__table__.name: model.__table__ for model in BACKUP_MODELS}
    for name in tables:
        if name not in known:
            raise ValueError(f"Unknown table in backup: {name}")
    for model in reversed(BACKUP_MODELS):
        db.execute(model.__table__.delete())
    restored: dict[str, int] = {}
    for model in BACKUP_MODELS:
        table = model.__table__
        rows = tables.get(table.name, [])
        if not isinstance(rows, list):
            raise ValueError(f"Invalid rows for table {table.name}")
        converted = []
        for row in rows:
            converted.append(
                {
                    column.name: _deserialize_value(column, row.get(column.name))
                    for column in table.columns
                }
            )
        if converted:
            db.execute(table.insert(), converted)
        restored[table.name] = len(converted)
    db.flush()
    return restored


def restore_backup(
    db: Session, record: BackupRecord, actor_id: uuid.UUID
) -> dict[str, int]:
    path = backup_path(record)
    if not path.exists():
        raise FileNotFoundError("Backup file not found")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != record.sha256:
        raise ValueError("Backup checksum mismatch")
    payload = json.loads(raw.decode("utf-8"))
    restored = restore_payload(db, payload)
    system_audit(
        db,
        actor_id=actor_id,
        entity_type="backup",
        entity_id=record.id,
        action="restored",
        payload={"counts": restored},
    )
    db.commit()
    return restored


def delete_backup(db: Session, record: BackupRecord, actor_id: uuid.UUID) -> None:
    path = backup_path(record)
    if path.exists():
        path.unlink()
    filename = record.filename
    record_id = record.id
    db.delete(record)
    system_audit(
        db,
        actor_id=actor_id,
        entity_type="backup",
        entity_id=record_id,
        action="deleted",
        payload={"filename": filename},
    )
    db.commit()


def admin_stats(db: Session, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    online_since = now.timestamp() - 120
    try:
        database_size = db.execute(
            text("SELECT pg_database_size(current_database())")
        ).scalar()
    except Exception:  # pragma: no cover - depends on database dialect
        database_size = None
    last_backup = db.scalar(select(func.max(BackupRecord.created_at)))
    devices = list(db.scalars(select(Device)).all())
    devices_online = sum(
        1
        for device in devices
        if device.is_active
        and device.last_seen_at is not None
        and device.last_seen_at.timestamp() >= online_since
    )
    return {
        "users_total": db.scalar(select(func.count(User.id))) or 0,
        "users_active": db.scalar(
            select(func.count(User.id)).where(User.is_active.is_(True))
        )
        or 0,
        "teams_total": db.scalar(select(func.count(Team.id))) or 0,
        "tasks_total": db.scalar(select(func.count(Task.id))) or 0,
        "devices_total": len(devices),
        "devices_online": devices_online,
        "documents_total": db.scalar(select(func.count(Document.id))) or 0,
        "time_sessions_total": db.scalar(select(func.count(TimeSession.id))) or 0,
        "database_size_bytes": int(database_size) if database_size else None,
        "last_backup_at": last_backup,
        "server_time": now,
    }


def certificate_info() -> dict:
    """Return metadata of the configured TLS certificate, if available."""
    path_value = app_settings.tls_cert_path
    if not path_value:
        return {"configured": False, "path": None, "items": []}
    path = Path(path_value)
    if not path.exists():
        return {
            "configured": True,
            "path": str(path),
            "exists": False,
            "items": [],
        }
    try:
        decoded = ssl._ssl._test_decode_cert(str(path))  # type: ignore[attr-defined]
        not_after = decoded.get("notAfter")
        expires_at = None
        days_left = None
        if not_after:
            timestamp = ssl.cert_time_to_seconds(not_after)
            expiry = datetime.fromtimestamp(timestamp, tz=timezone.utc)
            expires_at = expiry.isoformat()
            days_left = int((expiry - datetime.now(timezone.utc)).total_seconds() // 86400)
        subject = ", ".join(
            f"{key}={value}"
            for rdn in decoded.get("subject", ())
            for key, value in rdn
        )
        issuer = ", ".join(
            f"{key}={value}"
            for rdn in decoded.get("issuer", ())
            for key, value in rdn
        )
        return {
            "configured": True,
            "path": str(path),
            "exists": True,
            "items": [
                {
                    "subject": subject,
                    "issuer": issuer,
                    "not_after": expires_at,
                    "days_left": days_left,
                    "status": "expiring"
                    if days_left is not None and days_left < 30
                    else "ok",
                }
            ],
        }
    except Exception as exc:  # pragma: no cover - depends on certificate file
        return {
            "configured": True,
            "path": str(path),
            "exists": True,
            "items": [],
            "error": str(exc),
        }


def anonymize_user(
    db: Session, user: User, actor_id: uuid.UUID, *, self_delete: bool = False
) -> None:
    from sqlalchemy import delete

    owned_teams = db.scalar(
        select(func.count(Team.id)).where(Team.owner_id == user.id)
    )
    if owned_teams:
        raise ValueError("User owns teams; transfer ownership before anonymization")
    db.execute(delete(TeamMember).where(TeamMember.user_id == user.id))
    user.email = f"deleted-{user.id}@invalid.local"
    user.display_name = "Видалений користувач"
    user.password_hash = "deleted$" + uuid.uuid4().hex
    user.is_active = False
    user.is_superuser = False
    user.locale = "uk"
    user.timezone = "Europe/Kyiv"
    record_audit(
        db,
        team_id=None,
        actor_id=actor_id,
        entity_type="user",
        entity_id=user.id,
        action="self_anonymized" if self_delete else "anonymized",
        payload={},
    )
