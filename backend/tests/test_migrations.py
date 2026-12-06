"""Alembic migration up/down verification tests."""

from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import inspect

from alembic import command
from app.core.config import get_settings
from app.db.session import build_engine


def test_alembic_upgrade_downgrade_roundtrip(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path = tmp_path / "migration_test.db"
    db_url = f"sqlite:///{db_path}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    get_settings.cache_clear()

    cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    command.upgrade(cfg, "head")

    engine = build_engine(db_url)
    tables = set(inspect(engine).get_table_names())
    assert {"users", "transactions", "investigations", "audit_logs"}.issubset(tables)

    command.downgrade(cfg, "base")
    tables_after_down = set(inspect(engine).get_table_names())
    assert "transactions" not in tables_after_down
    assert "investigations" not in tables_after_down

    command.upgrade(cfg, "head")
    tables_after_reup = set(inspect(engine).get_table_names())
    assert {"users", "transactions", "investigations", "audit_logs"}.issubset(tables_after_reup)

    engine.dispose()
    get_settings.cache_clear()
