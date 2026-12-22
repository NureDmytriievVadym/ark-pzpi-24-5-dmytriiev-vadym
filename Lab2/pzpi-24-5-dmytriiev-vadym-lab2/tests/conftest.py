"""Pytest configuration and database fixtures."""

from __future__ import annotations

import os
from collections.abc import Generator

import pytest

os.environ.setdefault(
    "CALURE_DATABASE_URL",
    "postgresql+psycopg://calure_test:calure_test@localhost/calure_test",
)
os.environ.setdefault("CALURE_SECRET_KEY", "test-secret-key-at-least-32-bytes-long")

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def prepare_database() -> Generator[None, None, None]:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)
