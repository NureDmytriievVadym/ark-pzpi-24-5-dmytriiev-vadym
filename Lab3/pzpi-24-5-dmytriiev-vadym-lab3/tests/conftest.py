"""Pytest configuration and database fixtures for Lab 3."""

from __future__ import annotations

import os
import shutil
from collections.abc import Generator
from pathlib import Path

import pytest

os.environ.setdefault(
    "CALURE_DATABASE_URL",
    "postgresql+psycopg://calure_test:calure_test@localhost/calure_test",
)
os.environ.setdefault("CALURE_SECRET_KEY", "test-secret-key-at-least-32-bytes-long")
os.environ.setdefault("CALURE_BACKUP_DIR", "/tmp/calure_lab3_backups")

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def prepare_database() -> Generator[None, None, None]:
    backup_dir = Path("/tmp/calure_lab3_backups")
    shutil.rmtree(backup_dir, ignore_errors=True)
    backup_dir.mkdir(parents=True, exist_ok=True)
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    shutil.rmtree(backup_dir, ignore_errors=True)


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)
