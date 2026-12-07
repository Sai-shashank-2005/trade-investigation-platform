"""Dashboard KPI and risk analytics aggregation service."""

from __future__ import annotations

import json
from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path
from typing import Any

from sqlalchemy import asc, case, desc, func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.investigation import Investigation
from app.models.rule_trigger_count import RuleTriggerCount
from app.models.transaction import Transaction


@lru_cache(maxsize=16)
def _load_json_cached(path_str: str, mtime_ns: int) -> dict[str, Any]:
    del mtime_ns  # Used strictly to invalidate cache when artifact changes on disk
    return json.loads(Path(path_str).read_text(encoding="utf-8"))


def _load_json_if_exists(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    stat = path.stat()
    return _load_json_cached(str(path), stat.st_mtime_ns)


def get_analytics_overview(db: Session) -> dict[str, Any]:
    """Compute operational surveillance overview KPIs using single-pass & summary tables."""
    agg_rows: Sequence[Any] = db.execute(
        select(
            Transaction.risk_level,
            func.count(Transaction.id),
            func.coalesce(func.sum(case((Transaction.is_anomaly.is_(True), 1), else_=0)), 0),
            func.coalesce(func.sum(Transaction.hybrid_score), 0.0),
        )
        .where(Transaction.is_simulated.is_(False))
        .group_by(Transaction.risk_level)
    ).all()

    counts_by_level = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}
    total_txns = 0
    anomaly_count = 0
    total_score = 0.0
    for level, cnt, anom_cnt, score_sum in agg_rows:
        lvl_cnt = int(cnt or 0)
        total_txns += lvl_cnt
        anomaly_count += int(anom_cnt or 0)
        total_score += float(score_sum or 0.0)
        if level in counts_by_level:
            counts_by_level[level] = lvl_cnt

    avg_score = (total_score / total_txns) if total_txns > 0 else 0.0

    open_inv = int(
        db.scalar(
            select(func.count(Investigation.id))
            .join(Transaction, Investigation.transaction_id == Transaction.id)
            .where(
                Transaction.is_simulated.is_(False),
                Investigation.status.in_(["open", "in_review", "escalated"]),
            )
        )
        or 0
    )

    top_rule_rows = db.execute(
        select(RuleTriggerCount.rule_code, RuleTriggerCount.trigger_count)
        .where(RuleTriggerCount.trigger_count > 0)
        .order_by(desc(RuleTriggerCount.trigger_count), asc(RuleTriggerCount.rule_code))
        .limit(6)
    ).all()

    artifacts_dir = Path(get_settings().model_artifacts_dir)
    model_meta = _load_json_if_exists(artifacts_dir / "model_metadata.json")
    eval_summary = _load_json_if_exists(artifacts_dir / "evaluation_report.json")

    return {
        "total_transactions": total_txns,
        "anomaly_count": anomaly_count,
        "anomaly_rate": round(anomaly_count / total_txns, 4) if total_txns > 0 else 0.0,
        "avg_hybrid_score": round(avg_score, 2),
        "open_investigations": open_inv,
        "risk_distribution": [
            {"risk_level": lvl, "count": counts_by_level[lvl]}
            for lvl in ("LOW", "MEDIUM", "HIGH", "CRITICAL")
        ],
        "top_triggered_rules": [
            {"code": str(code), "count": int(cnt)} for code, cnt in top_rule_rows
        ],
        "model_metadata": model_meta,
        "evaluation_summary": eval_summary,
    }
