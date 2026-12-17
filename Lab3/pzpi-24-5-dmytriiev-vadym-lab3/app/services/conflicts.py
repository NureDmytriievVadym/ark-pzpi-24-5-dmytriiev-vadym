"""Business logic: conflict detection, priority scoring and plan scheduling."""

from __future__ import annotations

import uuid
from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.enums import TaskPriority, TaskStatus

ACTIVE_STATUSES = (TaskStatus.TODO, TaskStatus.IN_PROGRESS, TaskStatus.BLOCKED)
PRIORITY_WEIGHTS = {
    TaskPriority.LOW: 1,
    TaskPriority.MEDIUM: 2,
    TaskPriority.HIGH: 3,
    TaskPriority.CRITICAL: 4,
}
KYIV = ZoneInfo("Europe/Kyiv")


def _task_maps(tasks):
    by_id = {task.id: task for task in tasks}
    dependencies: dict[uuid.UUID, list[uuid.UUID]] = defaultdict(list)
    dependents: dict[uuid.UUID, list[uuid.UUID]] = defaultdict(list)
    return by_id, dependencies, dependents


def load_dependency_graph(db: Session, team_id: uuid.UUID, tasks=None):
    """Return active task mapping and both adjacency directions for a team."""
    from app.models import Task, TaskDependency

    if tasks is None:
        tasks = list(
            db.scalars(
                select(Task).where(
                    Task.team_id == team_id,
                    Task.status.in_(ACTIVE_STATUSES),
                )
            ).all()
        )
    by_id = {task.id: task for task in tasks}
    dependencies: dict[uuid.UUID, list[uuid.UUID]] = defaultdict(list)
    dependents: dict[uuid.UUID, list[uuid.UUID]] = defaultdict(list)
    rows = db.scalars(
        select(TaskDependency).where(
            TaskDependency.task_id.in_(list(by_id)) if by_id else False
        )
    ).all()
    for row in rows:
        if row.depends_on_task_id in by_id and row.task_id in by_id:
            dependencies[row.task_id].append(row.depends_on_task_id)
            dependents[row.depends_on_task_id].append(row.task_id)
    return by_id, dependencies, dependents


def downstream_depth(task_id: uuid.UUID, dependents, _seen=None) -> int:
    """Longest chain of successor tasks that depend on ``task_id``."""
    seen = _seen or set()
    if task_id in seen:
        return 0
    seen = seen | {task_id}
    children = dependents.get(task_id, [])
    if not children:
        return 0
    return 1 + max(downstream_depth(child, dependents, seen) for child in children)


def calculate_priority(task, now: datetime, dependency_depth: int) -> dict:
    """Compute a transparent 0..100 priority score for a task.

    Formula: 30 * (priority weight / 4) + 45 * urgency + 15 * (depth / 5)
    + 10 * (status == in_progress).  Urgency grows linearly as the deadline
    approaches within seven days; overdue tasks have urgency 1.0.
    """
    weight = PRIORITY_WEIGHTS[task.priority]
    hours_until = None
    if task.due_at is not None:
        due = task.due_at
        if due.tzinfo is None:
            due = due.replace(tzinfo=timezone.utc)
        hours_until = (due - now).total_seconds() / 3600.0
        urgency = 1.0 if hours_until <= 0 else max(0.0, 1.0 - hours_until / 168.0)
    else:
        urgency = 0.0
    status_bonus = 10.0 if task.status == TaskStatus.IN_PROGRESS else 0.0
    score = (
        30.0 * (weight / 4.0)
        + 45.0 * urgency
        + 15.0 * (min(dependency_depth, 5) / 5.0)
        + status_bonus
    )
    if score >= 75:
        risk = "critical"
    elif score >= 55:
        risk = "high"
    elif score >= 35:
        risk = "medium"
    else:
        risk = "low"
    return {
        "priority_score": round(score, 1),
        "urgency_score": round(urgency * 100.0, 1),
        "priority_weight": weight,
        "dependency_depth": dependency_depth,
        "hours_until_due": round(hours_until, 1) if hours_until is not None else None,
        "risk_level": risk,
    }


def priority_report(db: Session, team_id: uuid.UUID, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    by_id, _, dependents = load_dependency_graph(db, team_id)
    items = []
    for task in by_id.values():
        depth = downstream_depth(task.id, dependents)
        metrics = calculate_priority(task, now, depth)
        items.append(
            {
                "task_id": task.id,
                "title": task.title,
                **metrics,
            }
        )
    items.sort(
        key=lambda item: (-item["priority_score"], item["title"]),
    )
    return {
        "team_id": team_id,
        "generated_at": now,
        "items": items,
    }


def detect_conflicts(
    db: Session,
    team_id: uuid.UUID,
    *,
    now: datetime | None = None,
    daily_capacity_minutes: int = 240,
) -> dict:
    """Find planning conflicts.  Results are advisory and never auto-applied."""
    now = now or datetime.now(timezone.utc)
    by_id, dependencies, dependents = load_dependency_graph(db, team_id)
    conflicts: list[dict] = []

    # 1. Two active tasks with deadlines within 12 hours of each other.
    dated = sorted(
        (task for task in by_id.values() if task.due_at is not None),
        key=lambda task: task.due_at,
    )
    for index, first in enumerate(dated):
        for second in dated[index + 1 :]:
            gap_hours = (second.due_at - first.due_at).total_seconds() / 3600.0
            if gap_hours > 12:
                break
            same_assignee = (
                first.assignee_id is not None
                and first.assignee_id == second.assignee_id
            )
            severity = "critical" if same_assignee else "medium"
            task_ids = sorted([first.id, second.id], key=str)
            conflicts.append(
                {
                    "id": f"deadline_overlap:{task_ids[0]}:{task_ids[1]}",
                    "type": "deadline_overlap",
                    "severity": severity,
                    "message": (
                        "Два активні дедлайни припадають на проміжок до 12 годин"
                        + (" в одного виконавця." if same_assignee else ".")
                    ),
                    "task_ids": task_ids,
                    "user_id": first.assignee_id if same_assignee else None,
                    "details": {
                        "hours_apart": round(gap_hours, 2),
                        "first_title": first.title,
                        "second_title": second.title,
                    },
                    "suggestions": [
                        "Розвести дедлайни або зменшити обсяг однієї із задач.",
                        "Перевірити залежність між задачами перед зміною дати.",
                    ],
                    "auto_applied": False,
                }
            )

    # 2. Per-assignee daily load above the configured capacity.
    daily_load: dict[tuple[uuid.UUID, date], list] = defaultdict(list)
    for task in by_id.values():
        if (
            task.assignee_id is None
            or task.estimate_minutes is None
            or task.due_at is None
        ):
            continue
        local_due = task.due_at.astimezone(KYIV)
        daily_load[(task.assignee_id, local_due.date())].append(task)
    for (assignee_id, due_date), tasks in daily_load.items():
        planned = sum(task.estimate_minutes or 0 for task in tasks)
        if planned <= daily_capacity_minutes:
            continue
        ratio = planned / daily_capacity_minutes
        severity = "critical" if ratio >= 1.5 else "high"
        conflicts.append(
            {
                "id": f"overload:{assignee_id}:{due_date.isoformat()}",
                "type": "overload",
                "severity": severity,
                "message": (
                    f"Навантаження виконавця на {due_date.strftime('%d.%m.%Y')} "
                    f"становить {planned} хв при нормі {daily_capacity_minutes} хв."
                ),
                "task_ids": sorted([task.id for task in tasks], key=str),
                "user_id": assignee_id,
                "details": {
                    "date": due_date.isoformat(),
                    "planned_minutes": planned,
                    "capacity_minutes": daily_capacity_minutes,
                    "overload_percent": round((ratio - 1.0) * 100, 1),
                },
                "suggestions": [
                    "Перенести найменш пріоритетну задачу на наступний день.",
                    "Розподілити задачі між іншими учасниками команди.",
                    "Зменшити оцінку лише після погодження з відповідальним.",
                ],
                "auto_applied": False,
            }
        )

    # 3. Dependency deadline and ordering violations.
    for task_id, predecessors in dependencies.items():
        task = by_id[task_id]
        for pred_id in predecessors:
            pred = by_id[pred_id]
            if (
                task.due_at is not None
                and pred.due_at is not None
                and task.due_at < pred.due_at
            ):
                conflicts.append(
                    {
                        "id": f"dependency_deadline:{task.id}:{pred.id}",
                        "type": "dependency_deadline",
                        "severity": "high",
                        "message": (
                            "Дедлайн задачі «"
                            f"{task.title}» раніший за дедлайн попередньої задачі "
                            f"«{pred.title}»."
                        ),
                        "task_ids": sorted([task.id, pred.id], key=str),
                        "user_id": task.assignee_id,
                        "details": {
                            "successor_id": str(task.id),
                            "predecessor_id": str(pred.id),
                        },
                        "suggestions": [
                            "Перенести дедлайн задачі-наступника після завершення попередника.",
                            "Переглянути залежність, якщо задачі можна виконувати паралельно.",
                        ],
                        "auto_applied": False,
                    }
                )
            if task.status in (TaskStatus.IN_PROGRESS, TaskStatus.DONE) and (
                pred.status != TaskStatus.DONE
            ):
                conflicts.append(
                    {
                        "id": f"dependency_order:{task.id}:{pred.id}",
                        "type": "dependency_order",
                        "severity": "critical" if task.status == TaskStatus.DONE else "high",
                        "message": (
                            f"Задача «{task.title}» уже {task.status.value}, "
                            f"але попередня задача «{pred.title}» не завершена."
                        ),
                        "task_ids": sorted([task.id, pred.id], key=str),
                        "user_id": task.assignee_id,
                        "details": {
                            "successor_status": task.status.value,
                            "predecessor_status": pred.status.value,
                        },
                        "suggestions": [
                            "Завершити попередню задачу або змінити статус наступника.",
                            "Зафіксувати виняток у коментарі до плану.",
                        ],
                        "auto_applied": False,
                    }
                )

    # 4. Overdue active tasks.
    for task in by_id.values():
        if task.due_at is None or task.due_at >= now:
            continue
        overdue_days = (now - task.due_at).total_seconds() / 86400.0
        conflicts.append(
            {
                "id": f"overdue:{task.id}",
                "type": "overdue",
                "severity": "high" if overdue_days >= 3 else "medium",
                "message": f"Задача «{task.title}» прострочена на {overdue_days:.1f} доби.",
                "task_ids": [task.id],
                "user_id": task.assignee_id,
                "details": {"overdue_days": round(overdue_days, 2)},
                "suggestions": [
                    "Оновити дедлайн або закрити задачу.",
                    "Повідомити команду про зміну строку.",
                ],
                "auto_applied": False,
            }
        )

    # 5. Critical task without an assignee and due within three days.
    horizon = now + timedelta(days=3)
    for task in by_id.values():
        if (
            task.assignee_id is None
            and task.priority in (TaskPriority.HIGH, TaskPriority.CRITICAL)
            and task.due_at is not None
            and task.due_at <= horizon
        ):
            conflicts.append(
                {
                    "id": f"unassigned:{task.id}",
                    "type": "unassigned",
                    "severity": "medium",
                    "message": f"Пріоритетна задача «{task.title}» не має виконавця.",
                    "task_ids": [task.id],
                    "user_id": None,
                    "details": {"priority": task.priority.value},
                    "suggestions": ["Призначити відповідального учасника команди."],
                    "auto_applied": False,
                }
            )

    conflicts.sort(key=lambda item: (item["severity"], item["type"], item["id"]))
    summary = defaultdict(int)
    for conflict in conflicts:
        summary["total"] += 1
        summary[conflict["severity"]] += 1
    return {
        "team_id": team_id,
        "generated_at": now,
        "conflicts": conflicts,
        "summary": dict(summary),
    }


def _next_slot_start(moment: datetime, workday_start_hour: int, capacity: int) -> datetime:
    local = moment.astimezone(KYIV)
    day_start = local.replace(hour=workday_start_hour, minute=0, second=0, microsecond=0)
    day_end = day_start + timedelta(minutes=capacity)
    if local.weekday() >= 5:  # Saturday/Sunday are non-working in the demo planner.
        days_ahead = 7 - local.weekday()
        day_start = (day_start + timedelta(days=days_ahead)).replace(
            hour=workday_start_hour
        )
    elif local < day_start:
        day_start = day_start
    elif local >= day_end:
        day_start = (day_start + timedelta(days=1)).replace(hour=workday_start_hour)
        if day_start.weekday() >= 5:
            day_start += timedelta(days=7 - day_start.weekday())
    else:
        day_start = local
    return day_start


def _allocate(
    cursor: datetime,
    earliest: datetime,
    minutes: int,
    workday_start_hour: int,
    capacity: int,
) -> tuple[datetime, datetime, list[dict]]:
    """Allocate ``minutes`` for one task starting no earlier than ``earliest``."""
    current = max(cursor, earliest).astimezone(KYIV)
    current = _next_slot_start(current, workday_start_hour, capacity)
    remaining = minutes
    first_start = current
    last_end = current
    segments: list[dict] = []
    while remaining > 0:
        day_start = current.replace(
            hour=workday_start_hour, minute=0, second=0, microsecond=0
        )
        day_end = day_start + timedelta(minutes=capacity)
        if current < day_start:
            current = day_start
        if current >= day_end or current.weekday() >= 5:
            current = _next_slot_start(
                (day_start + timedelta(days=1)),
                workday_start_hour,
                capacity,
            )
            continue
        available = int((day_end - current).total_seconds() // 60)
        chunk = min(remaining, available)
        if chunk <= 0:
            current = _next_slot_start(
                day_start + timedelta(days=1), workday_start_hour, capacity
            )
            continue
        end = current + timedelta(minutes=chunk)
        segments.append(
            {
                "start_at": current.isoformat(),
                "end_at": end.isoformat(),
                "minutes": chunk,
            }
        )
        remaining -= chunk
        last_end = end
        current = end
        if remaining > 0:
            current = _next_slot_start(
                day_end, workday_start_hour, capacity
            )
    return first_start, last_end, segments


def generate_schedule(
    db: Session,
    team_id: uuid.UUID,
    *,
    start_date: date,
    daily_capacity_minutes: int = 240,
    workday_start_hour: int = 9,
    now: datetime | None = None,
) -> dict:
    """Build a deterministic draft schedule respecting dependencies and capacity."""
    now = now or datetime.now(timezone.utc)
    by_id, dependencies, dependents = load_dependency_graph(db, team_id)
    start_local = datetime.combine(
        start_date, time(hour=workday_start_hour), tzinfo=KYIV
    ).astimezone(timezone.utc)
    scores = {}
    for task in by_id.values():
        depth = downstream_depth(task.id, dependents)
        scores[task.id] = calculate_priority(task, now, depth)["priority_score"]

    finished_end: dict[uuid.UUID, datetime] = {}
    assignee_cursor: dict[uuid.UUID | None, datetime] = {}
    scheduled: dict[uuid.UUID, dict] = {}
    remaining = set(by_id)
    unscheduled: list[dict] = []

    while remaining:
        ready = [
            task
            for task in (by_id[task_id] for task_id in remaining)
            if all(pred not in remaining for pred in dependencies.get(task.id, []))
        ]
        if not ready:
            # Defensive guard: cycles are rejected by the API, but keep the
            # planner total if legacy data contains one.
            for task_id in sorted(remaining, key=str):
                unscheduled.append(
                    {"task_id": str(task_id), "reason": "dependency_cycle"}
                )
            break
        ready.sort(
            key=lambda task: (
                -scores[task.id],
                task.due_at or datetime.max.replace(tzinfo=timezone.utc),
                str(task.id),
            )
        )
        task = ready[0]
        remaining.remove(task.id)
        minutes = task.estimate_minutes
        if minutes is None or minutes <= 0:
            unscheduled.append(
                {"task_id": str(task.id), "reason": "missing_estimate_minutes"}
            )
            continue
        cursor = assignee_cursor.get(task.assignee_id, start_local)
        earliest = start_local
        for pred_id in dependencies.get(task.id, []):
            pred_end = finished_end.get(pred_id)
            if pred_end is not None and pred_end > earliest:
                earliest = pred_end
        first_start, last_end, segments = _allocate(
            cursor,
            earliest,
            minutes,
            workday_start_hour,
            daily_capacity_minutes,
        )
        assignee_cursor[task.assignee_id] = last_end
        finished_end[task.id] = last_end
        scheduled[task.id] = {
            "task_id": str(task.id),
            "title": task.title,
            "assignee_id": str(task.assignee_id) if task.assignee_id else None,
            "start_at": first_start.astimezone(timezone.utc).isoformat(),
            "end_at": last_end.astimezone(timezone.utc).isoformat(),
            "planned_minutes": minutes,
            "priority_score": scores[task.id],
            "depends_on_task_ids": [
                str(pred_id) for pred_id in dependencies.get(task.id, [])
            ],
            "segments": segments,
            "late": bool(task.due_at and last_end > task.due_at),
        }

    entries = sorted(
        scheduled.values(),
        key=lambda entry: (entry["start_at"], str(entry["task_id"])),
    )
    return {
        "generated_at": now.isoformat(),
        "start_date": start_date.isoformat(),
        "timezone": "Europe/Kyiv",
        "daily_capacity_minutes": daily_capacity_minutes,
        "workday_start_hour": workday_start_hour,
        "entries": entries,
        "unscheduled": unscheduled,
        "total_planned_minutes": sum(
            entry["planned_minutes"] for entry in entries
        ),
    }
