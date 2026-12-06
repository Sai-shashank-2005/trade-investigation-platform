"""Validation-only ablation comparing hybrid risk scoring policies (fast batch eval, no test leakage)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Callable

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.ml.dataset import build_disjoint_dataset
from app.ml.features import HIGH_RISK_JURISDICTIONS, TradeFeatures, extract_trade_features
from app.ml.predictor import MLPrediction, ModelPredictor
from app.services.risk_engine import RiskEngine

ARTIFACTS_DIR = Path(__file__).resolve().parents[1] / "backend" / "artifacts"


def _policy_a_existing(features: TradeFeatures, ml_pred: MLPrediction, rule_score: float, rules: list[Any], ml_thresh: float) -> float:
    ctx = 1.0
    if features.asset_class == "CRYPTO" and not rules:
        ctx = 0.90
    elif features.jurisdiction in HIGH_RISK_JURISDICTIONS and len(rules) >= 2:
        ctx = 1.10
    blended = (0.55 * ml_pred.ml_score + 0.45 * rule_score) * ctx
    if any(r.severity == "CRITICAL" for r in rules) or len(rules) >= 3:
        blended = max(blended, 75.0)
    elif len(rules) >= 2:
        blended = max(blended, 62.0)
    return round(min(100.0, max(0.0, blended)), 2)


def _policy_b_pure_ml(features: TradeFeatures, ml_pred: MLPrediction, rule_score: float, rules: list[Any], ml_thresh: float) -> float:
    return round(min(100.0, max(0.0, ml_pred.ml_score)), 2)


def _policy_c_rule_priority(features: TradeFeatures, ml_pred: MLPrediction, rule_score: float, rules: list[Any], ml_thresh: float) -> float:
    blended = 0.55 * ml_pred.ml_score + 0.45 * rule_score
    if any(r.severity == "CRITICAL" for r in rules) or len(rules) >= 3:
        blended = max(blended, 75.0)
    elif len(rules) >= 2:
        blended = max(blended, 62.0)
    elif rules:
        blended = max(blended, rule_score)
    else:
        blended = ml_pred.ml_score if ml_pred.ml_score >= 70.0 else blended
    return round(min(100.0, max(0.0, blended)), 2)


def _policy_d3_calibrated_hybrid(features: TradeFeatures, ml_pred: MLPrediction, rule_score: float, rules: list[Any], ml_thresh: float) -> float:
    """Calibrated hybrid: synergistic blend + ML detection preservation aligned to ml_thresh."""
    ctx = 1.0
    if features.asset_class == "CRYPTO" and not rules:
        ctx = 0.92 if ml_pred.ml_score >= ml_thresh else 0.90
    elif features.jurisdiction in HIGH_RISK_JURISDICTIONS and len(rules) >= 2:
        ctx = 1.10

    weighted = (0.55 * ml_pred.ml_score + 0.45 * rule_score) * ctx
    if any(r.severity == "CRITICAL" for r in rules) or len(rules) >= 3:
        weighted = max(weighted, 75.0)
    elif len(rules) >= 2:
        weighted = max(weighted, 62.0)

    # Preserve calibrated ML detections (whether 0 rules or 1 weak rule fired):
    # Enforce anomaly decision iff (weighted >= 60.0) or (ml_score * ml_ctx >= ml_thresh)
    ml_floor = 0.0
    effective_ml = ml_pred.ml_score * (0.95 if (features.asset_class == "CRYPTO" and not rules) else 1.0)
    if effective_ml >= ml_thresh:
        # Map [ml_thresh, 100] smoothly into [60.0, 100.0] while never lowering weighted
        ml_floor = max(60.0, effective_ml - max(0.0, ml_thresh - 60.0) * 0.5)
        if rule_score > 0.0:
            ml_floor = max(ml_floor, min(100.0, effective_ml + 0.15 * rule_score))

    return round(min(100.0, max(0.0, max(weighted, ml_floor))), 2)


def _policy_d4_strong_ml_hybrid(features: TradeFeatures, ml_pred: MLPrediction, rule_score: float, rules: list[Any], ml_thresh: float) -> float:
    """Preserve strong ML anomalies (effective_ml >= 65.0) & boost dual ML+rule signals."""
    ctx = 1.0
    if features.asset_class == "CRYPTO" and not rules:
        ctx = 0.93 if ml_pred.ml_score >= ml_thresh else 0.90
    elif features.jurisdiction in HIGH_RISK_JURISDICTIONS and len(rules) >= 2:
        ctx = 1.10

    weighted = (0.55 * ml_pred.ml_score + 0.45 * rule_score) * ctx
    if any(r.severity == "CRITICAL" for r in rules) or len(rules) >= 3:
        weighted = max(weighted, 75.0)
    elif len(rules) >= 2:
        weighted = max(weighted, 62.0)

    effective_ml = ml_pred.ml_score * (0.95 if (features.asset_class == "CRYPTO" and not rules) else 1.0)
    ml_floor = effective_ml if effective_ml >= 65.0 else 0.0
    return round(min(100.0, max(0.0, max(weighted, ml_floor))), 2)


def _metrics(y_true: np.ndarray, scores: np.ndarray, threshold: float) -> dict[str, Any]:
    y_pred = (scores >= threshold).astype(np.int32)
    tp = int(np.sum((y_pred == 1) & (y_true == 1)))
    fp = int(np.sum((y_pred == 1) & (y_true == 0)))
    tn = int(np.sum((y_pred == 0) & (y_true == 0)))
    fn = int(np.sum((y_pred == 0) & (y_true == 1)))
    prec = tp / max(tp + fp, 1)
    rec = tp / max(tp + fn, 1)
    f1 = 2 * prec * rec / max(prec + rec, 1e-9)
    fpr = fp / max(fp + tn, 1)
    fnr = fn / max(fn + tp, 1)
    return {
        "threshold": threshold,
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
        "fpr": round(fpr, 4),
        "fnr": round(fnr, 4),
        "roc_auc": round(float(roc_auc_score(y_true, scores)), 4),
        "pr_auc": round(float(average_precision_score(y_true, scores)), 4),
    }


def _eval_policy_on_records(
    records: list[dict[str, Any]],
    predictor: ModelPredictor,
    engine: RiskEngine,
    policies: dict[str, tuple[Callable[..., float], float]],
) -> dict[str, Any]:
    y_true = np.asarray([int(r["label"]) for r in records], dtype=np.int32)
    feats_list = [extract_trade_features(r) for r in records]
    ml_preds = predictor.predict_batch_independent(feats_list)
    olds = [engine.evaluate(f, m) for f, m in zip(feats_list, ml_preds)]

    class _R:
        def __init__(self, severity: str):
            self.severity = severity

    out: dict[str, Any] = {}
    for pname, (fn, thresh) in policies.items():
        scores = []
        for f, m, o in zip(feats_list, ml_preds, olds):
            rules = [_R(r["severity"]) for r in o.explanations["triggered_rules"]]
            scores.append(fn(f, m, o.rule_score, rules, predictor.ml_threshold))
        out[pname] = _metrics(y_true, np.asarray(scores, dtype=np.float64), thresh)
    return out


def _make_val_structuring(val_records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for idx, rec in enumerate(val_records):
        c = dict(rec)
        if idx % 15 == 0 and c["label"] == 0:
            c["self_trade_ratio"] = 0.34
            c["order_to_trade_ratio"] = 9.5
            c["velocity_1h"] = 11
            c["counterparty_risk"] = 0.62
            c["jurisdiction"] = "HK"
            c["label"] = 1
        out.append(c)
    return out


def main() -> None:
    predictor = ModelPredictor(ARTIFACTS_DIR)
    engine = RiskEngine()
    policies = {
        "A_existing": (_policy_a_existing, 60.0),
        "B_pure_ml": (_policy_b_pure_ml, predictor.ml_threshold),
        "C_rule_priority": (_policy_c_rule_priority, 60.0),
        "D3_calibrated_hybrid": (_policy_d3_calibrated_hybrid, 60.0),
        "D4_strong_ml_hybrid": (_policy_d4_strong_ml_hybrid, 60.0),
    }

    val_only = build_disjoint_dataset(total_samples=3000, anomaly_rate=0.06, seed=42).val
    val_struct = _make_val_structuring(val_only)
    val_multi = []
    for s in (101, 202, 303):
        val_multi.extend(build_disjoint_dataset(total_samples=1500, anomaly_rate=0.06, seed=s).val)
    val_high_anom = build_disjoint_dataset(total_samples=1500, anomaly_rate=0.20, seed=404).val
    val_low_anom = build_disjoint_dataset(total_samples=3000, anomaly_rate=0.01, seed=505).val

    datasets = {
        "val_seed42": val_only,
        "val_subthreshold_structuring": val_struct,
        "val_multiseed_combined": val_multi,
        "val_low_anomaly_1pct": val_low_anom,
        "val_high_anomaly_20pct": val_high_anom,
    }

    results = {dname: _eval_policy_on_records(recs, predictor, engine, policies) for dname, recs in datasets.items()}
    out_path = Path(__file__).resolve().parent / "scoring_policy_validation.json"
    out_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"Saved validation ablation to {out_path}")


if __name__ == "__main__":
    main()
