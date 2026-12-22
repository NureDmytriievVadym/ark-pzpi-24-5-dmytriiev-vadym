"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    """Runtime settings for the Calure API."""

    app_name: str = "Calure API"
    api_prefix: str = "/api/v1"
    database_url: str = os.getenv(
        "CALURE_DATABASE_URL",
        "postgresql+psycopg://calure_demo:calure_demo@localhost:5432/calure_demo",
    )
    jwt_secret: str = os.getenv("CALURE_SECRET_KEY", "calure-development-secret-change-me-32bytes")
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = int(os.getenv("CALURE_TOKEN_MINUTES", "1440"))
    password_iterations: int = int(os.getenv("CALURE_PASSWORD_ITERATIONS", "210000"))
    backup_dir: str = os.getenv("CALURE_BACKUP_DIR", "backups")
    tls_cert_path: str = os.getenv("CALURE_TLS_CERT_PATH", "")
    cors_origins: tuple[str, ...] = tuple(
        item.strip()
        for item in os.getenv(
            "CALURE_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if item.strip()
    )


settings = Settings()
