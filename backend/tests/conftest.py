"""Shared pytest fixtures with isolated per-test SQLite WAL DB and migrated schema."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from alembic import command
from app.core.config import get_settings
from app.core.rate_limit import login_rate_limiter
from app.db.session import build_engine, get_db
from app.main import create_app
from app.services.auth_service import seed_bootstrap_users


@pytest.fixture()
def test_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[TestClient, None, None]:
    db_file = tmp_path / "test_sentinel.db"
    db_url = f"sqlite:///{db_file}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("JWT_SECRET_KEY", "pytest-deterministic-jwt-secret-key")
    monkeypatch.setenv("SEED_DEFAULT_USERS", "true")
    get_settings.cache_clear()
    login_rate_limiter.reset()

    alembic_cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    command.upgrade(alembic_cfg, "head")

    engine = build_engine(db_url)
    TestingSessionLocal = sessionmaker(
        bind=engine, autoflush=False, autocommit=False, class_=Session
    )

    with TestingSessionLocal() as db:
        seed_bootstrap_users(db)

    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        yield client

    engine.dispose()
    login_rate_limiter.reset()
    get_settings.cache_clear()


def login_token(client: TestClient, username: str, password: str) -> str:
    resp = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]
