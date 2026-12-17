"""Task dependency graph validation."""

from __future__ import annotations

import uuid
from collections import defaultdict, deque

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Task, TaskDependency


def dependency_would_cycle(
    db: Session,
    *,
    team_id: uuid.UUID,
    task_id: uuid.UUID,
    depends_on_task_id: uuid.UUID,
) -> bool:
    """Return True if adding task_id -> depends_on_task_id closes a cycle."""
    rows = db.execute(
        select(TaskDependency.task_id, TaskDependency.depends_on_task_id)
        .join(Task, Task.id == TaskDependency.task_id)
        .where(Task.team_id == team_id)
    ).all()
    graph: dict[uuid.UUID, list[uuid.UUID]] = defaultdict(list)
    for source, target in rows:
        graph[source].append(target)

    queue: deque[uuid.UUID] = deque([depends_on_task_id])
    visited: set[uuid.UUID] = set()
    while queue:
        current = queue.popleft()
        if current == task_id:
            return True
        if current in visited:
            continue
        visited.add(current)
        queue.extend(graph.get(current, []))
    return False
