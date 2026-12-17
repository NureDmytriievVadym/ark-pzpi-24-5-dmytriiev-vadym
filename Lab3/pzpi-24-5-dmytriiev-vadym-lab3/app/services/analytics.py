"""Plan/fact analytics with mathematical aggregation over time sessions."""

from __future__ import annotations

import uuid
from collections import defaultdict
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.enums import TaskStatus
from app.models import Task, TimeSession


def _deviation_percent(planned: int, actual: int) -> float:
    if planned > 0:
        return round((actual - planned) / planned * 100.0, 1)
    if actual > 0:
        return 100.0
    return 0.0


def _week_key(moment: datetime) -> tuple[str, str]:
    local = moment.astimezone(timezone.utc)
    iso = local.isocalendar()
    key = f"{iso.year}-W{iso.week:02d}"
    label = f"{iso.year}, тиждень {iso.week:02d}"
    return key, label


def build_plan_fact(
    db: Session,
    team_id: uuid.UUID,
    *,
    start: datetime | None = None,
    end: datetime | None = None,
    now: datetime | None = None,
) -> dict:
    now = now or datetime.now(timezone.utc)
    tasks = list(
        db.scalars(
            select(Task)
            .where(Task.team_id == team_id)
            .order_by(Task.due_at.nulls_last(), Task.created_at)
        ).all()
    )
    task_by_id = {task.id: task for task in tasks}
    session_query = select(TimeSession).where(TimeSession.team_id == team_id)
    if start is not None:
        session_query = session_query.where(TimeSession.ended_at > start)
    if end is not None:
        session_query = session_query.where(TimeSession.started_at < end)
    sessions = list(db.scalars(session_query).all())

    actual_by_task: dict[uuid.UUID, int] = defaultdict(int)
    sessions_by_task: dict[uuid.UUID, int] = defaultdict(int)
    actual_by_assignee: dict[str, int] = defaultdict(int)
    planned_by_assignee: dict[str, int] = defaultdict(int)
    tasks_by_assignee: dict[str, int] = defaultdict(int)
    sessions_by_assignee: dict[str, int] = defaultdict(int)
    by_week: dict[str, dict] = {}
    sessions_total = 0

    for session in sessions:
        task = task_by_id.get(session.task_id) if session.task_id else None
        if session.task_id is not None and task is not None:
            actual_by_task[session.task_id] += session.duration_seconds
            sessions_by_task[session.task_id] += 1
        sessions_total += 1
        assignee_key = (
            str(task.assignee_id)
            if task is not None and task.assignee_id is not None
            else "unassigned"
        )
        actual_by_assignee[assignee_key] += session.duration_seconds
        sessions_by_assignee[assignee_key] += 1
        week_key, week_label = _week_key(session.started_at)
        bucket = by_week.setdefault(
            week_key,
            {
                "key": week_key,
                "label": week_label,
                "planned_minutes": 0,
                "actual_seconds": 0,
                "tasks": set(),
                "sessions_count": 0,
            },
        )
        bucket["actual_seconds"] += session.duration_seconds
        bucket["sessions_count"] += 1
        if task is not None:
            bucket["tasks"].add(task.id)

    task_rows = []
    planned_total = 0
    actual_minutes_total = 0
    tasks_done = 0
    for task in tasks:
        planned = int(task.estimate_minutes or 0)
        actual_seconds = actual_by_task.get(task.id, 0)
        actual_minutes = int(round(actual_seconds / 60.0))
        planned_total += planned
        actual_minutes_total += actual_minutes
        assignee_key = str(task.assignee_id) if task.assignee_id else "unassigned"
        planned_by_assignee[assignee_key] += planned
        tasks_by_assignee[assignee_key] += 1
        if task.status == TaskStatus.DONE:
            tasks_done += 1
        if task.due_at is not None:
            week_key, week_label = _week_key(task.due_at)
            bucket = by_week.setdefault(
                week_key,
                {
                    "key": week_key,
                    "label": week_label,
                    "planned_minutes": 0,
                    "actual_seconds": 0,
                    "tasks": set(),
                    "sessions_count": 0,
                },
            )
            bucket["planned_minutes"] += planned
            bucket["tasks"].add(task.id)
        task_rows.append(
            {
                "task_id": task.id,
                "title": task.title,
                "status": task.status,
                "assignee_id": task.assignee_id,
                "planned_minutes": planned,
                "actual_minutes": actual_minutes,
                "deviation_percent": _deviation_percent(planned, actual_minutes),
                "sessions_count": sessions_by_task.get(task.id, 0),
                "completed": task.status == TaskStatus.DONE,
            }
        )

    assignee_keys = sorted(
        set(planned_by_assignee) | set(actual_by_assignee)
    )
    by_assignee = [
        {
            "key": key,
            "label": "Без виконавця" if key == "unassigned" else key,
            "planned_minutes": planned_by_assignee.get(key, 0),
            "actual_minutes": int(round(actual_by_assignee.get(key, 0) / 60.0)),
            "tasks_count": tasks_by_assignee.get(key, 0),
            "sessions_count": sessions_by_assignee.get(key, 0),
        }
        for key in assignee_keys
    ]
    weeks = []
    for key in sorted(by_week):
        bucket = by_week[key]
        weeks.append(
            {
                "key": bucket["key"],
                "label": bucket["label"],
                "planned_minutes": bucket["planned_minutes"],
                "actual_minutes": int(round(bucket["actual_seconds"] / 60.0)),
                "tasks_count": len(bucket["tasks"]),
                "sessions_count": bucket["sessions_count"],
            }
        )

    tasks_total = len(tasks)
    return {
        "team_id": team_id,
        "generated_at": now,
        "totals": {
            "planned_minutes": planned_total,
            "actual_minutes": actual_minutes_total,
            "deviation_percent": _deviation_percent(
                planned_total, actual_minutes_total
            ),
            "tasks_total": tasks_total,
            "tasks_done": tasks_done,
            "completion_percent": round(
                tasks_done / tasks_total * 100.0, 1
            )
            if tasks_total
            else 0.0,
            "sessions_total": sessions_total,
        },
        "tasks": task_rows,
        "by_assignee": by_assignee,
        "by_week": weeks,
    }
