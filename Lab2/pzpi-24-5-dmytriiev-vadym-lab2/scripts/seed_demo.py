"""Create deterministic demonstration data for the Calure API."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select

from app.core.security import hash_password
from app.database import SessionLocal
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
from app.models import (
    AuditLog,
    CalendarEvent,
    Document,
    ExtractedField,
    Plan,
    Task,
    TaskDependency,
    Team,
    TeamMember,
    TimeSession,
    User,
)

OWNER_EMAIL = "vadym@calure.local"
MEMBER_EMAIL = "member@calure.local"
PASSWORD = "password123"


def main() -> None:
    with SessionLocal() as db:
        existing = db.scalar(select(User).where(User.email == OWNER_EMAIL))
        if existing is not None:
            print("Demo data already exists; nothing to do.")
            return

        owner = User(
            email=OWNER_EMAIL,
            display_name="Дмитрієв Вадим",
            password_hash=hash_password(PASSWORD),
            locale="uk",
            timezone="Europe/Kyiv",
        )
        member = User(
            email=MEMBER_EMAIL,
            display_name="Учасник команди",
            password_hash=hash_password(PASSWORD),
            locale="uk",
            timezone="Europe/Kyiv",
        )
        db.add_all([owner, member])
        db.flush()

        team = Team(
            name="ПЗПІ-24-5 · Calure",
            description="Демонстраційна команда для захисту лабораторної роботи №2",
            owner_id=owner.id,
        )
        db.add(team)
        db.flush()
        db.add_all(
            [
                TeamMember(team_id=team.id, user_id=owner.id, role=TeamRole.OWNER),
                TeamMember(team_id=team.id, user_id=member.id, role=TeamRole.MEMBER),
            ]
        )

        now = datetime.now(timezone.utc).replace(microsecond=0)
        task_first = Task(
            team_id=team.id,
            title="Лабораторна №2: ER-діаграма",
            description="Спроєктувати таблиці, ключі та зв'язки для Calure.",
            status=TaskStatus.IN_PROGRESS,
            priority=TaskPriority.HIGH,
            assignee_id=owner.id,
            created_by_id=owner.id,
            estimate_minutes=120,
            due_at=now + timedelta(days=2),
        )
        task_second = Task(
            team_id=team.id,
            title="Реалізувати REST API",
            description="Підключити FastAPI до PostgreSQL та описати OpenAPI.",
            status=TaskStatus.TODO,
            priority=TaskPriority.CRITICAL,
            assignee_id=member.id,
            created_by_id=owner.id,
            estimate_minutes=180,
            due_at=now + timedelta(days=5),
        )
        db.add_all([task_first, task_second])
        db.flush()
        db.add(
            TaskDependency(
                task_id=task_second.id, depends_on_task_id=task_first.id
            )
        )

        event = CalendarEvent(
            team_id=team.id,
            title="Захист лабораторної роботи №2",
            description="Демонстрація API та бази даних.",
            starts_at=now + timedelta(days=7, hours=2),
            ends_at=now + timedelta(days=7, hours=3),
            source=CalendarEventSource.MANUAL,
            created_by_id=owner.id,
        )
        db.add(event)

        document = Document(
            team_id=team.id,
            uploaded_by_id=owner.id,
            filename="lab2-schedule.pdf",
            content_type="application/pdf",
            size_bytes=48213,
            sha256="b" * 64,
            storage_key="teams/demo/lab2-schedule.pdf",
            status=DocumentStatus.EXTRACTED,
        )
        db.add(document)
        db.flush()
        db.add(
            ExtractedField(
                document_id=document.id,
                team_id=team.id,
                field_type=ExtractedFieldType.DUE_DATE,
                raw_value="20.12.2026",
                normalized_value={"date": "2026-12-20"},
                source_quote="Дедлайн лабораторної роботи: 20.12.2026",
                source_page=1,
                confidence=Decimal("0.870"),
                status=ExtractionStatus.PENDING,
            )
        )

        plan = Plan(
            team_id=team.id,
            version=1,
            status=PlanStatus.DRAFT,
            snapshot={
                "tasks": [
                    {"id": str(task_first.id), "estimate_minutes": 120},
                    {"id": str(task_second.id), "estimate_minutes": 180},
                ]
            },
            notes="Чернетка плану для демонстрації.",
            created_by_id=owner.id,
        )
        db.add(plan)

        db.add(
            TimeSession(
                team_id=team.id,
                task_id=task_first.id,
                user_id=owner.id,
                source=TimeSessionSource.MANUAL,
                started_at=now - timedelta(hours=2),
                ended_at=now - timedelta(hours=1, minutes=15),
                duration_seconds=2700,
                note="Побудова ER-діаграми.",
            )
        )

        db.add(
            AuditLog(
                team_id=team.id,
                actor_id=owner.id,
                entity_type="team",
                entity_id=team.id,
                action="seeded",
                payload={"source": "scripts/seed_demo.py"},
            )
        )
        db.commit()
        print("Demo data created.")
        print(f"Owner: {OWNER_EMAIL} / {PASSWORD}")
        print(f"Member: {MEMBER_EMAIL} / {PASSWORD}")
        print(f"Team ID: {team.id}")


if __name__ == "__main__":
    main()
