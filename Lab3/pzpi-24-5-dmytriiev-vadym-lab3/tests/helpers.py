"""Test helpers for registering users and creating teams."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient


def register_and_login(client: TestClient, email: str | None = None) -> tuple[dict, str]:
    email = email or f"user-{uuid.uuid4()}@example.com"
    password = "password123"
    register = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "display_name": "Test User",
            "password": password,
            "locale": "uk",
            "timezone": "Europe/Kyiv",
        },
    )
    assert register.status_code == 201, register.text
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    return register.json(), {"Authorization": f"Bearer {token}"}


def create_team(client: TestClient, headers: dict, name: str = "Team") -> str:
    response = client.post("/api/v1/teams", headers=headers, json={"name": name})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def make_superuser(user_id: str) -> None:
    """Promote a registered user to system administrator in the test database."""
    import uuid

    from app.database import SessionLocal
    from app.models import User

    with SessionLocal() as db:
        user = db.get(User, uuid.UUID(user_id))
        assert user is not None
        user.is_superuser = True
        db.commit()
