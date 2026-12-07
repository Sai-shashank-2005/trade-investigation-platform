"""Alembic migration up/down verification tests."""

import json
from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import inspect, text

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
    insp = inspect(engine)
    tables = set(insp.get_table_names())
    assert {
        "users",
        "transactions",
        "investigations",
        "audit_logs",
        "rule_trigger_counts",
        "user_onboarding_states",
    }.issubset(tables)
    tx_indexes = {idx["name"] for idx in insp.get_indexes("transactions")}
    assert "ix_transactions_analytics_cover" in tx_indexes
    assert "ix_transactions_analytics_prod_cover" in tx_indexes

    command.downgrade(cfg, "base")
    tables_after_down = set(inspect(engine).get_table_names())
    assert "transactions" not in tables_after_down
    assert "investigations" not in tables_after_down
    assert "rule_trigger_counts" not in tables_after_down
    assert "user_onboarding_states" not in tables_after_down

    command.upgrade(cfg, "head")
    tables_after_reup = set(inspect(engine).get_table_names())
    assert {
        "users",
        "transactions",
        "investigations",
        "audit_logs",
        "rule_trigger_counts",
        "user_onboarding_states",
    }.issubset(tables_after_reup)

    engine.dispose()
    get_settings.cache_clear()


def test_alembic_0002_backfills_existing_rule_trigger_counts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path = tmp_path / "backfill_test.db"
    db_url = f"sqlite:///{db_path}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    get_settings.cache_clear()

    cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    command.upgrade(cfg, "0001_initial_schema")

    engine = build_engine(db_url)
    with engine.begin() as conn:
        exp = json.dumps(
            {
                "triggered_rules": [
                    {"code": "RULE_WASH_TRADE", "severity": "CRITICAL", "weight": 44.0},
                    {"code": "RULE_SPOOFING_OTT", "severity": "HIGH", "weight": 32.0},
                ]
            }
        )
        conn.execute(
            text(
                "INSERT INTO transactions (external_trade_id, account_id, symbol, asset_class, "
                "side, quantity, price, reference_price, notional_value, counterparty, "
                "jurisdiction, trade_timestamp, velocity_1h, order_to_trade_ratio, "
                "counterparty_risk, self_trade_ratio, ml_score, rule_score, hybrid_score, "
                "risk_level, is_anomaly, model_version, explanations_json, features_json, "
                "source, created_at) VALUES ("
                "'MIG-1', 'ACC-1', 'AAPL', 'EQUITY', 'BUY', 10, 225, 225, 2250, 'CP-1', 'US', "
                "'2026-01-01T00:00:00Z', 20, 15, 0.8, 0.6, 80, 76, 85, 'CRITICAL', 1, "
                "'iforest-v1.0.0', :exp, '{}', 'live', '2026-01-01T00:00:00Z')"
            ),
            {"exp": exp},
        )

    command.upgrade(cfg, "head")
    with engine.connect() as conn:
        rows = dict(
            conn.execute(text("SELECT rule_code, trigger_count FROM rule_trigger_counts")).all()
        )
    assert rows == {"RULE_WASH_TRADE": 1, "RULE_SPOOFING_OTT": 1}
    engine.dispose()
    get_settings.cache_clear()
