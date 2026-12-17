"""Team device management and IoT device protocol endpoints."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select

from app.api.deps import (
    CurrentDevice,
    CurrentUser,
    DbSession,
    require_team_member,
    team_role_dependency,
)
from app.enums import PlanStatus, TaskStatus, TeamRole
from app.models import (
    Device,
    DeviceEvent,
    DevicePairingCode,
    Task,
    Team,
    TeamMember,
    User,
)
from app.schemas import (
    DeviceEventBatchRequest,
    DeviceEventBatchResponse,
    DeviceEventRead,
    DevicePairingCodeCreate,
    DevicePairingCodeRead,
    DeviceRead,
    DeviceUpdate,
    DeviceSettings,
    HeartbeatRequest,
    HeartbeatResponse,
    IotMeResponse,
    IotPairRequest,
    IotPairResponse,
    IotTaskRead,
    IotTasksResponse,
)
from app.services.audit import record_audit
from app.services.devices import (
    create_pairing_code,
    default_device_settings,
    device_is_online,
    generate_device_token,
    process_device_events,
)
from app.services.plans import latest_approved_plan_version

router = APIRouter(tags=["devices"])

MemberDep = Depends(team_role_dependency())
AdminDep = Depends(team_role_dependency({TeamRole.OWNER, TeamRole.ADMIN}))
WriterDep = Depends(
    team_role_dependency({TeamRole.OWNER, TeamRole.ADMIN, TeamRole.MEMBER})
)


def _device_read(device: Device) -> DeviceRead:
    return DeviceRead.model_validate(device).model_copy(
        update={"online": device_is_online(device)}
    )


def _get_device(db: DbSession, device_id: uuid.UUID) -> Device:
    device = db.get(Device, device_id)
    if device is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Device not found"
        )
    return device


def _require_device_admin(
    db: DbSession, device: Device, user: User
) -> TeamMember:
    return require_team_member(
        db, device.team_id, user, {TeamRole.OWNER, TeamRole.ADMIN}
    )


# --- Team-side device management -----------------------------------------


@router.post(
    "/teams/{team_id}/devices/pairing-codes",
    response_model=DevicePairingCodeRead,
    status_code=status.HTTP_201_CREATED,
)
def create_device_pairing_code(
    team_id: uuid.UUID,
    payload: DevicePairingCodeCreate,
    user: CurrentUser,
    db: DbSession,
    _membership: TeamMember = AdminDep,
) -> DevicePairingCode:
    return create_pairing_code(
        db,
        team_id=team_id,
        created_by_id=user.id,
        ttl_minutes=payload.ttl_minutes,
    )


@router.get("/teams/{team_id}/devices", response_model=list[DeviceRead])
def list_devices(
    team_id: uuid.UUID,
    db: DbSession,
    _membership: TeamMember = MemberDep,
) -> list[DeviceRead]:
    devices = db.scalars(
        select(Device).where(Device.team_id == team_id).order_by(Device.created_at)
    ).all()
    return [_device_read(device) for device in devices]


@router.get("/devices/{device_id}", response_model=DeviceRead)
def get_device(device_id: uuid.UUID, user: CurrentUser, db: DbSession) -> DeviceRead:
    device = _get_device(db, device_id)
    require_team_member(db, device.team_id, user)
    return _device_read(device)


@router.patch("/devices/{device_id}", response_model=DeviceRead)
def update_device(
    device_id: uuid.UUID,
    payload: DeviceUpdate,
    user: CurrentUser,
    db: DbSession,
) -> DeviceRead:
    device = _get_device(db, device_id)
    _require_device_admin(db, device, user)
    data = payload.model_dump(exclude_unset=True)
    if "name" in data:
        device.name = data["name"].strip()
    if "is_active" in data:
        device.is_active = bool(data["is_active"])
    if payload.settings is not None:
        merged = {**default_device_settings(), **device.settings}
        merged.update(payload.settings.model_dump())
        device.settings = DeviceSettings.model_validate(merged).model_dump()
    record_audit(
        db,
        team_id=device.team_id,
        actor_id=user.id,
        entity_type="device",
        entity_id=device.id,
        action="updated",
        payload={"fields": sorted(data)},
    )
    db.commit()
    db.refresh(device)
    return _device_read(device)


@router.delete("/devices/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_device(device_id: uuid.UUID, user: CurrentUser, db: DbSession) -> None:
    device = _get_device(db, device_id)
    _require_device_admin(db, device, user)
    team_id = device.team_id
    record_audit(
        db,
        team_id=team_id,
        actor_id=user.id,
        entity_type="device",
        entity_id=device.id,
        action="deleted",
        payload={"name": device.name, "serial_number": device.serial_number},
    )
    db.delete(device)
    db.commit()


@router.get("/devices/{device_id}/events", response_model=list[DeviceEventRead])
def list_device_events(
    device_id: uuid.UUID,
    user: CurrentUser,
    db: DbSession,
    limit: int = Query(default=100, ge=1, le=500),
) -> list[DeviceEvent]:
    device = _get_device(db, device_id)
    require_team_member(db, device.team_id, user)
    return list(
        db.scalars(
            select(DeviceEvent)
            .where(DeviceEvent.device_id == device_id)
            .order_by(DeviceEvent.received_at.desc())
            .limit(limit)
        ).all()
    )


# --- Device-side protocol (/iot) -----------------------------------------


@router.post(
    "/iot/pair",
    response_model=IotPairResponse,
    status_code=status.HTTP_201_CREATED,
)
def pair_device(payload: IotPairRequest, db: DbSession) -> IotPairResponse:
    code_value = payload.pairing_code.strip().upper()
    pairing = db.get(DevicePairingCode, code_value)
    now = datetime.now(timezone.utc)
    if pairing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Invalid pairing code"
        )
    if pairing.used_at is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Pairing code has already been used",
        )
    if pairing.expires_at < now:
        raise HTTPException(
            status_code=status.HTTP_410_GONE, detail="Pairing code has expired"
        )
    if db.scalar(
        select(Device).where(Device.serial_number == payload.serial_number)
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Device with this serial number is already registered",
        )
    token, token_hash = generate_device_token()
    device = Device(
        team_id=pairing.team_id,
        name=payload.name.strip(),
        serial_number=payload.serial_number,
        firmware_version=payload.firmware_version,
        token_hash=token_hash,
        paired_by_id=pairing.created_by_id,
        last_seen_at=now,
        settings=default_device_settings(),
    )
    db.add(device)
    db.flush()
    pairing.used_at = now
    pairing.device_id = device.id
    record_audit(
        db,
        team_id=device.team_id,
        actor_id=pairing.created_by_id,
        entity_type="device",
        entity_id=device.id,
        action="paired",
        payload={"name": device.name, "serial_number": device.serial_number},
    )
    db.commit()
    db.refresh(device)
    return IotPairResponse(
        device_id=device.id,
        team_id=device.team_id,
        name=device.name,
        device_token=token,
        settings=device.settings,
        server_time=now,
    )


@router.get("/iot/me", response_model=IotMeResponse)
def iot_me(device: CurrentDevice, db: DbSession) -> IotMeResponse:
    team_row = db.get(Team, device.team_id)
    return IotMeResponse(
        device_id=device.id,
        team_id=device.team_id,
        team_name=team_row.name if team_row else "",
        name=device.name,
        serial_number=device.serial_number,
        firmware_version=device.firmware_version,
        is_active=device.is_active,
        settings={**default_device_settings(), **device.settings},
        server_time=datetime.now(timezone.utc),
    )


@router.post("/iot/heartbeat", response_model=HeartbeatResponse)
def iot_heartbeat(
    payload: HeartbeatRequest, device: CurrentDevice, db: DbSession
) -> HeartbeatResponse:
    now = datetime.now(timezone.utc)
    device.last_seen_at = now
    if payload.firmware_version:
        device.firmware_version = payload.firmware_version
    db.commit()
    active_version = latest_approved_plan_version(db, device.team_id)
    return HeartbeatResponse(
        server_time=now,
        settings={**default_device_settings(), **device.settings},
        active_plan_version=active_version,
        pending_events=0,
    )


@router.get("/iot/tasks", response_model=IotTasksResponse)
def iot_tasks(device: CurrentDevice, db: DbSession) -> IotTasksResponse:
    now = datetime.now(timezone.utc)
    device.last_seen_at = now
    db.commit()
    tasks = list(
        db.scalars(
            select(Task)
            .where(
                Task.team_id == device.team_id,
                Task.status != TaskStatus.CANCELLED,
            )
            .order_by(Task.due_at.nulls_last(), Task.created_at)
        ).all()
    )
    future_due = [
        task.due_at
        for task in tasks
        if task.due_at is not None
        and task.due_at >= now
        and task.status != TaskStatus.DONE
    ]
    return IotTasksResponse(
        server_time=now,
        team_id=device.team_id,
        device_id=device.id,
        settings={**default_device_settings(), **device.settings},
        tasks=[
            IotTaskRead(
                id=task.id,
                title=task.title,
                description=task.description,
                status=task.status,
                priority=task.priority,
                estimate_minutes=task.estimate_minutes,
                due_at=task.due_at,
                assignee_id=task.assignee_id,
                updated_at=task.updated_at,
            )
            for task in tasks
        ],
        nearest_deadline_at=min(future_due) if future_due else None,
    )


@router.post("/iot/events", response_model=DeviceEventBatchResponse)
def iot_events(
    payload: DeviceEventBatchRequest, device: CurrentDevice, db: DbSession
) -> DeviceEventBatchResponse:
    now = datetime.now(timezone.utc)
    results = process_device_events(db, device, payload.events, now=now)
    return DeviceEventBatchResponse(server_time=now, results=results)


@router.get("/iot/events", response_model=list[DeviceEventRead])
def iot_event_history(
    device: CurrentDevice,
    db: DbSession,
    limit: int = Query(default=100, ge=1, le=500),
) -> list[DeviceEvent]:
    return list(
        db.scalars(
            select(DeviceEvent)
            .where(DeviceEvent.device_id == device.id)
            .order_by(DeviceEvent.received_at.desc())
            .limit(limit)
        ).all()
    )
