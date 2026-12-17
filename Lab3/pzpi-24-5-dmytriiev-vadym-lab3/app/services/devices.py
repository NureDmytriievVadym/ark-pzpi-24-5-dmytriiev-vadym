"""IoT device helpers: tokens, settings validation and offline event sync."""

from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.enums import TimeSessionSource
from app.models import (
    Device,
    DeviceEvent,
    DevicePairingCode,
    Task,
    Team,
    TimeSession,
)
from app.schemas import DeviceSettings, DeviceEventIn
from app.services.audit import record_audit

PAIRING_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
ONLINE_WINDOW_SECONDS = 120


def default_device_settings() -> dict:
    return DeviceSettings().model_dump()


def hash_device_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def generate_device_token() -> tuple[str, str]:
    token = "calure_dev_" + secrets.token_urlsafe(32)
    return token, hash_device_token(token)


def generate_pairing_code(db: Session) -> str:
    for _ in range(20):
        code = "".join(secrets.choice(PAIRING_ALPHABET) for _ in range(8))
        if db.get(DevicePairingCode, code) is None:
            return code
    raise RuntimeError("Could not generate a unique pairing code")


def create_pairing_code(
    db: Session,
    *,
    team_id: uuid.UUID,
    created_by_id: uuid.UUID,
    ttl_minutes: int = 10,
) -> DevicePairingCode:
    code = generate_pairing_code(db)
    item = DevicePairingCode(
        code=code,
        team_id=team_id,
        created_by_id=created_by_id,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=ttl_minutes),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def device_is_online(device: Device, now: datetime | None = None) -> bool:
    now = now or datetime.now(timezone.utc)
    if not device.is_active or device.last_seen_at is None:
        return False
    return (now - device.last_seen_at).total_seconds() <= ONLINE_WINDOW_SECONDS


def process_device_events(
    db: Session,
    device: Device,
    events: list[DeviceEventIn],
    *,
    now: datetime | None = None,
) -> list[dict]:
    """Apply a batch of offline device events idempotently."""
    now = now or datetime.now(timezone.utc)
    team = db.get(Team, device.team_id)
    results: list[dict] = []
    for event in events:
        existing = db.scalar(
            select(DeviceEvent).where(
                DeviceEvent.device_id == device.id,
                DeviceEvent.client_event_id == event.client_event_id,
            )
        )
        if existing is not None:
            results.append(
                {
                    "client_event_id": event.client_event_id,
                    "status": "duplicate",
                    "server_event_id": existing.id,
                    "session_id": existing.result.get("session_id"),
                    "detail": "Event was already processed",
                }
            )
            continue
        task = None
        if event.task_id is not None:
            task = db.get(Task, event.task_id)
            if task is None or task.team_id != device.team_id:
                results.append(
                    {
                        "client_event_id": event.client_event_id,
                        "status": "rejected",
                        "detail": "Task does not belong to the device team",
                    }
                )
                continue
        occurred_at = event.occurred_at
        if occurred_at.tzinfo is None:
            occurred_at = occurred_at.replace(tzinfo=timezone.utc)
        result_payload: dict = {}
        session = None
        if event.event_type == "timer_stopped":
            session, error = _build_time_session(
                db, device, team, task, event, occurred_at
            )
            if error is not None:
                results.append(
                    {
                        "client_event_id": event.client_event_id,
                        "status": "rejected",
                        "detail": error,
                    }
                )
                continue
            db.add(session)
            db.flush()
            result_payload["session_id"] = str(session.id)
            result_payload["duration_seconds"] = session.duration_seconds
        stored = DeviceEvent(
            device_id=device.id,
            team_id=device.team_id,
            client_event_id=event.client_event_id,
            event_type=event.event_type,
            task_id=task.id if task else None,
            occurred_at=occurred_at,
            payload=event.payload,
            result=result_payload,
        )
        db.add(stored)
        db.flush()
        result_payload["server_event_id"] = str(stored.id)
        if session is not None:
            record_audit(
                db,
                team_id=device.team_id,
                actor_id=device.paired_by_id,
                entity_type="device_event",
                entity_id=stored.id,
                action="timer_stopped",
                payload={
                    "device_id": str(device.id),
                    "task_id": str(task.id) if task else None,
                    "duration_seconds": session.duration_seconds,
                    "client_event_id": event.client_event_id,
                },
            )
        results.append(
            {
                "client_event_id": event.client_event_id,
                "status": "accepted",
                "server_event_id": stored.id,
                "session_id": session.id if session is not None else None,
                "detail": None,
            }
        )
    device.last_seen_at = now
    db.commit()
    return results


def _parse_payload_datetime(value, fallback: datetime) -> datetime:
    if not value:
        return fallback
    if isinstance(value, datetime):
        parsed = value
    else:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _build_time_session(
    db: Session,
    device: Device,
    team: Team,
    task: Task | None,
    event: DeviceEventIn,
    occurred_at: datetime,
) -> tuple[TimeSession | None, str | None]:
    try:
        started_at = _parse_payload_datetime(
            event.payload.get("started_at"), occurred_at
        )
        ended_at = _parse_payload_datetime(
            event.payload.get("ended_at"), occurred_at
        )
    except ValueError:
        return None, "Invalid started_at or ended_at timestamp"
    if ended_at <= started_at:
        return None, "ended_at must be later than started_at"
    computed = int((ended_at - started_at).total_seconds())
    if computed <= 0 or computed > 86400:
        return None, "Duration must be between 1 second and 24 hours"
    declared = event.payload.get("duration_seconds")
    if declared is not None:
        try:
            if abs(int(declared) - computed) > 2:
                return None, "duration_seconds does not match time range"
        except (TypeError, ValueError):
            return None, "duration_seconds must be an integer"
    user_id = device.paired_by_id or team.owner_id
    session = TimeSession(
        team_id=device.team_id,
        task_id=task.id if task else None,
        user_id=user_id,
        source=TimeSessionSource.ESP32,
        started_at=started_at,
        ended_at=ended_at,
        duration_seconds=computed,
        note=event.payload.get("note") or f"Сесія з пристрою {device.name}",
    )
    return session, None
