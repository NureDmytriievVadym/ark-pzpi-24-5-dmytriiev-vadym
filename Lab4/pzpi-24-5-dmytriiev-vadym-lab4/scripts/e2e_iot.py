"""End-to-end check: host simulator <-> Calure REST API (Lab 4).

Requires a running server (see Lab 3) and the compiled simulator binary.
Uses only the Python standard library. Prints a PASS/FAIL summary.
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
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIMULATOR = ROOT / "build" / "calure_iot_sim"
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
        with urllib.request.urlopen(request, timeout=15) as response:
            body = response.read().decode("utf-8")
            return response.status, json.loads(body) if body else None
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8")
        try:
            return error.code, json.loads(body)
        except json.JSONDecodeError:
            return error.code, body


def run_sim(env: dict, *args: str, expect_ok: bool = True) -> str:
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
    if expect_ok and completed.returncode != 0:
        raise SystemExit(f"simulator command failed: {args}")
    return output


def main() -> int:
    if not SIMULATOR.exists():
        print("Simulator is not built. Run: make simulator")
        return 2
    print(f"Server: {BASE_URL}")
    suffix = uuid.uuid4().hex[:8]
    email = f"iot-e2e-{suffix}@calure.local"
    status, user = http(
        "POST",
        "/api/v1/auth/register",
        payload={
            "email": email,
            "display_name": "IoT E2E",
            "password": "password123",
            "locale": "uk",
            "timezone": "Europe/Kyiv",
        },
    )
    assert status == 201, (status, user)
    status, login = http(
        "POST", "/api/v1/auth/login", payload={"email": email, "password": "password123"}
    )
    assert status == 200, (status, login)
    token = login["access_token"]

    status, team = http(
        "POST", "/api/v1/teams", token, {"name": f"IoT team {suffix}"}
    )
    assert status == 201, (status, team)
    team_id = team["id"]
    due = (datetime.now(timezone.utc) + timedelta(days=1)).replace(microsecond=0)
    status, task = http(
        "POST",
        f"/api/v1/teams/{team_id}/tasks",
        token,
        {
            "title": "ESP32: інтеграційна перевірка таймера",
            "priority": "critical",
            "status": "in_progress",
            "assignee_id": user["id"],
            "estimate_minutes": 30,
            "due_at": due.isoformat().replace("+00:00", "Z"),
        },
    )
    assert status == 201, (status, task)

    home = tempfile.mkdtemp(prefix="calure_iot_e2e_")
    env = os.environ.copy()
    env.update(
        {
            "CALURE_IOT_HOME": home,
            "CALURE_SERVER_URL": BASE_URL,
            "CALURE_TLS_INSECURE": "0",
        }
    )
    try:
        status, code = http(
            "POST",
            f"/api/v1/teams/{team_id}/devices/pairing-codes",
            token,
            {"ttl_minutes": 10},
        )
        assert status == 201, (status, code)
        output = run_sim(
            env, "pair", code["code"], "ESP32 E2E Timer", f"esp32-e2e-{suffix}"
        )
        assert "Paired successfully" in output
        status, devices = http("GET", f"/api/v1/teams/{team_id}/devices", token)
        assert status == 200 and len(devices) == 1, (status, devices)
        device_id = devices[0]["id"]

        output = run_sim(env, "sync", "pull")
        assert "ESP32: інтеграційна перевірка таймера" in output

        # Local settings validation (client-side smoke check).
        output = run_sim(env, "settings", "set", "brightness", "999")
        assert "Error:" in output
        run_sim(env, "settings", "set", "brightness", "80")
        run_sim(env, "settings", "set", "work_minutes", "50")
        run_sim(env, "settings", "set", "locale", "en")

        # Server pushes settings to the device.
        status, updated = http(
            "PATCH",
            f"/api/v1/devices/{device_id}",
            token,
            {
                "settings": {
                    "brightness": 75,
                    "work_minutes": 45,
                    "break_minutes": 10,
                    "locale": "uk",
                    "timezone": "Europe/Kyiv",
                    "utc_offset_minutes": 120,
                    "sync_interval_seconds": 30,
                    "buzzer": True,
                    "display_timeout_seconds": 60,
                }
            },
        )
        assert status == 200, (status, updated)
        output = run_sim(env, "sync", "pull")
        assert "work_minutes=45" in output and "brightness=75" in output

        output = run_sim(env, "tasks")
        assert "* ESP32: інтеграційна перевірка таймера" in output
        output = run_sim(env, "select", "1")
        assert "Selected task" in output

        run_sim(env, "net", "off")
        run_sim(env, "timer", "start")
        time.sleep(1.2)
        run_sim(env, "timer", "pause")
        time.sleep(0.5)
        run_sim(env, "timer", "resume")
        time.sleep(1.2)
        output = run_sim(env, "timer", "stop")
        assert "timer_stopped event queued" in output
        output = run_sim(env, "events")
        assert "pending" in output and "timer_stopped" in output
        output = run_sim(env, "sync", "push")
        assert "Network error" in output and "pending=5" in output

        run_sim(env, "net", "on")
        output = run_sim(env, "sync", "push")
        assert "accepted=5 duplicate=0 rejected=0" in output
        output = run_sim(env, "events")
        assert "synced" in output and "| pending |" not in output and "0 pending" in output
        output = run_sim(env, "sync", "pull")
        assert "work_minutes=45" in output

        status, sessions = http(
            "GET", f"/api/v1/teams/{team_id}/time-sessions", token
        )
        assert status == 200 and len(sessions) == 1, (status, sessions)
        session = sessions[0]
        assert session["source"] == "esp32", session
        assert 1 <= session["duration_seconds"] <= 10, session
        status, events = http("GET", f"/api/v1/devices/{device_id}/events", token)
        assert status == 200 and len(events) == 5, (status, events)
        status, plan_fact = http(
            "GET", f"/api/v1/teams/{team_id}/analytics/plan-fact", token
        )
        assert status == 200 and plan_fact["totals"]["sessions_total"] == 1

        print("\nE2E IoT RESULT: PASS")
        print(f"  device={device_id}")
        print(f"  session={session['id']} source={session['source']} duration={session['duration_seconds']}s")
        print(f"  events={len(events)} accepted, plan_fact.sessions_total=1")
        return 0
    finally:
        shutil.rmtree(home, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
