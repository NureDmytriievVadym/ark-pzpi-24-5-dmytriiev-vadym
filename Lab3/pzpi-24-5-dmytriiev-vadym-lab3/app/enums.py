"""Domain enumerations used by the database and API."""

from __future__ import annotations

from enum import Enum


class TeamRole(str, Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    OBSERVER = "observer"


class TaskStatus(str, Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    DONE = "done"
    CANCELLED = "cancelled"


class TaskPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class CalendarEventSource(str, Enum):
    MANUAL = "manual"
    ICAL = "ical"


class DocumentStatus(str, Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    EXTRACTED = "extracted"
    FAILED = "failed"


class ExtractionStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"


class ExtractedFieldType(str, Enum):
    TASK_TITLE = "task_title"
    DESCRIPTION = "description"
    DUE_DATE = "due_date"
    ESTIMATE_MINUTES = "estimate_minutes"


class PlanStatus(str, Enum):
    DRAFT = "draft"
    APPROVED = "approved"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"


class TimeSessionSource(str, Enum):
    MANUAL = "manual"
    ANDROID = "android"
    ESP32 = "esp32"


class DeviceEventType(str, Enum):
    TIMER_STARTED = "timer_started"
    TIMER_PAUSED = "timer_paused"
    TIMER_RESUMED = "timer_resumed"
    TIMER_STOPPED = "timer_stopped"
    TASK_SELECTED = "task_selected"
