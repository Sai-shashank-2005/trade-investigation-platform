"""Application settings via Pydantic BaseSettings."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

INSECURE_DEFAULT_SECRETS = frozenset(
    {
        "dev-insecure-local-key-change-before-prod",
        "change-me-in-production-dev-only-key",
        "trade-sentinel-local-compose-secret-key-change-me",
    }
)


class Settings(BaseSettings):
    """Runtime settings for Trade Sentinel AI."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Trade Sentinel AI"
    app_version: str = "0.1.0"
    app_env: str = "development"
    log_level: str = "INFO"

    database_url: str = "sqlite:///./sentinel.db"
    jwt_secret_key: str = "dev-insecure-local-key-change-before-prod"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480

    cors_origins: str = "http://localhost:6680,http://127.0.0.1:6680"
    model_artifacts_dir: str = str(Path(__file__).resolve().parents[2] / "artifacts")

    max_csv_upload_bytes: int = 5 * 1024 * 1024  # 5 MB
    max_csv_rows: int = 5000

    login_rate_limit_enabled: bool = True
    login_rate_limit_window_seconds: int = 60
    login_rate_limit_ip_max_attempts: int = 20
    login_rate_limit_username_max_attempts: int = 10
    trust_proxy_headers: bool = False

    seed_default_users: bool = True
    bootstrap_admin_password: str = "SentinelAdmin!2026"
    bootstrap_analyst_password: str = "SentinelAnalyst!2026"
    bootstrap_viewer_password: str = "SentinelViewer!2026"

    @model_validator(mode="after")
    def validate_production_secrets(self) -> Settings:
        if self.app_env.strip().lower() == "production":
            if self.jwt_secret_key in INSECURE_DEFAULT_SECRETS or len(self.jwt_secret_key) < 32:
                raise ValueError(
                    "APP_ENV=production requires a strong JWT_SECRET_KEY (>= 32 chars)"
                )
            if self.seed_default_users and (
                self.bootstrap_admin_password == "SentinelAdmin!2026"
                or self.bootstrap_analyst_password == "SentinelAnalyst!2026"
                or self.bootstrap_viewer_password == "SentinelViewer!2026"
            ):
                raise ValueError(
                    "APP_ENV=production cannot use default bootstrap passwords when seeding"
                )
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        raw = self.cors_origins.strip()
        if raw.startswith("["):
            parsed = json.loads(raw)
            return [str(item).strip() for item in parsed if str(item).strip()]
        return [item.strip() for item in raw.split(",") if item.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
