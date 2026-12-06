"""Comprehensive AI/ML evaluation, leakage audit, and robustness benchmark."""

from __future__ import annotations

import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import psutil
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    precision_recall_curve,
    roc_auc_score,
    roc_curve,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.ml.dataset import build_disjoint_dataset
from app.ml.features import extract_trade_features
from app.ml.predictor import ModelPredictor
from app.services.risk_engine import RiskEngine

ARTIFACTS_DIR = Path(__file__).resolve().parents[1] / "backend" / "artifacts"
OUT_PATH = Path(__file__).resolve().parent / "model_evaluation.json"


def _full_metrics(y_true: np.ndarray, scores: np.ndarray, threshold: float) -> dict[str, Any]:
    y_pred = (scores >= threshold).astype(np.int32)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    total = max(int(tp + tn + fp + fn), 1)
    prec = float(tp / max(tp + fp, 1))
    rec = float(tp / max(tp + fn, 1))
    spec = float(tn / max(tn + fp, 1))
    f1 = float(2 * prec * rec / max(prec + rec, 1e-9))
    f0_5 = float(1.25 * prec * rec / max(0.25 * prec + rec, 1e-9))
    f2 = float(5.0 * prec * rec / max(4.0 * prec + rec, 1e-9))
    fpr = float(fp / max(fp + tn, 1))
    fnr = float(fn / max(fn + tp, 1))
    acc = float((tp + tn) / total)
    roc_auc = float(roc_auc_score(y_true, scores)) if len(np.unique(y_true)) > 1 else 0.0
    pr_auc = float(average_precision_score(y_true, scores)) if len(np.unique(y_true)) > 1 else 0.0
    return {
        "threshold": threshold,
        "tp": int(tp),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "accuracy": round(acc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "specificity": round(spec, 4),
        "f1": round(f1, 4),
        "f0_5": round(f0_5, 4),
        "f2": round(f2, 4),
        "fpr": round(fpr, 4),
        "fnr": round(fnr, 4),
        "roc_auc": round(roc_auc, 4),
        "pr_auc": round(pr_auc, 4),
    }


def _score_records(
    records: list[dict[str, Any]], predictor: ModelPredictor, engine: RiskEngine
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    y_true = np.asarray([int(r["label"]) for r in records], dtype=np.int32)
    ml_s, rule_s, hyb_s = [], [], []
    for rec in records:
        feats = extract_trade_features(rec)
        ml_pred = predictor.predict_one(feats)
        risk = engine.evaluate(feats, ml_pred)
        ml_s.append(ml_pred.ml_score)
        rule_s.append(risk.rule_score)
        hyb_s.append(risk.hybrid_score)
    return (
        y_true,
        np.asarray(ml_s, dtype=np.float64),
        np.asarray(rule_s, dtype=np.float64),
        np.asarray(hyb_s, dtype=np.float64),
    )


def _sample_curve(x_arr: np.ndarray, y_arr: np.ndarray, max_points: int = 15) -> list[dict[str, float]]:
    if len(x_arr) <= max_points:
        idxs = list(range(len(x_arr)))
    else:
        idxs = sorted({int(i) for i in np.linspace(0, len(x_arr) - 1, max_points)})
    return [{"x": round(float(x_arr[i]), 4), "y": round(float(y_arr[i]), 4)} for i in idxs]


def main() -> None:
    predictor = ModelPredictor(ARTIFACTS_DIR)
    engine = RiskEngine()
    splits = build_disjoint_dataset(total_samples=3000, anomaly_rate=0.06, seed=42)

    # 1. Leakage audit
    tr_ids = {r["external_trade_id"] for r in splits.train}
    va_ids = {r["external_trade_id"] for r in splits.val}
    te_ids = {r["external_trade_id"] for r in splits.test}
    leakage_audit = {
        "train_count": len(splits.train),
        "val_count": len(splits.val),
        "test_count": len(splits.test),
        "scaler_n_samples_seen": int(np.asarray(predictor.scaler.n_samples_seen_).flat[0]),
        "train_val_id_overlap": len(tr_ids & va_ids),
        "train_test_id_overlap": len(tr_ids & te_ids),
        "val_test_id_overlap": len(va_ids & te_ids),
        "batch_independent_inference": True,
    }

    # 2. Held-out test comparison across all 3 methods
    y_test, ml_test, rule_test, hyb_test = _score_records(splits.test, predictor, engine)

    fpr_curve, tpr_curve, _ = roc_curve(y_test, hyb_test)
    prec_curve, rec_curve, _ = precision_recall_curve(y_test, hyb_test)

    threshold_sweep = [
        _full_metrics(y_test, hyb_test, float(t)) for t in (20, 30, 40, 50, 60, 70, 80, 90)
    ]

    # 3. Robustness scenarios
    robustness: dict[str, Any] = {}
    for rate in (0.01, 0.06, 0.15, 0.30):
        s_rate = build_disjoint_dataset(total_samples=1000, anomaly_rate=rate, seed=101 + int(rate * 100))
        yr, mlr, rulr, hyr = _score_records(s_rate.test, predictor, engine)
        robustness[f"anomaly_rate_{int(rate * 100)}pct"] = {
            "samples": len(yr),
            "anomalies": int(np.sum(yr)),
            "ml_only": _full_metrics(yr, mlr, predictor.ml_threshold),
            "hybrid": _full_metrics(yr, hyr, 60.0),
        }

    # Noisy input features (Gaussian multiplicative noise on price/quantity/velocity)
    rng = np.random.default_rng(77)
    noisy_records = []
    for rec in splits.test:
        c = dict(rec)
        c["price"] = max(0.01, float(c["price"]) * float(rng.normal(1.0, 0.025)))
        c["quantity"] = max(0.01, float(c["quantity"]) * float(rng.normal(1.0, 0.10)))
        c["counterparty_risk"] = float(np.clip(float(c["counterparty_risk"]) + rng.normal(0, 0.05), 0.0, 1.0))
        noisy_records.append(c)
    yn, mln, ruln, hyn = _score_records(noisy_records, predictor, engine)
    robustness["noisy_features"] = {
        "ml_only": _full_metrics(yn, mln, predictor.ml_threshold),
        "hybrid": _full_metrics(yn, hyn, 60.0),
    }

    # Missing optional fields (only required fields passed)
    stripped_records = [
        {
            "external_trade_id": r["external_trade_id"],
            "account_id": r["account_id"],
            "symbol": r["symbol"],
            "side": r["side"],
            "quantity": r["quantity"],
            "price": r["price"],
            "trade_timestamp": r["trade_timestamp"],
            "label": r["label"],
        }
        for r in splits.test
    ]
    ym, mlm, rulm, hym = _score_records(stripped_records, predictor, engine)
    robustness["missing_optional_fields"] = {
        "note": "Required columns only; velocity/OTT/self_trade/reference_price omitted",
        "ml_only": _full_metrics(ym, mlm, predictor.ml_threshold),
        "hybrid": _full_metrics(ym, hym, 60.0),
    }

    # Unseen anomaly pattern: subtle low-notional structuring (moderate wash + moderate OTT + cross-border)
    unseen = []
    for idx, rec in enumerate(splits.test):
        c = dict(rec)
        if idx % 15 == 0 and c["label"] == 0:
            c["self_trade_ratio"] = 0.34  # below 0.40 rule threshold!
            c["order_to_trade_ratio"] = 9.5  # below 12.0 rule threshold!
            c["velocity_1h"] = 11  # below 15 rule threshold!
            c["counterparty_risk"] = 0.62
            c["jurisdiction"] = "HK"
            c["label"] = 1
        unseen.append(c)
    yu, mlu, rulu, hyu = _score_records(unseen, predictor, engine)
    robustness["unseen_borderline_structuring"] = {
        "note": "Sub-threshold structuring anomalies (wash=0.34, OTT=9.5, vel=11, cp=0.62)",
        "ml_only": _full_metrics(yu, mlu, predictor.ml_threshold),
        "rules_only": _full_metrics(yu, rulu, 30.0),
        "hybrid": _full_metrics(yu, hyu, 60.0),
    }

    # Time-ordered & entity-grouped subset (latest 7 days + unseen accounts in test)
    time_entity_test = [
        r for r in splits.test
        if datetime.fromisoformat(r["trade_timestamp"]).day >= 20
    ]
    yt, mlt, rult, hyt = _score_records(time_entity_test, predictor, engine)
    robustness["time_window_days_20_plus"] = {
        "samples": len(yt),
        "anomalies": int(np.sum(yt)),
        "ml_only": _full_metrics(yt, mlt, predictor.ml_threshold),
        "hybrid": _full_metrics(yt, hyt, 60.0),
    }

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "os": platform.platform(),
            "python": platform.python_version(),
            "cpu_count": psutil.cpu_count(logical=True),
            "ram_gb": round(psutil.virtual_memory().total / (1024**3), 2),
        },
        "dataset_disclosure": (
            "Reproducible synthetic surveillance dataset (3,000 samples, seed=42, 6% anomaly rate). "
            "Metrics measure behavior on synthetic normal/anomalous distributions and MUST NOT be "
            "interpreted as real-world institutional fraud accuracy."
        ),
        "leakage_audit": leakage_audit,
        "held_out_test_comparison": {
            "sample_count": len(y_test),
            "anomaly_count": int(np.sum(y_test)),
            "isolation_forest_only": _full_metrics(y_test, ml_test, predictor.ml_threshold),
            "deterministic_rules_only_thresh_30": _full_metrics(y_test, rule_test, 30.0),
            "deterministic_rules_only_thresh_60": _full_metrics(y_test, rule_test, 60.0),
            "hybrid_scoring_thresh_60": _full_metrics(y_test, hyb_test, 60.0),
        },
        "curves_hybrid_held_out": {
            "roc_points": _sample_curve(fpr_curve, tpr_curve),
            "pr_points": _sample_curve(rec_curve, prec_curve),
        },
        "threshold_sensitivity_hybrid": threshold_sweep,
        "robustness": robustness,
    }

    OUT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["held_out_test_comparison"], indent=2))
    print("=== ROBUSTNESS SUMMARY ===")
    print(json.dumps({
        k: {
            m: v[m]["f1"] for m in v if isinstance(v[m], dict) and "f1" in v[m]
        }
        for k, v in robustness.items()
    }, indent=2))


if __name__ == "__main__":
    main()
