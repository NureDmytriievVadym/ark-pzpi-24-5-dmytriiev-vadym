"""Pydantic request and response schemas for the Calure API."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.enums import (
    CalendarEventSource,
    DocumentStatus,
    ExtractedFieldType,
    ExtractionStatus,
    PlanStatus,
    TaskPriority,
    TaskStatus,
    TeamRole,
    TimeSessionSource,
)


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Auth and users -------------------------------------------------------


class UserCreate(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    display_name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=8, max_length=128)
    locale: str = Field(default="uk", max_length=10)
    timezone: str = Field(default="Europe/Kyiv", max_length=64)


class UserRead(ORMModel):
    id: uuid.UUID
    email: str
    display_name: str
    locale: str
    timezone: str
    is_active: bool
    is_superuser: bool
    last_login_at: datetime | None
    created_at: datetime


class UserUpdate(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    locale: str | None = Field(default=None, max_length=10)
    timezone: str | None = Field(default=None, max_length=64)


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# --- Teams ----------------------------------------------------------------


class TeamCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: str | None = None


class TeamUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = None


class TeamRead(ORMModel):
    id: uuid.UUID
    name: str
    description: str | None
    owner_id: uuid.UUID
    created_at: datetime


class TeamMemberAdd(BaseModel):
    email: str
    role: TeamRole = TeamRole.MEMBER


class TeamMemberUpdate(BaseModel):
    role: TeamRole


class TeamMemberRead(ORMModel):
    team_id: uuid.UUID
    user_id: uuid.UUID
    role: TeamRole
    joined_at: datetime


# --- Tasks ----------------------------------------------------------------


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    status: TaskStatus = TaskStatus.TODO
    priority: TaskPriority = TaskPriority.MEDIUM
    assignee_id: uuid.UUID | None = None
    estimate_minutes: int | None = Field(default=None, ge=0)
    due_at: datetime | None = None


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    assignee_id: uuid.UUID | None = None
    estimate_minutes: int | None = Field(default=None, ge=0)
    due_at: datetime | None = None


class TaskRead(ORMModel):
    id: uuid.UUID
    team_id: uuid.UUID
    title: str
    description: str | None
    status: TaskStatus
    priority: TaskPriority
    assignee_id: uuid.UUID | None
    created_by_id: uuid.UUID
    estimate_minutes: int | None
    due_at: datetime | None
    completed_at: datetime | None
    version: int
    created_at: datetime
    updated_at: datetime


class DependencyCreate(BaseModel):
    depends_on_task_id: uuid.UUID


class TaskDependencyRead(ORMModel):
    task_id: uuid.UUID
    depends_on_task_id: uuid.UUID
    created_at: datetime


# --- Calendar -------------------------------------------------------------


class CalendarEventCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    starts_at: datetime
    ends_at: datetime
    all_day: bool = False
    source: CalendarEventSource = CalendarEventSource.MANUAL
    external_uid: str | None = Field(default=None, max_length=255)

    @model_validator(mode="after")
    def validate_range(self) -> "CalendarEventCreate":
        if self.ends_at <= self.starts_at:
            raise ValueError("ends_at must be later than starts_at")
        return self


class CalendarEventUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    all_day: bool | None = None


class CalendarEventRead(ORMModel):
    id: uuid.UUID
    team_id: uuid.UUID
    title: str
    description: str | None
    starts_at: datetime
    ends_at: datetime
    all_day: bool
    source: CalendarEventSource
    external_uid: str | None
    created_by_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class IcalImportRequest(BaseModel):
    ical_text: str = Field(min_length=1)


class IcalImportResponse(BaseModel):
    imported: int
    skipped: int


# --- Documents and LLM extraction ----------------------------------------


class DocumentCreate(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    content_type: str = Field(min_length=1, max_length=100)
    size_bytes: int = Field(ge=0)
    sha256: str = Field(min_length=64, max_length=64)
    storage_key: str = Field(min_length=1, max_length=255)


class DocumentRead(ORMModel):
    id: uuid.UUID
    team_id: uuid.UUID
    uploaded_by_id: uuid.UUID
    filename: str
    content_type: str
    size_bytes: int
    sha256: str
    storage_key: str
    status: DocumentStatus
    created_at: datetime
    updated_at: datetime


class ExtractedFieldCreate(BaseModel):
    field_type: ExtractedFieldType
    raw_value: str = Field(min_length=1)
    normalized_value: dict | None = None
    source_quote: str = Field(min_length=1)
    source_page: int | None = Field(default=None, ge=1)
    confidence: Decimal | None = Field(default=None, ge=0, le=1)


class ExtractedFieldRead(ORMModel):
    id: uuid.UUID
    document_id: uuid.UUID
    team_id: uuid.UUID
    field_type: ExtractedFieldType
    raw_value: str
    normalized_value: dict | None
    source_quote: str
    source_page: int | None
    confidence: Decimal | None
    status: ExtractionStatus
    task_id: uuid.UUID | None
    reviewed_by_id: uuid.UUID | None
    reviewed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class ExtractionDecision(BaseModel):
    status: Literal["confirmed", "rejected"]
    task_id: uuid.UUID | None = None


# --- Plans ----------------------------------------------------------------


class PlanCreate(BaseModel):
    snapshot: dict
    notes: str | None = None


class PlanRead(ORMModel):
    id: uuid.UUID
    team_id: uuid.UUID
    version: int
    status: PlanStatus
    snapshot: dict
    notes: str | None
    created_by_id: uuid.UUID
    approved_by_id: uuid.UUID | None
    approved_at: datetime | None
    created_at: datetime
    updated_at: datetime


class PlanRejectRequest(BaseModel):
    notes: str | None = None


# --- Time sessions --------------------------------------------------------


class TimeSessionCreate(BaseModel):
    task_id: uuid.UUID | None = None
    started_at: datetime
    ended_at: datetime
    source: TimeSessionSource = TimeSessionSource.MANUAL
    note: str | None = None

    @model_validator(mode="after")
    def validate_range(self) -> "TimeSessionCreate":
        if self.ended_at <= self.started_at:
            raise ValueError("ended_at must be later than started_at")
        return self


class TimeSessionRead(ORMModel):
    id: uuid.UUID
    team_id: uuid.UUID
    task_id: uuid.UUID | None
    user_id: uuid.UUID
    source: TimeSessionSource
    started_at: datetime
    ended_at: datetime
    duration_seconds: int
    note: str | None
    created_at: datetime


class TimeSessionSummary(BaseModel):
    task_id: uuid.UUID | None
    task_title: str | None
    planned_minutes: int
    actual_minutes: int
    sessions_count: int


# --- Audit ----------------------------------------------------------------


class AuditLogRead(ORMModel):
    id: uuid.UUID
    team_id: uuid.UUID | None
    actor_id: uuid.UUID | None
    entity_type: str
    entity_id: uuid.UUID
    action: str
    payload: dict
    created_at: datetime


# --- Business logic: conflicts, priority and planning --------------------


class ConflictRead(BaseModel):
    id: str
    type: str
    severity: Literal["low", "medium", "high", "critical"]
    message: str
    task_ids: list[uuid.UUID]
    user_id: uuid.UUID | None = None
    details: dict = Field(default_factory=dict)
    suggestions: list[str] = Field(default_factory=list)
    auto_applied: bool = False


class ConflictReport(BaseModel):
    team_id: uuid.UUID
    generated_at: datetime
    conflicts: list[ConflictRead]
    summary: dict[str, int]


class PriorityItem(BaseModel):
    task_id: uuid.UUID
    title: str
    priority_score: float
    urgency_score: float
    priority_weight: int
    dependency_depth: int
    hours_until_due: float | None
    risk_level: Literal["low", "medium", "high", "critical"]


class PriorityReport(BaseModel):
    team_id: uuid.UUID
    generated_at: datetime
    items: list[PriorityItem]


class PlanGenerateRequest(BaseModel):
    start_date: date
    daily_capacity_minutes: int = Field(default=240, ge=30, le=1440)
    workday_start_hour: int = Field(default=9, ge=0, le=23)
    notes: str | None = None


class PlanCommentCreate(BaseModel):
    body: str = Field(min_length=1, max_length=2000)


class PlanCommentRead(ORMModel):
    id: uuid.UUID
    plan_id: uuid.UUID
    team_id: uuid.UUID
    author_id: uuid.UUID
    body: str
    created_at: datetime


class PlanFactTask(BaseModel):
    task_id: uuid.UUID
    title: str
    status: TaskStatus
    assignee_id: uuid.UUID | None
    planned_minutes: int
    actual_minutes: int
    deviation_percent: float
    sessions_count: int
    completed: bool


class PlanFactBreakdown(BaseModel):
    key: str
    label: str
    planned_minutes: int
    actual_minutes: int
    tasks_count: int
    sessions_count: int


class PlanFactReport(BaseModel):
    team_id: uuid.UUID
    generated_at: datetime
    totals: dict
    tasks: list[PlanFactTask]
    by_assignee: list[PlanFactBreakdown]
    by_week: list[PlanFactBreakdown]


# --- Devices and IoT protocol --------------------------------------------


class DeviceSettings(BaseModel):
    brightness: int = Field(default=60, ge=1, le=100)
    work_minutes: int = Field(default=25, ge=5, le=120)
    break_minutes: int = Field(default=5, ge=1, le=60)
    locale: Literal["uk", "en"] = "uk"
    timezone: str = Field(default="Europe/Kyiv", min_length=1, max_length=64)
    utc_offset_minutes: int = Field(default=120, ge=-720, le=840)
    sync_interval_seconds: int = Field(default=30, ge=10, le=3600)
    buzzer: bool = True
    display_timeout_seconds: int = Field(default=60, ge=10, le=600)


class DevicePairingCodeCreate(BaseModel):
    ttl_minutes: int = Field(default=10, ge=1, le=60)


class DevicePairingCodeRead(ORMModel):
    code: str
    team_id: uuid.UUID
    expires_at: datetime
    created_at: datetime


class DeviceRead(ORMModel):
    id: uuid.UUID
    team_id: uuid.UUID
    name: str
    serial_number: str
    firmware_version: str | None
    paired_by_id: uuid.UUID | None
    is_active: bool
    last_seen_at: datetime | None
    settings: dict
    created_at: datetime
    updated_at: datetime
    online: bool = False


class DeviceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    settings: DeviceSettings | None = None
    is_active: bool | None = None


class IotPairRequest(BaseModel):
    pairing_code: str = Field(min_length=4, max_length=12)
    name: str = Field(min_length=1, max_length=120)
    serial_number: str = Field(min_length=1, max_length=64)
    firmware_version: str | None = Field(default=None, max_length=32)


class IotPairResponse(BaseModel):
    device_id: uuid.UUID
    team_id: uuid.UUID
    name: str
    device_token: str
    settings: dict
    server_time: datetime


class IotMeResponse(BaseModel):
    device_id: uuid.UUID
    team_id: uuid.UUID
    team_name: str
    name: str
    serial_number: str
    firmware_version: str | None
    is_active: bool
    settings: dict
    server_time: datetime


class HeartbeatRequest(BaseModel):
    firmware_version: str | None = Field(default=None, max_length=32)
    payload: dict = Field(default_factory=dict)


class HeartbeatResponse(BaseModel):
    server_time: datetime
    settings: dict
    active_plan_version: int | None = None
    pending_events: int = 0


class IotTaskRead(BaseModel):
    id: uuid.UUID
    title: str
    description: str | None = None
    status: TaskStatus
    priority: TaskPriority
    estimate_minutes: int | None = None
    due_at: datetime | None = None
    assignee_id: uuid.UUID | None = None
    updated_at: datetime


class IotTasksResponse(BaseModel):
    server_time: datetime
    team_id: uuid.UUID
    device_id: uuid.UUID
    settings: dict
    tasks: list[IotTaskRead]
    nearest_deadline_at: datetime | None = None


class DeviceEventIn(BaseModel):
    client_event_id: str = Field(min_length=1, max_length=64)
    event_type: Literal[
        "timer_started", "timer_paused", "timer_resumed", "timer_stopped", "task_selected"
    ]
    task_id: uuid.UUID | None = None
    occurred_at: datetime
    payload: dict = Field(default_factory=dict)


class DeviceEventBatchRequest(BaseModel):
    events: list[DeviceEventIn] = Field(min_length=1, max_length=100)


class DeviceEventResult(BaseModel):
    client_event_id: str
    status: Literal["accepted", "duplicate", "rejected"]
    server_event_id: uuid.UUID | None = None
    session_id: uuid.UUID | None = None
    detail: str | None = None


class DeviceEventBatchResponse(BaseModel):
    server_time: datetime
    results: list[DeviceEventResult]


class DeviceEventRead(ORMModel):
    id: uuid.UUID
    device_id: uuid.UUID
    team_id: uuid.UUID
    client_event_id: str
    event_type: str
    task_id: uuid.UUID | None
    occurred_at: datetime
    received_at: datetime
    payload: dict
    result: dict


# --- Administration ------------------------------------------------------


class AdminUserUpdate(BaseModel):
    is_active: bool | None = None
    is_superuser: bool | None = None


class AdminStats(BaseModel):
    users_total: int
    users_active: int
    teams_total: int
    tasks_total: int
    devices_total: int
    devices_online: int
    documents_total: int
    time_sessions_total: int
    database_size_bytes: int | None = None
    last_backup_at: datetime | None = None
    server_time: datetime


class BackupRead(ORMModel):
    id: uuid.UUID
    filename: str
    kind: str
    size_bytes: int
    sha256: str
    note: str | None
    created_by_id: uuid.UUID | None
    created_at: datetime


class BackupCreate(BaseModel):
    note: str | None = Field(default=None, max_length=500)


class BackupRestoreRequest(BaseModel):
    confirmation: str = Field(min_length=1, max_length=40)


class BackupImportRequest(BaseModel):
    confirmation: str = Field(min_length=1, max_length=40)
    payload: dict


class SystemSettingsUpdate(BaseModel):
    app_name: str | None = Field(default=None, min_length=1, max_length=120)
    default_locale: Literal["uk", "en"] | None = None
    default_timezone: str | None = Field(default=None, max_length=64)
    daily_capacity_minutes: int | None = Field(default=None, ge=30, le=1440)
    max_upload_mb: int | None = Field(default=None, ge=1, le=100)
    llm_enabled: bool | None = None
    maintenance_mode: bool | None = None
    retention_months: int | None = Field(default=None, ge=1, le=120)
    support_email: str | None = Field(default=None, max_length=320)
