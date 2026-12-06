"""Dashboard KPI and risk analytics aggregation service."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.investigation import Investigation
from app.models.transaction import Transaction


def _load_json_if_exists(path: Path) -> dict[str, Any]:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def get_analytics_overview(db: Session) -> dict[str, Any]:
    """Compute operational surveillance overview KPIs and model telemetry."""
    total_txns = int(db.scalar(select(func.count(Transaction.id))) or 0)
    anomaly_count = int(
        db.scalar(select(func.count(Transaction.id)).where(Transaction.is_anomaly.is_(True))) or 0
    )
    avg_score = float(db.scalar(select(func.avg(Transaction.hybrid_score))) or 0.0)
    open_inv = int(
        db.scalar(
            select(func.count(Investigation.id)).where(
                Investigation.status.in_(["open", "in_review", "escalated"])
            )
        )
        or 0
    )

    counts_by_level = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}
    rows = db.execute(
        select(Transaction.risk_level, func.count(Transaction.id)).group_by(Transaction.risk_level)
    ).all()
    for level, cnt in rows:
        if level in counts_by_level:
            counts_by_level[level] = int(cnt)

    rule_counter: Counter[str] = Counter()
    recent_explanations = db.scalars(
        select(Transaction.explanations_json).where(Transaction.rule_score > 0).limit(500)
    ).all()
    for exp in recent_explanations:
        for rule in exp.get("triggered_rules", []):
            code = rule.get("code")
            if code:
                rule_counter[str(code)] += 1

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
            {"code": code, "count": cnt} for code, cnt in rule_counter.most_common(6)
        ],
        "model_metadata": model_meta,
        "evaluation_summary": eval_summary,
    }
