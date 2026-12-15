"""Integration tests for the Calure REST API and PostgreSQL schema."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from helpers import create_team, register_and_login


def _iso(dt: datetime) -> str:
    return dt.isoformat().replace("+00:00", "Z")


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_register_login_and_profile(client: TestClient) -> None:
    user, headers = register_and_login(client)
    assert user["email"].startswith("user-")
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["display_name"] == "Test User"
    update = client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"display_name": "Вадим", "locale": "uk"},
    )
    assert update.status_code == 200
    assert update.json()["display_name"] == "Вадим"
    unauthorized = client.get("/api/v1/auth/me")
    assert unauthorized.status_code == 401


def test_team_roles_and_membership(client: TestClient) -> None:
    owner, owner_headers = register_and_login(client)
    member, _ = register_and_login(client)
    team_id = create_team(client, owner_headers, "Calure team")

    add = client.post(
        f"/api/v1/teams/{team_id}/members",
        headers=owner_headers,
        json={"email": member["email"], "role": "member"},
    )
    assert add.status_code == 201, add.text

    login = client.post(
        "/api/v1/auth/login",
        json={"email": member["email"], "password": "password123"},
    )
    member_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    teams = client.get("/api/v1/teams", headers=member_headers)
    assert teams.status_code == 200
    assert [team["id"] for team in teams.json()] == [team_id]

    forbidden = client.delete(f"/api/v1/teams/{team_id}", headers=member_headers)
    assert forbidden.status_code == 403

    members = client.get(f"/api/v1/teams/{team_id}/members", headers=owner_headers)
    assert members.status_code == 200
    roles = {row["user_id"]: row["role"] for row in members.json()}
    assert roles[owner["id"]] == "owner"
    assert roles[member["id"]] == "member"


def test_task_crud_and_dependency_cycle(client: TestClient) -> None:
    _, headers = register_and_login(client)
    team_id = create_team(client, headers)

    task_ids = []
    for index in range(3):
        response = client.post(
            f"/api/v1/teams/{team_id}/tasks",
            headers=headers,
            json={
                "title": f"Task {index + 1}",
                "estimate_minutes": 60,
                "due_at": _iso(datetime.now(timezone.utc) + timedelta(days=index + 1)),
            },
        )
        assert response.status_code == 201, response.text
        task_ids.append(response.json()["id"])

    first, second, third = task_ids
    assert client.post(
        f"/api/v1/tasks/{second}/dependencies",
        headers=headers,
        json={"depends_on_task_id": first},
    ).status_code == 201
    assert client.post(
        f"/api/v1/tasks/{third}/dependencies",
        headers=headers,
        json={"depends_on_task_id": second},
    ).status_code == 201
    cycle = client.post(
        f"/api/v1/tasks/{first}/dependencies",
        headers=headers,
        json={"depends_on_task_id": third},
    )
    assert cycle.status_code == 409
    self_dependency = client.post(
        f"/api/v1/tasks/{first}/dependencies",
        headers=headers,
        json={"depends_on_task_id": first},
    )
    assert self_dependency.status_code == 422

    dependencies = client.get(f"/api/v1/tasks/{third}/dependencies", headers=headers)
    assert dependencies.status_code == 200
    assert dependencies.json()[0]["depends_on_task_id"] == second

    update = client.patch(
        f"/api/v1/tasks/{first}",
        headers=headers,
        json={"status": "done"},
    )
    assert update.status_code == 200
    assert update.json()["status"] == "done"
    assert update.json()["completed_at"] is not None
    assert update.json()["version"] == 2


def test_calendar_export_and_import(client: TestClient) -> None:
    _, headers = register_and_login(client)
    team_id = create_team(client, headers)
    start = datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc)
    end = start + timedelta(hours=1)
    created = client.post(
        f"/api/v1/teams/{team_id}/events",
        headers=headers,
        json={
            "title": "Захист лабораторної",
            "starts_at": _iso(start),
            "ends_at": _iso(end),
        },
    )
    assert created.status_code == 201, created.text

    exported = client.get(f"/api/v1/teams/{team_id}/calendar.ics", headers=headers)
    assert exported.status_code == 200
    assert "BEGIN:VEVENT" in exported.text
    assert "Захист лабораторної" in exported.text

    duplicate = client.post(
        f"/api/v1/teams/{team_id}/calendar/import",
        headers=headers,
        json={"ical_text": exported.text},
    )
    assert duplicate.json()["imported"] == 0
    assert duplicate.json()["skipped"] == 1

    new_ical = (
        "BEGIN:VCALENDAR\r\nVERSION:2.0\r\n"
        "BEGIN:VEVENT\r\nUID:external-1\r\n"
        "DTSTART:20261221T120000Z\r\nDTEND:20261221T130000Z\r\n"
        "SUMMARY:Консультація\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
    )
    imported = client.post(
        f"/api/v1/teams/{team_id}/calendar/import",
        headers=headers,
        json={"ical_text": new_ical},
    )
    assert imported.json() == {"imported": 1, "skipped": 0}


def test_document_extraction_confirmation(client: TestClient) -> None:
    _, headers = register_and_login(client)
    team_id = create_team(client, headers)
    document = client.post(
        f"/api/v1/teams/{team_id}/documents",
        headers=headers,
        json={
            "filename": "schedule.pdf",
            "content_type": "application/pdf",
            "size_bytes": 12345,
            "sha256": "a" * 64,
            "storage_key": "team/schedule.pdf",
        },
    )
    assert document.status_code == 201, document.text
    document_id = document.json()["id"]

    invalid = client.post(
        f"/api/v1/documents/{document_id}/extracted-fields",
        headers=headers,
        json={
            "field_type": "due_date",
            "raw_value": "20.12.2026",
            "source_quote": "",
            "confidence": 0.8,
        },
    )
    assert invalid.status_code == 422

    field = client.post(
        f"/api/v1/documents/{document_id}/extracted-fields",
        headers=headers,
        json={
            "field_type": "due_date",
            "raw_value": "20.12.2026",
            "normalized_value": {"date": "2026-12-20"},
            "source_quote": "Дедлайн: 20.12.2026",
            "source_page": 2,
            "confidence": 0.82,
        },
    )
    assert field.status_code == 201, field.text
    field_id = field.json()["id"]
    assert field.json()["status"] == "pending"

    decision = client.post(
        f"/api/v1/extracted-fields/{field_id}/decision",
        headers=headers,
        json={"status": "confirmed"},
    )
    assert decision.status_code == 200
    assert decision.json()["status"] == "confirmed"
    assert decision.json()["reviewed_by_id"] is not None

    repeated = client.post(
        f"/api/v1/extracted-fields/{field_id}/decision",
        headers=headers,
        json={"status": "rejected"},
    )
    assert repeated.status_code == 409


def test_plan_approval_supersedes_previous(client: TestClient) -> None:
    _, headers = register_and_login(client)
    team_id = create_team(client, headers)

    first = client.post(
        f"/api/v1/teams/{team_id}/plans",
        headers=headers,
        json={"snapshot": {"tasks": []}, "notes": "first draft"},
    )
    assert first.status_code == 201, first.text
    first_id = first.json()["id"]
    approve_first = client.post(f"/api/v1/plans/{first_id}/approve", headers=headers)
    assert approve_first.status_code == 200
    assert approve_first.json()["status"] == "approved"

    second = client.post(
        f"/api/v1/teams/{team_id}/plans",
        headers=headers,
        json={"snapshot": {"tasks": [{"id": str(uuid.uuid4())}]}},
    )
    second_id = second.json()["id"]
    assert second.json()["version"] == 2
    approve_second = client.post(f"/api/v1/plans/{second_id}/approve", headers=headers)
    assert approve_second.json()["status"] == "approved"

    first_after = client.get(f"/api/v1/plans/{first_id}", headers=headers)
    assert first_after.json()["status"] == "superseded"


def test_time_sessions_summary_and_audit(client: TestClient) -> None:
    _, headers = register_and_login(client)
    team_id = create_team(client, headers)
    task = client.post(
        f"/api/v1/teams/{team_id}/tasks",
        headers=headers,
        json={"title": "Підготувати звіт", "estimate_minutes": 60},
    )
    task_id = task.json()["id"]
    start = datetime(2026, 12, 15, 10, 0, tzinfo=timezone.utc)
    end = start + timedelta(minutes=30)
    session = client.post(
        f"/api/v1/teams/{team_id}/time-sessions",
        headers=headers,
        json={
            "task_id": task_id,
            "started_at": _iso(start),
            "ended_at": _iso(end),
            "source": "manual",
        },
    )
    assert session.status_code == 201, session.text
    assert session.json()["duration_seconds"] == 1800

    summary = client.get(
        f"/api/v1/teams/{team_id}/time-sessions/summary", headers=headers
    )
    assert summary.status_code == 200
    assert summary.json() == [
        {
            "task_id": task_id,
            "task_title": "Підготувати звіт",
            "planned_minutes": 60,
            "actual_minutes": 30,
            "sessions_count": 1,
        }
    ]

    audit = client.get(f"/api/v1/teams/{team_id}/audit", headers=headers)
    assert audit.status_code == 200
    entity_types = {row["entity_type"] for row in audit.json()}
    assert {"team", "task", "time_session"}.issubset(entity_types)
