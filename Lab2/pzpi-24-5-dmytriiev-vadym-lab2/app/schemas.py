"""Pydantic request and response schemas for the Calure API."""

from __future__ import annotations

import uuid
from datetime import datetime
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
    team_id: uuid.UUID
    actor_id: uuid.UUID | None
    entity_type: str
    entity_id: uuid.UUID
    action: str
    payload: dict
    created_at: datetime
