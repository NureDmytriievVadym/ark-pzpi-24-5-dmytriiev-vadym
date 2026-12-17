"""Full end-to-end demonstration of the deployed Calure system (Lab 5).

Exercises: web console availability, auth/RBAC, business logic (conflicts,
priorities, plan generation/approval/comments), LLM field confirmation,
administration (settings, backup, restore, export, audit, certificates),
IoT pairing and offline timer sync with the Lab 4 simulator, and plan/fact.
Uses only the Python standard library and the compiled C++ simulator.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
LAB5_DIR = SCRIPT_DIR.parent
REPO_ROOT = LAB5_DIR.parents[1]
LAB4_DIR = REPO_ROOT / "Lab4" / "pzpi-24-5-dmytriiev-vadym-lab4"
SIMULATOR = LAB4_DIR / "build" / "calure_iot_sim"
BASE_URL = os.environ.get("CALURE_SERVER_URL", "http://127.0.0.1:8000").rstrip("/")


def http(method: str, path: str, token: str | None = None, payload: dict | None = None):
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(
        BASE_URL + path, data=data, headers=headers, method=method
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            body = response.read().decode("utf-8")
            if "application/json" in response.headers.get("Content-Type", ""):
                return response.status, json.loads(body) if body else None
            return response.status, body
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8")
        try:
            return error.code, json.loads(body)
        except json.JSONDecodeError:
            return error.code, body


def expect(condition: bool, message: str, detail=None) -> None:
    if not condition:
        print(f"FAIL: {message}" + (f" ({detail})" if detail is not None else ""))
        raise SystemExit(1)
    print(f"  ok: {message}")


def run_sim(env: dict, *args: str) -> str:
    completed = subprocess.run(
        [str(SIMULATOR), *args],
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=30,
    )
    output = completed.stdout
    print(f"$ calure_iot_sim {' '.join(args)}")
    print(output.rstrip())
    expect(completed.returncode == 0, f"simulator {' '.join(args)}")
    return output


def main() -> int:
    print(f"Calure deployment E2E demo against {BASE_URL}")

    print("\n[1] Deployment health and web console")
    status, health = http("GET", "/health")
    expect(status == 200 and health["status"] == "ok", "GET /health")
    status, html = http("GET", "/")
    expect(status == 200 and "Calure" in html and "app.js" in html, "web console HTML")
    status, js = http("GET", "/static/app.js")
    expect(status == 200 and '"uk"' in js and '"en"' in js, "web console assets and uk/en i18n")
    status, openapi = http("GET", "/openapi.json")
    expect(status == 200 and len(openapi["paths"]) >= 58, "OpenAPI specification")

    print("\n[2] Authentication and team context")
    status, login = http(
        "POST",
        "/api/v1/auth/login",
        payload={"email": "vadym@calure.local", "password": "password123"},
    )
    expect(status == 200 and login.get("access_token"), "owner login", login)
    token = login["access_token"]
    status, me = http("GET", "/api/v1/auth/me", token)
    expect(status == 200 and me["is_superuser"] is True, "superuser profile", me)
    status, teams = http("GET", "/api/v1/teams", token)
    expect(status == 200 and len(teams) >= 1, "team list", teams)
    team_id = teams[0]["id"]
    print(f"  team: {teams[0]['name']} ({team_id})")
    status, ics = http("GET", f"/api/v1/teams/{team_id}/calendar.ics", token)
    expect(status == 200 and "BEGIN:VCALENDAR" in ics, "iCalendar export")
    status, member_login = http(
        "POST",
        "/api/v1/auth/login",
        payload={"email": "member@calure.local", "password": "password123"},
    )
    expect(status == 200 and member_login.get("access_token"), "member login")
    status, denied = http("GET", "/api/v1/admin/stats", member_login["access_token"])
    expect(status == 403, "RBAC denies admin stats to member", denied)

    print("\n[3] Business logic: conflicts, priorities, plan draft and approval")
    status, conflicts = http("GET", f"/api/v1/teams/{team_id}/conflicts", token)
    expect(status == 200 and conflicts["summary"]["total"] >= 3, "conflict detection", conflicts)
    types = sorted({item["type"] for item in conflicts["conflicts"]})
    expect("overload" in types, "overload conflict present", types)
    expect(all(item["auto_applied"] is False for item in conflicts["conflicts"]), "suggestions are advisory")
    status, priority = http("GET", f"/api/v1/teams/{team_id}/priority", token)
    expect(status == 200 and len(priority["items"]) >= 3, "priority ranking", priority)
    print(f"  top priority: {priority['items'][0]['title']} score={priority['items'][0]['priority_score']}")

    tomorrow = (datetime.now(timezone.utc) + timedelta(days=1)).date().isoformat()
    status, plan = http(
        "POST",
        f"/api/v1/teams/{team_id}/plans/generate",
        token,
        {"start_date": tomorrow, "daily_capacity_minutes": 240, "workday_start_hour": 9},
    )
    expect(status == 201 and plan["status"] == "draft", "generate plan draft", plan)
    schedule = plan["snapshot"]["schedule"]
    expect(len(schedule["entries"]) >= 2, "schedule entries generated", schedule["entries"])
    status, comment = http(
        "POST",
        f"/api/v1/plans/{plan['id']}/comments",
        token,
        {"body": "План перевірено в межах наскрізного тестування."},
    )
    expect(status == 201, "plan comment added", comment)
    status, approved = http("POST", f"/api/v1/plans/{plan['id']}/approve", token)
    expect(status == 200 and approved["status"] == "approved", "plan approved", approved)
    status, plans = http("GET", f"/api/v1/teams/{team_id}/plans", token)
    expect(status == 200 and plans[0]["id"] == plan["id"], "newest plan first", plans)
    superseded = [item for item in plans if item["status"] == "superseded"]
    expect(len(superseded) >= 1, "previous approved plan superseded", superseded)

    print("\n[4] LLM field confirmation (human in the loop)")
    status, documents = http("GET", f"/api/v1/teams/{team_id}/documents", token)
    expect(status == 200 and len(documents) >= 1, "documents list", documents)
    document_id = documents[0]["id"]
    status, fields = http("GET", f"/api/v1/documents/{document_id}/extracted-fields", token)
    expect(status == 200 and len(fields) >= 1, "extracted fields list", fields)
    pending_field = next((field for field in fields if field["status"] == "pending"), None)
    if pending_field is not None:
        status, decided = http(
            "POST",
            f"/api/v1/extracted-fields/{pending_field['id']}/decision",
            token,
            {"status": "confirmed"},
        )
        expect(status == 200 and decided["status"] == "confirmed", "field confirmed", decided)
    else:
        print("  note: no pending field left; confirmation tested in Lab 3 suite")

    print("\n[5] Administration: settings, backup, restore, export, audit, certificates")
    status, stats = http("GET", "/api/v1/admin/stats", token)
    expect(status == 200 and stats["users_total"] >= 2, "admin statistics", stats)
    status, settings = http("GET", "/api/v1/admin/settings", token)
    expect(status == 200 and settings["daily_capacity_minutes"] == 240, "default settings", settings)
    status, settings = http(
        "PUT",
        "/api/v1/admin/settings",
        token,
        {"daily_capacity_minutes": 300, "llm_enabled": False, "support_email": "support@calure.local"},
    )
    expect(status == 200 and settings["daily_capacity_minutes"] == 300, "settings updated", settings)
    status, backup = http(
        "POST", "/api/v1/admin/backups", token, {"note": "Lab5 deployment E2E"}
    )
    expect(status == 201 and backup["size_bytes"] > 0, "backup created", backup)
    status, before_tasks = http("GET", f"/api/v1/teams/{team_id}/tasks", token)
    task_titles = {task["title"] for task in before_tasks}
    status, extra = http(
        "POST",
        f"/api/v1/teams/{team_id}/tasks",
        token,
        {"title": "Тимчасова задача для перевірки відновлення", "estimate_minutes": 15},
    )
    expect(status == 201, "temporary task created", extra)
    status, _ = http(
        "PUT", "/api/v1/admin/settings", token, {"daily_capacity_minutes": 420}
    )
    expect(status == 200, "settings changed after backup")
    status, restored = http(
        "POST",
        f"/api/v1/admin/backups/{backup['id']}/restore",
        token,
        {"confirmation": "RESTORE"},
    )
    expect(status == 200 and restored["restored"]["tasks"] >= 4, "backup restored", restored)
    status, after_tasks = http("GET", f"/api/v1/teams/{team_id}/tasks", token)
    expect(
        status == 200
        and {task["title"] for task in after_tasks} == task_titles
        and "Тимчасова задача для перевірки відновлення" not in {t["title"] for t in after_tasks},
        "restore rolled back temporary task",
    )
    status, settings_after = http("GET", "/api/v1/admin/settings", token)
    expect(status == 200 and settings_after["daily_capacity_minutes"] == 300, "restore rolled back settings")
    status, _ = http(
        "PUT",
        "/api/v1/admin/settings",
        token,
        {"daily_capacity_minutes": 240, "llm_enabled": True},
    )
    expect(status == 200, "settings normalized back")

    status, exported = http("GET", "/api/v1/admin/export", token)
    expect(status == 200 and exported["format"] == "calure-backup", "JSON export", list(exported or {}))
    status, backups = http("GET", "/api/v1/admin/backups", token)
    expect(status == 200 and any(item["id"] == backup["id"] for item in backups), "backup list")
    status, audit = http("GET", "/api/v1/admin/audit?limit=20", token)
    expect(status == 200 and any(row["action"] == "restored" for row in audit), "audit contains restore")
    status, certificates = http("GET", "/api/v1/admin/certificates", token)
    expect(status == 200 and "items" in certificates, "certificate status endpoint", certificates)
    print(f"  certificates: configured={certificates.get('configured')} items={len(certificates.get('items', []))}")

    print("\n[6] IoT device pairing, settings sync and offline timer events")
    if not SIMULATOR.exists():
        print("  building Lab4 simulator...")
        subprocess.run(["make", "-C", str(LAB4_DIR), "simulator"], check=True)
    suffix = uuid.uuid4().hex[:8]
    status, code = http(
        "POST",
        f"/api/v1/teams/{team_id}/devices/pairing-codes",
        token,
        {"ttl_minutes": 10},
    )
    expect(status == 201 and code.get("code"), "pairing code created", code)
    home = tempfile.mkdtemp(prefix="calure_lab5_iot_")
    env = os.environ.copy()
    env.update(
        {
            "CALURE_IOT_HOME": home,
            "CALURE_SERVER_URL": BASE_URL,
            "CALURE_TLS_INSECURE": "0",
        }
    )
    try:
        output = run_sim(env, "pair", code["code"], "ESP32 Lab5 Timer", f"esp32-lab5-{suffix}")
        expect("Paired successfully" in output, "simulator paired")
        status, devices = http("GET", f"/api/v1/teams/{team_id}/devices", token)
        expect(status == 200 and len(devices) >= 1, "device listed", devices)
        device_id = devices[0]["id"]
        output = run_sim(env, "sync", "pull")
        expect("recommended task" in output, "tasks pulled by simulator")
        status, updated = http(
            "PATCH",
            f"/api/v1/devices/{device_id}",
            token,
            {"settings": {"brightness": 78, "work_minutes": 45, "locale": "en"}},
        )
        expect(status == 200, "device settings updated on server", updated)
        output = run_sim(env, "sync", "pull")
        expect("work_minutes=45" in output and "brightness=78" in output, "settings delivered to device")
        run_sim(env, "select", "1")
        run_sim(env, "net", "off")
        run_sim(env, "timer", "start")
        time.sleep(1.2)
        run_sim(env, "timer", "pause")
        time.sleep(0.4)
        run_sim(env, "timer", "resume")
        time.sleep(1.2)
        output = run_sim(env, "timer", "stop")
        expect("timer_stopped event queued" in output, "offline timer event queued")
        output = run_sim(env, "events")
        expect("pending" in output and "timer_stopped" in output, "journal holds pending events")
        output = run_sim(env, "sync", "push")
        expect("Network error" in output, "offline push rejected by simulated network")
        run_sim(env, "net", "on")
        output = run_sim(env, "sync", "push")
        expect("accepted=5 duplicate=0 rejected=0" in output, "events uploaded after reconnect")
        output = run_sim(env, "events")
        expect("synced" in output and "| pending |" not in output, "journal marked synced")
        status, sessions = http("GET", f"/api/v1/teams/{team_id}/time-sessions", token)
        esp_sessions = [s for s in sessions if s["source"] == "esp32"] if status == 200 else []
        expect(status == 200 and len(esp_sessions) >= 1, "esp32 time session created", esp_sessions)
        session = esp_sessions[0]
        print(f"  esp32 session {session['id']} duration={session['duration_seconds']}s")
        status, events = http("GET", f"/api/v1/devices/{device_id}/events", token)
        expect(status == 200 and len(events) == 5, "five device events stored", len(events))
        status, plan_fact = http("GET", f"/api/v1/teams/{team_id}/analytics/plan-fact", token)
        expect(status == 200 and plan_fact["totals"]["sessions_total"] >= 3, "plan/fact includes ESP32 session", plan_fact["totals"])
    finally:
        shutil.rmtree(home, ignore_errors=True)

    print("\n[7] Personal profile localization round-trip")
    status, profile = http("PATCH", "/api/v1/users/me", token, {"locale": "en"})
    expect(status == 200 and profile["locale"] == "en", "locale switched to en")
    status, profile = http("PATCH", "/api/v1/users/me", token, {"locale": "uk"})
    expect(status == 200 and profile["locale"] == "uk", "locale returned to uk")

    print("\nDeployment E2E RESULT: PASS")
    print(f"  team={team_id}")
    print(f"  plan v{approved['version']} approved, comments tested")
    print(f"  backup={backup['filename']} restored successfully")
    print(f"  device={device_id}, esp32 session duration={session['duration_seconds']}s")
    print(f"  audit entries shown={len(audit)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
