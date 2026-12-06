"""Offline Isolation Forest training and calibration artifact builder."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from app.ml.dataset import build_disjoint_dataset
from app.ml.features import FEATURE_NAMES, extract_trade_features

MODEL_VERSION = "iforest-v1.0.0"


def _records_to_matrix(records: list[dict[str, Any]]) -> np.ndarray:
    rows = [extract_trade_features(rec).vector for rec in records]
    return np.asarray(rows, dtype=np.float64)


def train_and_persist(
    artifacts_dir: Path,
    total_samples: int = 3000,
    anomaly_rate: float = 0.06,
    seed: int = 42,
) -> dict[str, Any]:
    """Train scaler + IsolationForest strictly on train split and persist artifacts."""
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    splits = build_disjoint_dataset(
        total_samples=total_samples,
        anomaly_rate=anomaly_rate,
        seed=seed,
    )

    x_train = _records_to_matrix(splits.train)
    x_val = _records_to_matrix(splits.val)
    y_val = np.asarray([int(r["label"]) for r in splits.val], dtype=np.int32)

    scaler = StandardScaler()
    x_train_scaled = scaler.fit_transform(x_train)

    model = IsolationForest(
        n_estimators=200,
        max_samples=min(512, len(x_train_scaled)),
        contamination=anomaly_rate,
        random_state=seed,
        n_jobs=1,
    )
    model.fit(x_train_scaled)

    # Higher raw_anomaly => more anomalous (-decision_function)
    train_raw = -model.decision_function(x_train_scaled)
    cal_low = float(np.quantile(train_raw, 0.05))
    cal_mid = float(np.quantile(train_raw, 0.90))
    cal_high = float(np.quantile(train_raw, 0.995))
    if cal_high <= cal_low:
        cal_high = cal_low + 0.1

    # Select optimal ML score threshold on validation split only (not test)
    x_val_scaled = scaler.transform(x_val)
    val_raw = -model.decision_function(x_val_scaled)
    val_scores = np.clip((val_raw - cal_low) / (cal_high - cal_low) * 100.0, 0.0, 100.0)

    best_thresh = 60.0
    best_f1 = -1.0
    for cand in range(40, 81, 2):
        preds = (val_scores >= cand).astype(np.int32)
        tp = int(np.sum((preds == 1) & (y_val == 1)))
        fp = int(np.sum((preds == 1) & (y_val == 0)))
        fn = int(np.sum((preds == 0) & (y_val == 1)))
        prec = tp / max(tp + fp, 1)
        rec = tp / max(tp + fn, 1)
        f1 = 2 * prec * rec / max(prec + rec, 1e-9)
        if f1 > best_f1:
            best_f1 = f1
            best_thresh = float(cand)

    bundle = {
        "model_version": MODEL_VERSION,
        "feature_names": list(FEATURE_NAMES),
        "scaler": scaler,
        "model": model,
        "calibration": {
            "cal_low": cal_low,
            "cal_mid": cal_mid,
            "cal_high": cal_high,
            "ml_anomaly_threshold": best_thresh,
        },
        "train_feature_means": [float(v) for v in scaler.mean_],
        "train_feature_stds": [float(v) for v in scaler.scale_],
    }

    bundle_path = artifacts_dir / "model_bundle.joblib"
    joblib.dump(bundle, bundle_path, compress=3)
    bundle_sha256 = hashlib.sha256(bundle_path.read_bytes()).hexdigest()

    metadata = {
        "model_version": MODEL_VERSION,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "seed": seed,
        "feature_names": list(FEATURE_NAMES),
        "splits": {
            "train_count": len(splits.train),
            "val_count": len(splits.val),
            "test_count": len(splits.test),
        },
        "calibration": bundle["calibration"],
        "val_best_f1_ml_only": round(best_f1, 4),
        "bundle_file": bundle_path.name,
        "bundle_sha256": bundle_sha256,
    }
    meta_path = artifacts_dir / "model_metadata.json"
    meta_path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    return metadata


def main() -> None:
    artifacts_dir = Path(__file__).resolve().parents[2] / "artifacts"
    meta = train_and_persist(artifacts_dir)
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
