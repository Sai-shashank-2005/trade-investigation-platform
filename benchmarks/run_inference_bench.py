"""Microbenchmark for cold-start and warm per-stage AI inference latency."""

from __future__ import annotations

import json
import os
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.ml.dataset import build_disjoint_dataset
from app.ml.features import extract_trade_features
from app.ml.predictor import ModelPredictor
from app.services.risk_engine import RiskEngine

ARTIFACTS_DIR = Path(__file__).resolve().parents[1] / "backend" / "artifacts"
OUT_PATH = Path(__file__).resolve().parent / "inference_performance.json"


def _stats_ms(samples_ns: list[int]) -> dict[str, float]:
    ms = sorted(s / 1_000_000.0 for s in samples_ns)
    n = len(ms)
    return {
        "mean_ms": round(statistics.mean(ms), 4),
        "median_ms": round(statistics.median(ms), 4),
        "p95_ms": round(ms[min(n - 1, int(0.95 * n))], 4),
        "p99_ms": round(ms[min(n - 1, int(0.99 * n))], 4),
    }


def main() -> None:
    proc = psutil.Process(os.getpid())
    rss_before = proc.memory_info().rss

    # Cold-start load + first inference
    t0 = time.perf_counter_ns()
    predictor = ModelPredictor(ARTIFACTS_DIR)
    engine = RiskEngine()
    t_load_ns = time.perf_counter_ns() - t0

    splits = build_disjoint_dataset(total_samples=2500, anomaly_rate=0.06, seed=42)
    records = splits.test + splits.val  # 1,000 records

    t_first_0 = time.perf_counter_ns()
    f0 = extract_trade_features(records[0])
    p0 = predictor.predict_one(f0)
    _ = engine.evaluate(f0, p0)
    t_first_ns = time.perf_counter_ns() - t_first_0

    # Warm-up
    for r in records[:50]:
        f = extract_trade_features(r)
        engine.evaluate(f, predictor.predict_one(f))

    feat_ns, scale_ns, iforest_ns, rule_ns, e2e_ns = [], [], [], [], []
    cpu_t0 = proc.cpu_times()
    wall_t0 = time.perf_counter()

    # Run 2 passes over 1,000 records = 2,000 warm predictions
    for _ in range(2):
        for rec in records:
            a0 = time.perf_counter_ns()
            feats = extract_trade_features(rec)
            a1 = time.perf_counter_ns()

            x = np.asarray([feats.vector], dtype=np.float64)
            x_scaled = predictor.scaler.transform(x)
            a2 = time.perf_counter_ns()

            _ = -float(predictor.model.decision_function(x_scaled)[0])
            a3 = time.perf_counter_ns()

            ml_pred = predictor.predict_one(feats)
            a4 = time.perf_counter_ns()
            _ = engine.evaluate(feats, ml_pred)
            a5 = time.perf_counter_ns()

            feat_ns.append(a1 - a0)
            scale_ns.append(a2 - a1)
            iforest_ns.append(a3 - a2)
            rule_ns.append(a5 - a4)
            e2e_ns.append((a1 - a0) + (a5 - a3))

    wall_elapsed = time.perf_counter() - wall_t0
    cpu_t1 = proc.cpu_times()
    cpu_used = (cpu_t1.user - cpu_t0.user) + (cpu_t1.system - cpu_t0.system)
    rss_after = proc.memory_info().rss

    n_preds = len(e2e_ns)
    result = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "warm_prediction_count": n_preds,
        "cold_start": {
            "model_load_ms": round(t_load_ns / 1_000_000.0, 3),
            "first_prediction_ms": round(t_first_ns / 1_000_000.0, 3),
        },
        "warm_stage_latency_ms": {
            "feature_extraction": _stats_ms(feat_ns),
            "standardization": _stats_ms(scale_ns),
            "isolation_forest_decision": _stats_ms(iforest_ns),
            "rule_and_hybrid_eval": _stats_ms(rule_ns),
            "end_to_end_single_trade": _stats_ms(e2e_ns),
        },
        "throughput_tps": round(n_preds / max(sum(e2e_ns) / 1e9, 1e-9), 2),
        "resources": {
            "wall_elapsed_s": round(wall_elapsed, 3),
            "cpu_time_s": round(cpu_used, 3),
            "cpu_utilization_pct_single_core": round(cpu_used / max(wall_elapsed, 1e-6) * 100.0, 1),
            "rss_before_mb": round(rss_before / (1024**2), 2),
            "rss_after_mb": round(rss_after / (1024**2), 2),
        },
    }
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
