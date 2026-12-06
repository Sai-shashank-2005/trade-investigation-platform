---
name: ai-ml-pipeline
description: >-
  Use when engineering features, training the offline Isolation Forest model,
  calibrating hybrid rule + ML risk scoring, or evaluating held-out detection quality.
---

# AI/ML Pipeline & Hybrid Risk Scoring

## Steps
1. Split datasets deterministically into `train`, `validation`, and held-out `test` sets before any scaling or fitting.
2. Fit `StandardScaler` and `IsolationForest` strictly on `train`; compute score normalization bounds from `train`/`validation` reference quantiles.
3. Persist `model_bundle.joblib` and `model_metadata.json`; load artifacts once in the backend lifespan.
4. Score incoming trades individually in online inference (never fit on incoming batches, never use batch percentiles, never rescore history).
5. Combine calibrated ML score with deterministic financial rules and context calibration to emit explainable reason codes and risk levels.
6. Run `evaluate.py` on the held-out test set and record exact observed metrics (precision, recall, F1, ROC-AUC, PR-AUC, FPR).
