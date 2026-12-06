"""Stateless, single-record and vectorized batch-independent ML anomaly predictor."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from app.ml.features import FEATURE_NAMES, TradeFeatures


@dataclass(frozen=True)
class MLPrediction:
    """Result of independent per-trade ML anomaly inference."""

    raw_anomaly: float
    ml_score: float  # Calibrated to [0.0, 100.0] using training-derived bounds
    ml_flagged: bool
    feature_zscores: dict[str, float]
    model_version: str


class ModelPredictor:
    """Loads persisted Isolation Forest bundle once and scores trades independently."""

    def __init__(self, artifacts_dir: Path) -> None:
        self.artifacts_dir = artifacts_dir
        bundle_path = artifacts_dir / "model_bundle.joblib"
        meta_path = artifacts_dir / "model_metadata.json"
        if not bundle_path.exists():
            raise FileNotFoundError(f"Trained model bundle not found at {bundle_path}")

        bundle: dict[str, Any] = joblib.load(bundle_path)
        self.model_version: str = str(bundle["model_version"])
        self.feature_names: tuple[str, ...] = tuple(bundle["feature_names"])
        if self.feature_names != FEATURE_NAMES:
            raise ValueError("Model feature schema mismatch")

        self.scaler = bundle["scaler"]
        self.model = bundle["model"]
        cal = bundle["calibration"]
        self.cal_low = float(cal["cal_low"])
        self.cal_high = float(cal["cal_high"])
        self.ml_threshold = float(cal["ml_anomaly_threshold"])

        self.metadata: dict[str, Any] = (
            json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
        )

    def _build_prediction(self, raw_anomaly: float, scaled_row: np.ndarray) -> MLPrediction:
        span = max(self.cal_high - self.cal_low, 1e-6)
        ml_score = float(np.clip((raw_anomaly - self.cal_low) / span * 100.0, 0.0, 100.0))
        zscores = {
            name: round(float(scaled_row[idx]), 3) for idx, name in enumerate(self.feature_names)
        }
        return MLPrediction(
            raw_anomaly=round(raw_anomaly, 6),
            ml_score=round(ml_score, 2),
            ml_flagged=ml_score >= self.ml_threshold,
            feature_zscores=zscores,
            model_version=self.model_version,
        )

    def predict_one(self, features: TradeFeatures) -> MLPrediction:
        """Score one trade independently without fitting or batch percentile logic."""
        x = np.asarray([features.vector], dtype=np.float64)
        x_scaled = self.scaler.transform(x)
        raw_anomaly = -float(self.model.decision_function(x_scaled)[0])
        return self._build_prediction(raw_anomaly, x_scaled[0])

    def predict_batch_independent(self, features_list: list[TradeFeatures]) -> list[MLPrediction]:
        """Score a list of trades in one vectorized pass with zero cross-row dependence."""
        if not features_list:
            return []
        x = np.asarray([f.vector for f in features_list], dtype=np.float64)
        x_scaled = self.scaler.transform(x)
        raw_anomalies = -self.model.decision_function(x_scaled)
        return [
            self._build_prediction(float(raw_anomalies[i]), x_scaled[i])
            for i in range(len(features_list))
        ]
