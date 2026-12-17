"""Integration tests for Lab 3 business logic, administration and IoT sync."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from helpers import create_team, make_superuser, register_and_login


def _iso(dt: datetime) -> str:
    return dt.isoformat().replace("+00:00", "Z")


def _task(
    client: TestClient,
    headers: dict,
    team_id: str,
    title: str,
    **extra,
) -> dict:
    payload = {"title": title, **extra}
    response = client.post(
        f"/api/v1/teams/{team_id}/tasks", headers=headers, json=payload
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_conflicts_and_priority(client: TestClient) -> None:
    owner, headers = register_and_login(client)
    team_id = create_team(client, headers, "Conflicts team")
    now = datetime.now(timezone.utc).replace(microsecond=0)

    first = _task(
        client,
        headers,
        team_id,
        "Підготувати каркас",
        assignee_id=owner["id"],
        estimate_minutes=180,
        priority="high",
        due_at=_iso(now + timedelta(hours=1)),
    )
    second = _task(
        client,
        headers,
        team_id,
        "Написати API",
        assignee_id=owner["id"],
        estimate_minutes=180,
        priority="critical",
        due_at=_iso(now + timedelta(hours=2)),
    )
    third = _task(
        client,
        headers,
        team_id,
        "Підключити клієнт",
        assignee_id=owner["id"],
        estimate_minutes=60,
        priority="medium",
        status="in_progress",
        due_at=_iso(now + timedelta(minutes=30)),
    )
    add_dep = client.post(
        f"/api/v1/tasks/{second['id']}/dependencies",
        headers=headers,
        json={"depends_on_task_id": first["id"]},
    )
    assert add_dep.status_code == 201, add_dep.text
    add_dep2 = client.post(
        f"/api/v1/tasks/{third['id']}/dependencies",
        headers=headers,
        json={"depends_on_task_id": second["id"]},
    )
    assert add_dep2.status_code == 201, add_dep2.text
    overdue = _task(
        client,
        headers,
        team_id,
        "Прострочена задача",
        assignee_id=owner["id"],
        estimate_minutes=30,
        due_at=_iso(now - timedelta(days=2)),
    )
    unassigned = _task(
        client,
        headers,
        team_id,
        "Критична без виконавця",
        priority="critical",
        due_at=_iso(now + timedelta(days=1)),
    )

    response = client.get(
        f"/api/v1/teams/{team_id}/conflicts", headers=headers
    )
    assert response.status_code == 200, response.text
    report = response.json()
    types = {item["type"] for item in report["conflicts"]}
    assert {
        "deadline_overlap",
        "overload",
        "dependency_deadline",
        "dependency_order",
        "overdue",
        "unassigned",
    } <= types
    assert all(item["auto_applied"] is False for item in report["conflicts"])
    assert all(item["suggestions"] for item in report["conflicts"])
    assert report["summary"]["total"] == len(report["conflicts"])
    overload = next(
        item for item in report["conflicts"] if item["type"] == "overload"
    )
    assert overload["details"]["capacity_minutes"] == 240
    # Capacity override via query parameter reduces load threshold.
    custom = client.get(
        f"/api/v1/teams/{team_id}/conflicts",
        headers=headers,
        params={"capacity_minutes": 600},
    )
    assert custom.status_code == 200
    assert not any(
        item["type"] == "overload" and item["details"]["date"] == overload["details"]["date"]
        for item in custom.json()["conflicts"]
    )

    priority = client.get(f"/api/v1/teams/{team_id}/priority", headers=headers)
    assert priority.status_code == 200, priority.text
    items = priority.json()["items"]
    assert len(items) == 5
    scores = [item["priority_score"] for item in items]
    assert scores == sorted(scores, reverse=True)
    assert all(0 <= score <= 100 for score in scores)
    item_by_id = {item["task_id"]: item for item in items}
    assert item_by_id[second["id"]]["dependency_depth"] >= 1
    assert item_by_id[unassigned["id"]]["risk_level"] in {"high", "critical"}
    assert overdue["id"] in item_by_id


def test_plan_generation_comments_and_capacity(client: TestClient) -> None:
    owner, headers = register_and_login(client)
    member, _ = register_and_login(client)
    team_id = create_team(client, headers, "Planning team")
    add_member = client.post(
        f"/api/v1/teams/{team_id}/members",
        headers=headers,
        json={"email": member["email"], "role": "member"},
    )
    assert add_member.status_code == 201
    member_login = client.post(
        "/api/v1/auth/login",
        json={"email": member["email"], "password": "password123"},
    )
    member_headers = {
        "Authorization": f"Bearer {member_login.json()['access_token']}"
    }
    due = datetime(2026, 12, 25, 18, 0, tzinfo=timezone.utc)
    first = _task(
        client,
        headers,
        team_id,
        "Етап 1",
        assignee_id=owner["id"],
        estimate_minutes=120,
        priority="critical",
        due_at=_iso(due),
    )
    second = _task(
        client,
        headers,
        team_id,
        "Етап 2",
        assignee_id=owner["id"],
        estimate_minutes=180,
        priority="high",
        due_at=_iso(due + timedelta(days=1)),
    )
    third = _task(
        client,
        headers,
        team_id,
        "Етап 3 без оцінки",
        assignee_id=owner["id"],
        priority="low",
    )
    assert (
        client.post(
            f"/api/v1/tasks/{second['id']}/dependencies",
            headers=headers,
            json={"depends_on_task_id": first["id"]},
        ).status_code
        == 201
    )
    generated = client.post(
        f"/api/v1/teams/{team_id}/plans/generate",
        headers=headers,
        json={
            "start_date": "2026-12-21",
            "daily_capacity_minutes": 240,
            "workday_start_hour": 9,
            "notes": "Автоматична чернетка",
        },
    )
    assert generated.status_code == 201, generated.text
    plan = generated.json()
    assert plan["version"] == 1
    assert plan["status"] == "draft"
    schedule = plan["snapshot"]["schedule"]
    entries = {entry["task_id"]: entry for entry in schedule["entries"]}
    assert first["id"] in entries and second["id"] in entries
    assert third["id"] in schedule["entries"] or any(
        item["task_id"] == third["id"] for item in schedule["unscheduled"]
    )
    first_start = datetime.fromisoformat(entries[first["id"]]["start_at"])
    first_end = datetime.fromisoformat(entries[first["id"]]["end_at"])
    second_start = datetime.fromisoformat(entries[second["id"]]["start_at"])
    assert first_start.weekday() == 0
    assert second_start >= first_end
    assert entries[second["id"]]["depends_on_task_ids"] == [first["id"]]
    assert schedule["total_planned_minutes"] == 300

    comment = client.post(
        f"/api/v1/plans/{plan['id']}/comments",
        headers=member_headers,
        json={"body": "Пропоную почати з першого етапу."},
    )
    assert comment.status_code == 201, comment.text
    comments = client.get(
        f"/api/v1/plans/{plan['id']}/comments", headers=member_headers
    )
    assert comments.status_code == 200
    assert comments.json()[0]["body"].startswith("Пропоную")

    forbidden = client.post(
        f"/api/v1/plans/{plan['id']}/approve", headers=member_headers
    )
    assert forbidden.status_code == 403
    approved = client.post(
        f"/api/v1/plans/{plan['id']}/approve", headers=headers
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    assert approved.json()["approved_by_id"] == owner["id"]

    rejected_generate = client.post(
        f"/api/v1/teams/{team_id}/plans/generate",
        headers=headers,
        json={"start_date": "2026-12-22"},
    )
    assert rejected_generate.status_code == 201
    assert rejected_generate.json()["version"] == 2
    second_approve = client.post(
        f"/api/v1/plans/{approved.json()['id']}/approve", headers=headers
    )
    assert second_approve.status_code == 409


def test_plan_fact_analytics(client: TestClient) -> None:
    owner, headers = register_and_login(client)
    team_id = create_team(client, headers, "Analytics team")
    now = datetime.now(timezone.utc).replace(microsecond=0)
    first = _task(
        client,
        headers,
        team_id,
        "Задача А",
        assignee_id=owner["id"],
        estimate_minutes=60,
        due_at=_iso(now + timedelta(days=1)),
    )
    second = _task(
        client,
        headers,
        team_id,
        "Задача Б",
        assignee_id=owner["id"],
        estimate_minutes=120,
        due_at=_iso(now + timedelta(days=2)),
    )
    session = client.post(
        f"/api/v1/teams/{team_id}/time-sessions",
        headers=headers,
        json={
            "task_id": first["id"],
            "started_at": _iso(now - timedelta(hours=2)),
            "ended_at": _iso(now - timedelta(hours=1, minutes=30)),
            "source": "manual",
        },
    )
    assert session.status_code == 201, session.text
    assert session.json()["duration_seconds"] == 1800
    second_session = client.post(
        f"/api/v1/teams/{team_id}/time-sessions",
        headers=headers,
        json={
            "task_id": second["id"],
            "started_at": _iso(now - timedelta(hours=4)),
            "ended_at": _iso(now - timedelta(hours=2, minutes=30)),
            "source": "esp32",
        },
    )
    assert second_session.status_code == 201
    done = client.patch(
        f"/api/v1/tasks/{first['id']}",
        headers=headers,
        json={"status": "done"},
    )
    assert done.status_code == 200

    response = client.get(
        f"/api/v1/teams/{team_id}/analytics/plan-fact", headers=headers
    )
    assert response.status_code == 200, response.text
    report = response.json()
    assert report["totals"]["planned_minutes"] == 180
    assert report["totals"]["actual_minutes"] == 120
    assert report["totals"]["deviation_percent"] == -33.3
    assert report["totals"]["tasks_done"] == 1
    assert report["totals"]["completion_percent"] == 50.0
    assert report["totals"]["sessions_total"] == 2
    task_rows = {row["task_id"]: row for row in report["tasks"]}
    assert task_rows[first["id"]]["actual_minutes"] == 30
    assert task_rows[first["id"]]["deviation_percent"] == -50.0
    assert task_rows[second["id"]]["actual_minutes"] == 90
    assert report["by_assignee"][0]["planned_minutes"] == 180
    assert report["by_assignee"][0]["actual_minutes"] == 120
    assert len(report["by_week"]) >= 1


def test_admin_access_settings_and_users(client: TestClient) -> None:
    owner, owner_headers = register_and_login(client)
    member, _ = register_and_login(client)
    forbidden = client.get("/api/v1/admin/stats", headers=owner_headers)
    assert forbidden.status_code == 403
    make_superuser(owner["id"])

    stats = client.get("/api/v1/admin/stats", headers=owner_headers)
    assert stats.status_code == 200, stats.text
    body = stats.json()
    assert body["users_total"] >= 2
    assert body["database_size_bytes"] is None or body["database_size_bytes"] > 0

    users = client.get("/api/v1/admin/users", headers=owner_headers)
    assert users.status_code == 200
    assert len(users.json()) >= 2
    found = client.get(
        "/api/v1/admin/users", headers=owner_headers, params={"query": "Test"}
    )
    assert found.status_code == 200

    deactivate = client.patch(
        f"/api/v1/admin/users/{member['id']}",
        headers=owner_headers,
        json={"is_active": False},
    )
    assert deactivate.status_code == 200
    assert deactivate.json()["is_active"] is False
    login = client.post(
        "/api/v1/auth/login",
        json={"email": member["email"], "password": "password123"},
    )
    assert login.status_code == 401
    reactivate = client.patch(
        f"/api/v1/admin/users/{member['id']}",
        headers=owner_headers,
        json={"is_active": True},
    )
    assert reactivate.status_code == 200
    self_deactivate = client.patch(
        f"/api/v1/admin/users/{owner['id']}",
        headers=owner_headers,
        json={"is_active": False},
    )
    assert self_deactivate.status_code == 400
    last_superuser = client.patch(
        f"/api/v1/admin/users/{owner['id']}",
        headers=owner_headers,
        json={"is_superuser": False},
    )
    assert last_superuser.status_code == 409

    settings = client.get("/api/v1/admin/settings", headers=owner_headers)
    assert settings.status_code == 200
    assert settings.json()["daily_capacity_minutes"] == 240
    updated = client.put(
        "/api/v1/admin/settings",
        headers=owner_headers,
        json={"daily_capacity_minutes": 300, "llm_enabled": False},
    )
    assert updated.status_code == 200
    assert updated.json()["daily_capacity_minutes"] == 300
    assert updated.json()["llm_enabled"] is False

    anonymize = client.post(
        f"/api/v1/admin/users/{member['id']}/anonymize",
        headers=owner_headers,
    )
    assert anonymize.status_code == 204
    audit = client.get(
        "/api/v1/admin/audit",
        headers=owner_headers,
        params={"entity_type": "system_settings"},
    )
    assert audit.status_code == 200
    assert any(row["action"] == "updated" for row in audit.json())
    certificates = client.get("/api/v1/admin/certificates", headers=owner_headers)
    assert certificates.status_code == 200
    assert "items" in certificates.json()


def test_backup_export_import_restore(client: TestClient) -> None:
    owner, headers = register_and_login(client)
    make_superuser(owner["id"])
    team_id = create_team(client, headers, "Backup team")
    client.put(
        "/api/v1/admin/settings",
        headers=headers,
        json={"daily_capacity_minutes": 240},
    )
    task = _task(client, headers, team_id, "До резервної копії")

    created = client.post(
        "/api/v1/admin/backups",
        headers=headers,
        json={"note": "Перед змінами"},
    )
    assert created.status_code == 201, created.text
    backup = created.json()
    check = Path("/tmp/calure_lab3_backups") / backup["filename"]
    assert check.exists()
    listed = client.get("/api/v1/admin/backups", headers=headers)
    assert listed.status_code == 200
    assert any(item["id"] == backup["id"] for item in listed.json())
    download = client.get(
        f"/api/v1/admin/backups/{backup['id']}/download", headers=headers
    )
    assert download.status_code == 200
    assert download.json()["format"] == "calure-backup"
    exported = client.get("/api/v1/admin/export", headers=headers)
    assert exported.status_code == 200
    export_payload = exported.json()
    assert export_payload["counts"]["tasks"] >= 1

    extra = _task(client, headers, team_id, "Після копії")
    assert extra["id"]
    client.put(
        "/api/v1/admin/settings",
        headers=headers,
        json={"daily_capacity_minutes": 420},
    )
    wrong = client.post(
        f"/api/v1/admin/backups/{backup['id']}/restore",
        headers=headers,
        json={"confirmation": "restore"},
    )
    assert wrong.status_code == 400
    restored = client.post(
        f"/api/v1/admin/backups/{backup['id']}/restore",
        headers=headers,
        json={"confirmation": "RESTORE"},
    )
    assert restored.status_code == 200, restored.text
    tasks_after = client.get(f"/api/v1/teams/{team_id}/tasks", headers=headers)
    assert tasks_after.status_code == 200
    assert [item["id"] for item in tasks_after.json()] == [task["id"]]
    settings_after = client.get("/api/v1/admin/settings", headers=headers)
    assert settings_after.json()["daily_capacity_minutes"] == 240

    imported = client.post(
        "/api/v1/admin/import",
        headers=headers,
        json={"confirmation": "IMPORT", "payload": export_payload},
    )
    assert imported.status_code == 200, imported.text
    assert imported.json()["restored"]["tasks"] >= 1
    wrong_import = client.post(
        "/api/v1/admin/import",
        headers=headers,
        json={"confirmation": "NOPE", "payload": export_payload},
    )
    assert wrong_import.status_code == 400
    deleted = client.delete(
        f"/api/v1/admin/backups/{backup['id']}", headers=headers
    )
    assert deleted.status_code == 204
    assert not check.exists()


def test_device_pairing_settings_and_offline_events(client: TestClient) -> None:
    owner, headers = register_and_login(client)
    team_id = create_team(client, headers, "IoT team")
    code_response = client.post(
        f"/api/v1/teams/{team_id}/devices/pairing-codes",
        headers=headers,
        json={"ttl_minutes": 10},
    )
    assert code_response.status_code == 201, code_response.text
    code = code_response.json()["code"]
    pair = client.post(
        "/api/v1/iot/pair",
        json={
            "pairing_code": code,
            "name": "ESP32-Таймер",
            "serial_number": "esp32-demo-001",
            "firmware_version": "1.0.0",
        },
    )
    assert pair.status_code == 201, pair.text
    paired = pair.json()
    device_token = paired["device_token"]
    device_id = paired["device_id"]
    device_headers = {"Authorization": f"Bearer {device_token}"}
    reuse = client.post(
        "/api/v1/iot/pair",
        json={
            "pairing_code": code,
            "name": "Інший",
            "serial_number": "esp32-demo-002",
        },
    )
    assert reuse.status_code == 409
    invalid = client.post(
        "/api/v1/iot/pair",
        json={
            "pairing_code": "BADCODE1",
            "name": "Інший",
            "serial_number": "esp32-demo-003",
        },
    )
    assert invalid.status_code == 404

    me = client.get("/api/v1/iot/me", headers=device_headers)
    assert me.status_code == 200
    assert me.json()["team_name"] == "IoT team"
    assert me.json()["settings"]["work_minutes"] == 25

    task = _task(
        client,
        headers,
        team_id,
        "Задача для таймера",
        assignee_id=owner["id"],
        estimate_minutes=40,
        due_at=_iso(datetime.now(timezone.utc) + timedelta(days=1)),
    )
    tasks = client.get("/api/v1/iot/tasks", headers=device_headers)
    assert tasks.status_code == 200, tasks.text
    assert tasks.json()["tasks"][0]["title"] == "Задача для таймера"
    assert tasks.json()["nearest_deadline_at"] is not None

    update = client.patch(
        f"/api/v1/devices/{device_id}",
        headers=headers,
        json={
            "name": "ESP32 на столі",
            "settings": {"brightness": 80, "work_minutes": 50, "locale": "en"},
        },
    )
    assert update.status_code == 200, update.text
    assert update.json()["settings"]["brightness"] == 80
    assert update.json()["settings"]["work_minutes"] == 50
    assert update.json()["settings"]["break_minutes"] == 5
    assert update.json()["online"] is True
    heartbeat = client.post(
        "/api/v1/iot/heartbeat",
        headers=device_headers,
        json={"firmware_version": "1.0.1", "payload": {"rssi": -55}},
    )
    assert heartbeat.status_code == 200
    assert heartbeat.json()["settings"]["locale"] == "en"
    tasks_after = client.get("/api/v1/iot/tasks", headers=device_headers)
    assert tasks_after.json()["settings"]["work_minutes"] == 50

    now = datetime.now(timezone.utc).replace(microsecond=0)
    started = now - timedelta(minutes=40)
    event = {
        "client_event_id": "evt-stop-1",
        "event_type": "timer_stopped",
        "task_id": task["id"],
        "occurred_at": _iso(now),
        "payload": {
            "started_at": _iso(started),
            "ended_at": _iso(now),
            "duration_seconds": 2400,
        },
    }
    batch = client.post(
        "/api/v1/iot/events",
        headers=device_headers,
        json={"events": [event]},
    )
    assert batch.status_code == 200, batch.text
    result = batch.json()["results"][0]
    assert result["status"] == "accepted"
    assert result["session_id"] is not None
    duplicate = client.post(
        "/api/v1/iot/events",
        headers=device_headers,
        json={"events": [event]},
    )
    assert duplicate.status_code == 200
    assert duplicate.json()["results"][0]["status"] == "duplicate"
    assert duplicate.json()["results"][0]["server_event_id"] == result["server_event_id"]

    sessions = client.get(
        f"/api/v1/teams/{team_id}/time-sessions", headers=headers
    )
    assert sessions.status_code == 200
    assert len(sessions.json()) == 1
    assert sessions.json()[0]["source"] == "esp32"
    assert sessions.json()[0]["duration_seconds"] == 2400

    rejected = client.post(
        "/api/v1/iot/events",
        headers=device_headers,
        json={
            "events": [
                {
                    "client_event_id": "evt-bad-task",
                    "event_type": "timer_started",
                    "task_id": str(uuid.uuid4()),
                    "occurred_at": _iso(now),
                    "payload": {},
                }
            ]
        },
    )
    assert rejected.status_code == 200
    assert rejected.json()["results"][0]["status"] == "rejected"

    devices = client.get(f"/api/v1/teams/{team_id}/devices", headers=headers)
    assert devices.status_code == 200
    assert devices.json()[0]["name"] == "ESP32 на столі"
    events = client.get(
        f"/api/v1/devices/{device_id}/events", headers=headers
    )
    assert events.status_code == 200
    assert len(events.json()) >= 1

    member, _ = register_and_login(client)
    client.post(
        f"/api/v1/teams/{team_id}/members",
        headers=headers,
        json={"email": member["email"], "role": "member"},
    )
    member_login = client.post(
        "/api/v1/auth/login",
        json={"email": member["email"], "password": "password123"},
    )
    member_headers = {
        "Authorization": f"Bearer {member_login.json()['access_token']}"
    }
    forbidden = client.patch(
        f"/api/v1/devices/{device_id}",
        headers=member_headers,
        json={"name": "Не можна"},
    )
    assert forbidden.status_code == 403
    deleted = client.delete(f"/api/v1/devices/{device_id}", headers=headers)
    assert deleted.status_code == 204
    revoked = client.get("/api/v1/iot/me", headers=device_headers)
    assert revoked.status_code == 401


def test_personal_data_export_and_self_deletion(client: TestClient) -> None:
    user, headers = register_and_login(client)
    exported = client.get("/api/v1/users/me/export", headers=headers)
    assert exported.status_code == 200
    assert exported.json()["profile"]["email"] == user["email"]
    create_team(client, headers, "Owned team")
    blocked = client.delete("/api/v1/users/me", headers=headers)
    assert blocked.status_code == 409

    other, other_headers = register_and_login(client)
    deleted = client.delete("/api/v1/users/me", headers=other_headers)
    assert deleted.status_code == 204
    login = client.post(
        "/api/v1/auth/login",
        json={"email": other["email"], "password": "password123"},
    )
    assert login.status_code == 401
