"""Held-out evaluation of Isolation Forest and Hybrid Risk Engine (zero test leakage)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.metrics import average_precision_score, confusion_matrix, roc_auc_score

from app.ml.dataset import build_disjoint_dataset
from app.ml.features import extract_trade_features
from app.ml.predictor import ModelPredictor
from app.services.risk_engine import RiskEngine


def _compute_metrics(y_true: np.ndarray, y_scores: np.ndarray, threshold: float) -> dict[str, Any]:
    y_pred = (y_scores >= threshold).astype(np.int32)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    precision = float(tp / max(tp + fp, 1))
    recall = float(tp / max(tp + fn, 1))
    f1 = float(2 * precision * recall / max(precision + recall, 1e-9))
    fpr = float(fp / max(fp + tn, 1))
    roc_auc = float(roc_auc_score(y_true, y_scores))
    pr_auc = float(average_precision_score(y_true, y_scores))
    return {
        "threshold": threshold,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "false_positive_rate": round(fpr, 4),
        "roc_auc": round(roc_auc, 4),
        "pr_auc": round(pr_auc, 4),
        "confusion_matrix": {"tp": int(tp), "fp": int(fp), "tn": int(tn), "fn": int(fn)},
    }


def evaluate_models(artifacts_dir: Path, seed: int = 42) -> dict[str, Any]:
    """Run independent per-trade evaluation on validation and held-out test splits."""
    predictor = ModelPredictor(artifacts_dir)
    engine = RiskEngine()
    splits = build_disjoint_dataset(total_samples=3000, anomaly_rate=0.06, seed=seed)

    def _eval_split(records: list[dict[str, Any]]) -> dict[str, Any]:
        y_true = np.asarray([int(r["label"]) for r in records], dtype=np.int32)
        ml_scores = []
        hybrid_scores = []
        for rec in records:
            feats = extract_trade_features(rec)
            ml_pred = predictor.predict_one(feats)
            risk = engine.evaluate(feats, ml_pred)
            ml_scores.append(ml_pred.ml_score)
            hybrid_scores.append(risk.hybrid_score)

        ml_arr = np.asarray(ml_scores, dtype=np.float64)
        hyb_arr = np.asarray(hybrid_scores, dtype=np.float64)
        return {
            "sample_count": len(records),
            "anomaly_count": int(np.sum(y_true)),
            "ml_only": _compute_metrics(y_true, ml_arr, predictor.ml_threshold),
            "hybrid_engine": _compute_metrics(y_true, hyb_arr, 60.0),
        }

    report = {
        "model_version": predictor.model_version,
        "validation": _eval_split(splits.val),
        "held_out_test": _eval_split(splits.test),
    }
    report_path = artifacts_dir / "evaluation_report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    artifacts_dir = Path(__file__).resolve().parents[2] / "artifacts"
    report = evaluate_models(artifacts_dir)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
