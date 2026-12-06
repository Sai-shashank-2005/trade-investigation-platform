# Trade Sentinel AI — 3-Minute Demo Storyboard

Target runtime: **3 minutes** against local Docker deployment (`http://127.0.0.1:6680`).

## Scene 1 — Health, Login & Role Context (`0:00 – 0:30`)
- **Action**: Open `http://127.0.0.1:6680`. Show `Backend Online • iforest-v1.0.0` health indicator on the login card (`docs/screenshots/01_login.png`).
- **Narration**: "Trade Sentinel AI runs as a local-first modular monolith: React SPA behind Nginx on port 6680, FastAPI + SQLite WAL on port 9999, with an offline-trained Isolation Forest loaded once at startup and per-IP/per-username rate limiting on `/api/v1/auth/login`."
- **Action**: Sign in as `analyst`.

## Scene 2 — Operational KPI Overview & Rule Analytics (`0:30 – 1:05`)
- **Action**: Highlight the KPI strip (Total Transactions, Anomalies Flagged, Avg Hybrid Score, Open Investigations), risk distribution chart, top triggered rules bar chart, and model evaluation metrics (`docs/screenshots/02_overview.png`).
- **Narration**: "Overview KPIs query a covering index on `(risk_level, is_anomaly, hybrid_score)` and an incrementally maintained `rule_trigger_counts` table, keeping `GET /analytics/overview` at sub-10ms internal latency even at 50,000 rows without deserializing JSON explanation blobs."

## Scene 3 — Live Trade Injection & Explainable Anomaly Triage (`1:05 – 1:50`)
- **Action**: Switch to **Live Monitor & Upload** (`docs/screenshots/03_monitor_upload.png`). Submit the preset suspicious trade (off-hours, high self-trade ratio, elevated OTT ratio, high-risk counterparty) and then inspect a sub-threshold structuring case (`wash=0.34, OTT=9.5, velocity=11, cp=0.62, HK`).
- **Narration**: "Every single trade is scored independently and statelessly. Notice how even when sub-threshold structuring falls below hard deterministic rule boundaries (`rule_score = 0`), the remediated non-suppressive hybrid scoring policy preserves strong calibrated ML detections (`hybrid_score = 81.03 >= 60.0`) instead of diluting them below the alert threshold."
- **Action**: Open the anomaly detail modal (`docs/screenshots/04_anomaly_modal.png`) showing `Triggered Rules`, `Top Reasons`, `Feature Outlier Z-Scores`, and `scoring_policy`.

## Scene 4 — Bulk CSV Ingestion & Investigation Workflow (`1:50 – 2:40`)
- **Action**: Upload a mixed valid + malformed CSV batch showing per-row validation reporting (`inserted_count`, `skipped_duplicates`, `failed_count`), then filter transactions (`docs/screenshots/05_transactions.png`) and open an investigation case (`docs/screenshots/06_investigations.png`), transitioning `open -> in_review -> escalated`.
- **Narration**: "CSV batches use the exact same `AnalysisService` scoring pipeline with vectorized batch inference (`6.2x` speedup at 5,000 rows), savepoint duplicate handling, formula-injection-safe export, and an immutable audit log."

## Scene 5 — Audit Trail & Engineering Rigor (`2:40 – 3:00`)
- **Action**: Navigate to **Audit Logs** to show recorded `USER_LOGIN`, `LIVE_TRADE_INGESTED`, `CSV_BATCH_UPLOADED`, and `INVESTIGATION_UPDATED` events.
- **Narration**: "Validated across backend property fuzzing, concurrent SQLite WAL stress tests, OWASP ZAP baseline/API scans (`0` High/Critical findings), a 15-minute soak test, and chronological evaluation on 284,807 real-world ULB transactions."
