"""Scale benchmark comparing get_analytics_overview at 100..50,000 rows."""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import tempfile
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import psutil
from alembic.config import Config
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from alembic import command
from app.core.config import get_settings
from app.db.session import build_engine
from app.services.analytics_service import get_analytics_overview
from sqlalchemy.orm import Session, sessionmaker

ROW_COUNTS = [100, 1_000, 10_000, 25_000, 50_000]
OUT_PATH = Path(__file__).resolve().parent / "analytics_optimization.json"


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, max(0, int(round((pct / 100.0) * (len(sorted_vals) - 1)))))
    return sorted_vals[idx]


def _seed_rows(conn, start_idx: int, end_idx: int, has_rule_table: bool) -> None:
    base_dt = datetime(2026, 1, 1, 0, 0, tzinfo=UTC)
    rule_codes = [
        ("RULE_WASH_TRADE", "CRITICAL", 44.0),
        ("RULE_SPOOFING_OTT", "HIGH", 32.0),
        ("RULE_EXTREME_NOTIONAL", "HIGH", 36.0),
        ("RULE_PRICE_DEVIATION", "HIGH", 30.0),
        ("RULE_HIGH_RISK_COUNTERPARTY", "HIGH", 28.0),
        ("RULE_VELOCITY_BURST", "HIGH", 26.0),
    ]
    rows = []
    rule_counts: dict[str, int] = {}
    for i in range(start_idx, end_idx):
        is_anom = (i % 10 == 0)
        if is_anom:
            r1 = rule_codes[i % len(rule_codes)]
            r2 = rule_codes[(i + 1) % len(rule_codes)]
            rules = [
                {"code": r1[0], "severity": r1[1], "weight": r1[2], "message": r1[0]},
                {"code": r2[0], "severity": r2[1], "weight": r2[2], "message": r2[0]},
            ]
            rule_score = min(100.0, r1[2] + r2[2])
            hybrid = min(100.0, max(75.0, rule_score))
            risk_level = "CRITICAL" if hybrid >= 85.0 else "HIGH"
            rule_counts[r1[0]] = rule_counts.get(r1[0], 0) + 1
            rule_counts[r2[0]] = rule_counts.get(r2[0], 0) + 1
        else:
            rules = []
            rule_score = 0.0
            hybrid = 18.5
            risk_level = "LOW"

        ts_str = (base_dt + timedelta(seconds=i * 30)).isoformat()
        exp_json = json.dumps({
            "summary": f"{risk_level} risk",
            "top_reasons": [r["message"] for r in rules] or ["Normal baseline"],
            "triggered_rules": rules,
            "feature_contributions": [
                {"feature": "log_notional", "label": "Trade notional size", "value": 9.8, "zscore": 0.4},
                {"feature": "velocity_1h", "label": "1-hour account trade velocity", "value": 3.0, "zscore": 0.1},
            ],
            "context_multiplier": 1.0,
        })
        feat_json = json.dumps({"log_notional": 9.8, "velocity_1h": 3.0})
        rows.append({
            "external_trade_id": f"BENCH-{i:06d}",
            "account_id": f"ACC-{i % 200}",
            "symbol": "AAPL",
            "asset_class": "EQUITY",
            "side": "BUY",
            "quantity": 100.0,
            "price": 225.0,
            "reference_price": 225.0,
            "notional_value": 22500.0,
            "counterparty": "CP-01",
            "jurisdiction": "US",
            "trade_timestamp": ts_str,
            "velocity_1h": 3.0,
            "order_to_trade_ratio": 1.2,
            "counterparty_risk": 0.12,
            "self_trade_ratio": 0.0,
            "ml_score": 18.5,
            "rule_score": rule_score,
            "hybrid_score": hybrid,
            "risk_level": risk_level,
            "is_anomaly": 1 if is_anom else 0,
            "model_version": "iforest-v1.0.0",
            "explanations_json": exp_json,
            "features_json": feat_json,
            "source": "csv",
            "ingested_by_id": None,
            "created_at": ts_str,
        })

    conn.execute(
        text(
            """
            INSERT INTO transactions (
                external_trade_id, account_id, symbol, asset_class, side,
                quantity, price, reference_price, notional_value, counterparty,
                jurisdiction, trade_timestamp, velocity_1h, order_to_trade_ratio,
                counterparty_risk, self_trade_ratio, ml_score, rule_score,
                hybrid_score, risk_level, is_anomaly, model_version,
                explanations_json, features_json, source, ingested_by_id, created_at
            ) VALUES (
                :external_trade_id, :account_id, :symbol, :asset_class, :side,
                :quantity, :price, :reference_price, :notional_value, :counterparty,
                :jurisdiction, :trade_timestamp, :velocity_1h, :order_to_trade_ratio,
                :counterparty_risk, :self_trade_ratio, :ml_score, :rule_score,
                :hybrid_score, :risk_level, :is_anomaly, :model_version,
                :explanations_json, :features_json, :source, :ingested_by_id, :created_at
            )
            """
        ),
        rows,
    )
    if has_rule_table and rule_counts:
        for code, delta in rule_counts.items():
            conn.execute(
                text(
                    "INSERT INTO rule_trigger_counts (rule_code, trigger_count) "
                    "VALUES (:code, :delta) "
                    "ON CONFLICT (rule_code) DO UPDATE SET "
                    "trigger_count = rule_trigger_counts.trigger_count + excluded.trigger_count"
                ),
                {"code": code, "delta": delta},
            )


def run_benchmark(label: str) -> dict[str, Any]:
    proc = psutil.Process(os.getpid())
    with tempfile.TemporaryDirectory() as tmp:
        db_file = Path(tmp) / "analytics_bench.db"
        db_url = f"sqlite:///{db_file}"
        os.environ["DATABASE_URL"] = db_url
        get_settings.cache_clear()

        alembic_cfg = Config(str(Path(__file__).resolve().parents[1] / "backend" / "alembic.ini"))
        command.upgrade(alembic_cfg, "head")
        engine = build_engine(db_url)
        LocalSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, class_=Session)

        with engine.connect() as conn:
            has_rule_table = bool(
                conn.execute(
                    text("SELECT name FROM sqlite_master WHERE type='table' AND name='rule_trigger_counts'")
                ).scalar()
            )

        results_by_size: dict[str, Any] = {}
        current_rows = 0
        for target_rows in ROW_COUNTS:
            with engine.begin() as conn:
                while current_rows < target_rows:
                    batch_end = min(target_rows, current_rows + 5_000)
                    _seed_rows(conn, current_rows, batch_end, has_rule_table)
                    current_rows = batch_end

            # Warmup 3 calls
            for _ in range(3):
                with LocalSession() as db:
                    get_analytics_overview(db)

            latencies_ms: list[float] = []
            last_payload: dict[str, Any] = {}
            cpu_before = proc.cpu_times()
            t_wall_start = time.perf_counter()
            iters = 40
            for _ in range(iters):
                with LocalSession() as db:
                    t0 = time.perf_counter()
                    last_payload = get_analytics_overview(db)
                    latencies_ms.append((time.perf_counter() - t0) * 1000.0)
            t_wall = time.perf_counter() - t_wall_start
            cpu_after = proc.cpu_times()
            cpu_pct = ((cpu_after.user - cpu_before.user) + (cpu_after.system - cpu_before.system)) / max(t_wall, 1e-6) * 100.0
            rss_mb = proc.memory_info().rss / (1024 * 1024)

            lat_sorted = sorted(latencies_ms)
            results_by_size[str(target_rows)] = {
                "rows": target_rows,
                "iterations": iters,
                "p50_ms": round(statistics.median(lat_sorted), 3),
                "p95_ms": round(_percentile(lat_sorted, 95), 3),
                "p99_ms": round(_percentile(lat_sorted, 99), 3),
                "mean_ms": round(statistics.mean(lat_sorted), 3),
                "cpu_pct_single_core": round(cpu_pct, 1),
                "rss_mb": round(rss_mb, 2),
                "total_transactions": last_payload["total_transactions"],
                "anomaly_count": last_payload["anomaly_count"],
                "top_triggered_rules": last_payload["top_triggered_rules"][:3],
            }

        engine.dispose()
        get_settings.cache_clear()

    existing = json.loads(OUT_PATH.read_text(encoding="utf-8")) if OUT_PATH.exists() else {}
    existing[label] = results_by_size
    OUT_PATH.write_text(json.dumps(existing, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({label: results_by_size}, indent=2))
    return results_by_size


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--label", required=True)
    args = parser.parse_args()
    run_benchmark(args.label)
