# Trade Sentinel AI — Engineering Case Study

## 1. Executive Summary
**Trade Sentinel AI** is a local-first financial trade surveillance and anomaly investigation platform designed to detect market manipulation and operational outliers without cloud lock-in, opaque black-box alerts, or distributed infrastructure bloat. Across two dedicated hardening iterations (`fix/qa-defects-and-perf` and `fix/final-production-hardening`), systematic stress testing uncovered and resolved **eight concrete engineering defects** across hybrid ML decision fusion, authentication rate limiting, SQLite WAL lock contention, CSV parsing security, analytics query scaling, and WAL checkpoint growth.

---

## 2. Hard Problems Encountered & Root-Cause Solutions

### Problem 1: Hybrid AI Rule Dilution Suppressing Pure-ML Anomaly Detections
- **Symptom**: On unseen sub-threshold structuring patterns (`self_trade_ratio=0.34`, `order_to_trade_ratio=9.5`, `velocity_1h=11`, `counterparty_risk=0.62`, `HK`), Isolation Forest scored `ml_score = 81.03` (`>= 62.0` threshold), yet deterministic rules returned `0` (`rule_score = 0.0`). The original formula `0.55 * ml_score + 0.45 * rule_score` yielded `44.57 < 60.0`, suppressing **52% of structuring cases** (`Hybrid F1 = 0.6486` vs `ML F1 = 0.9793`).
- **Validation Study (`benchmarks/scoring_policy_validation.json`)**: Evaluated four alternative scoring policies strictly on validation splits (`val_seed42`, `val_subthreshold_structuring`, `val_multiseed_combined`, `val_low_anomaly_1pct`, `val_high_anomaly_20pct`) without touching `held_out_test`.
- **Solution (`Policy D4`)**: Preserves strong calibrated ML detections via `effective_ml = ml_score * (0.95 if CRYPTO and no rules else 1.0)` with a cutoff floor `effective_ml >= 65.0`. Sub-threshold structuring held-out F1 jumped from **`0.6486` -> `0.9799`** while held-out test F1 held strong at **`0.9600` (`Recall = 1.0000`, `ROC-AUC = 1.0000`)**.

### Problem 2: SQLite WAL `SHARED -> RESERVED` Contention & Auth Pool Exhaustion
- **Symptom**: Under `>= 25` concurrent writers, SQLAlchemy's default `QueuePool(5+10)` starved 40 AnyIO worker threads (`100%` timeout errors at `u=100`), and `get_current_user` held an open SQLite `SHARED` snapshot on the request session prior to `POST` inserts, failing lock promotion (`2.99%` `database is locked` errors).
- **Solution**: Sized SQLite file pool (`pool_size=30, max_overflow=45`), isolated auth user lookup in a dedicated short-lived `SessionLocal()` session attached via `db.merge(user, load=False)`, and verified `0.0%` errors across `u=1..100` concurrent `read`, `write`, `mixed`, and `investigation` workloads.

### Problem 3: Repeated JSON Deserialization Bottleneck in `GET /api/v1/analytics/overview`
- **Symptom**: At `~21.5k` rows, `GET /api/v1/analytics/overview` deserialized up to 500 unordered `explanations_json` blobs per call plus unindexed full-table aggregates, driving `p50` latency to `1,600–3,300 ms` under concurrency and capping `top_triggered_rules` at the first 500 triggered rows.
- **Solution (Migration `0002_analytics_summary`)**: Added `rule_trigger_counts` maintained atomically in `AnalysisService`, added covering index `ix_transactions_analytics_cover(risk_level, is_anomaly, hybrid_score)`, consolidated KPI aggregates into a single covering-index query, and cached static model artifact JSONs in memory via file `mtime_ns`. Result: **50k-row internal `p99` dropped from `43.85ms` to `15.28ms`**, and **live 25-user mixed `p50` dropped `12x–25x` to `120.0 ms`** (with `MixedUser` throughput rising from `34.6 RPS` -> `67.87 RPS` during the 15-minute soak).

### Problem 4: 6.2x CSV Bulk Ingestion Speedup via Vectorized Independent Inference
- **Symptom**: Profiling (`cProfile`) showed `89.7%` of 500-row CSV CPU time came from invoking `IsolationForest.decision_function` inside a Python loop once per row (`63.70s` for `5,000` rows).
- **Solution**: Implemented `ModelPredictor.predict_batch_independent` (one vectorized NumPy matrix pass after strict per-row schema validation), verified bit-for-bit identical scores against `predict_one` (`max_raw_diff = 0.0`, `max_ml_diff = 0.0`), reducing `5,000`-row upload time from **`63.70s` -> `10.22s`** (`489.34 rows/s`, **6.2x speedup**).

### Problem 5: SQLite WAL Starvation Discovered During 15-Minute Extended Soak
- **Symptom**: Running 25 continuous concurrent `MixedUser` workers for **902.79s** (`61,271` requests, `0.0%` errors, `0` lock errors, `113 -> 113` FDs, zero latency drift) revealed `sentinel.db-wal` grew to **`1,236.01 MB`** even though `sentinel.db` grew from `70.60 MB` to `106.51 MB`. Unpaused continuous readers prevented SQLite `PASSIVE` checkpoints from truncating the WAL.
- **Solution**: Added `PRAGMA journal_size_limit=67108864` (`64 MB`) in `backend/app/db/session.py`, verified `PRAGMA wal_checkpoint(TRUNCATE)` reclaims WAL to `0` bytes cleanly, and documented PostgreSQL migration triggers for uninterrupted high-write workloads.

### Problem 6: Real-World Generalization Honesty (`OpenML #1597`)
- **Finding**: Evaluated on **284,807 real European credit card transactions** (`0.1727%` fraud, DbCL v1.0). Zero-shot transfer of `iforest-v1.0.0` (missing market-microstructure signals and `V1..V28` PCA embeddings) scored `ROC-AUC = 0.5778`, proving cross-schema transfer is unsafe. Refitting the exact `StandardScaler + IsolationForest` pipeline chronologically (`0..60%` train, `60..80%` val, `80..100%` test) achieved **`ROC-AUC = 0.9520`** (`56.0%` recall at `0.85%` FPR) on future held-out transactions, illustrating how synthetic `6%` benchmark accuracy must be distinguished from ultra-imbalanced (`0.13%`) real-world alert triage.
