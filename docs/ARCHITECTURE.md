# Trade Sentinel AI — Architecture & Engineering Reference

## 1. Architectural Style & Module Boundaries

**Trade Sentinel AI** is a local-first modular monolith designed for financial trade surveillance, explainable risk attribution, and investigation triage. All runtime components run without external brokers, managed queues, or distributed caches while preserving strict service isolation inside the backend package:

```mermaid
flowchart LR
    Client["Analyst Browser / API Client"] -->|HTTP :6680| Nginx["Frontend Container (Nginx 1.27 Alpine)"]
    Nginx -->|"/api/* & /health"| API["FastAPI Backend (:8000 / :9999)"]
    API --> RL["SlidingWindowLoginLimiter (Per-IP & Per-Username)"]
    API --> Auth["AuthService (PBKDF2-HMAC-SHA256 + HS256 JWT)"]
    API --> Ingestion["AnalysisService (Unified Live & CSV Entry)"]
    Ingestion --> Features["extract_trade_features (10 Finite Features)"]
    Ingestion --> Predictor["ModelPredictor (Persisted StandardScaler + IsolationForest)"]
    Ingestion --> Risk["RiskEngine (Deterministic Rules + Calibrated Hybrid)"]
    API --> Analytics["analytics_service (Covering Index + rule_trigger_counts)"]
    API --> Investigations["InvestigationService & AuditService"]
    API --> SQLite[("SQLite WAL Volume (/data/sentinel.db)")]
```

### Design Invariants
1. **Unified Ingestion**: `POST /api/v1/live-trades` and `POST /api/v1/transactions/upload` share the exact same `AnalysisService` validation, feature extraction (`extract_trade_features`), scoring (`ModelPredictor` + `RiskEngine`), persistence (`Transaction`), and audit recording (`record_audit_event`).
2. **Offline Training / Stateless Online Inference**: `StandardScaler` and `IsolationForest(n_estimators=200, max_samples=512, contamination=0.06, random_state=42)` are fitted strictly offline on the disjoint `train` split (`60%`), calibrated (`cal_low=p5`, `cal_high=p99.5`) with ML threshold selected on `validation` (`20%`), and evaluated once on `held_out_test` (`20%`). Online inference loads `model_bundle.joblib` once during FastAPI lifespan startup (`app/main.py`) and never retrains, never fits on incoming requests, never normalizes across batch peers, and never rescores stored rows.
3. **Batch Equivalence**: `ModelPredictor.predict_batch_independent` evaluates `scaler.transform` and `-model.decision_function` row-wise in a single NumPy pass rather than invoking `joblib.Parallel` per single row, producing mathematically identical per-trade scores (`max_raw_diff = 0.0`, `max_ml_diff = 0.0`) with `6.2x` higher bulk upload throughput at 5,000 rows.

---

## 2. Hybrid Risk Scoring & Remediation (`fix/final-production-hardening`)

```mermaid
flowchart TD
    F["10 Trade Features"] --> ML["ModelPredictor -> ml_score [0..100]"]
    F --> R["8 Deterministic Rules -> rule_score [0..100]"]
    F --> CTX["Asset / Jurisdiction Context Multiplier"]
    ML --> W["Weighted Blend = (0.55 * ml_score + 0.45 * rule_score) * ctx"]
    R --> W
    CTX --> W
    R -->|"CRITICAL rule OR >=3 rules"| Floor75["Floor 75.0"]
    R -->|">=2 rules"| Floor62["Floor 62.0"]
    ML -->|"effective_ml >= 65.0 (0.95 guard if CRYPTO & no rules)"| FloorML["ML Floor = effective_ml"]
    W --> Max["hybrid_score = clamp(max(weighted, floors), 0, 100)"]
    Floor75 --> Max
    Floor62 --> Max
    FloorML --> Max
    Max --> Decision["is_anomaly = (hybrid_score >= 60.0)"]
```

- **Previous Failure Mode**: Weighted blending alone (`0.55 * ml_score + 0.45 * 0`) capped pure-ML detections at `55.0 < 60.0`, suppressing multivariate anomalies such as sub-threshold structuring (`self_trade_ratio=0.34`, `order_to_trade_ratio=9.5`, `velocity_1h=11`, `counterparty_risk=0.62`, `HK`, `ml_score=81.03` -> old `hybrid_score=44.57`).
- **Remediated Policy (`Policy D4`, selected on validation splits)**: Preserves strong calibrated ML detections (`effective_ml >= 65.0`) while keeping a `0.95` volatility guard for off-hours crypto trades without triggered rules. This eliminates ML suppression without inflating validation false positives.

---

## 3. Authentication, Rate Limiting & SQLite WAL Concurrency

1. **Auth & Constant-Work Anti-Enumeration**: `authenticate_user` (`app/services/auth_service.py`) executes PBKDF2-HMAC-SHA256 (`260,000` iterations) against `_DUMMY_PASSWORD_HASH` even when a username does not exist or is inactive, preventing username-enumeration timing side channels.
2. **Sliding-Window Login Protection** (`app/core/rate_limit.py`): `SlidingWindowLoginLimiter` tracks monotonic attempt timestamps in bounded buckets (`max_buckets=10,000`) keyed independently by `ip:{client_ip}` (default `20 / 60s`) and `user:{normalized_username}` (default `10 / 60s`). Requests exceeding either threshold receive `HTTP 429` with `Retry-After` before password hashing runs.
   - *Multi-Replica Caveat*: In-memory rate limits apply per worker process; multi-replica deployments must front `/api/v1/auth/login` with shared Redis or Nginx `limit_req`.
3. **SQLite WAL Session Isolation**:
   - `build_engine` (`app/db/session.py`) configures `WAL` journaling, `foreign_keys=ON`, `synchronous=NORMAL`, `busy_timeout=15000`, and `QueuePool(pool_size=30, max_overflow=45)` to exceed AnyIO's 40-thread pool.
   - `get_current_user` (`app/api/deps.py`) loads the active user in a short-lived `SessionLocal()` read session and attaches it read-only via `db.merge(user, load=False)`, preventing deferred `SHARED -> RESERVED` SQLite write-lock upgrade failures under concurrency.

---

## 4. Database Schema & Migrations

Alembic revisions manage schema evolution cleanly across upgrades and fresh deployments:
- **`0001_initial_schema`**: Creates `users`, `transactions`, `investigations`, and `audit_logs` with targeted query indexes.
- **`0002_analytics_summary`**: Adds the covering index `ix_transactions_analytics_cover(risk_level, is_anomaly, hybrid_score)` and table `rule_trigger_counts(rule_code, trigger_count)`, backfilling counts from historical `transactions.explanations_json` rows in a single migration step.

```mermaid
erDiagram
    users ||--o{ transactions : "ingested_by_id"
    users ||--o{ investigations : "created_by_id / assigned_to_id"
    users ||--o{ audit_logs : "actor_id"
    transactions ||--o{ investigations : "transaction_id"
    rule_trigger_counts {
        string rule_code PK
        int trigger_count
    }
```

---

## 5. Production Scaling Path

| Component | Local-First Baseline (Verified) | Horizontal / High-Throughput Target |
| :--- | :--- | :--- |
| **Database** | SQLite WAL on container volume (`/data/sentinel.db`) | PostgreSQL 16 + PgBouncer connection pooling |
| **API Workers** | 1 Uvicorn worker (~100 concurrent mixed users @ 0% err) | N stateless Uvicorn/Gunicorn workers behind reverse proxy |
| **Rate Limiting** | Thread-safe in-memory per-process sliding window | Redis atomic Lua/sliding-window store + edge WAF |
| **CSV Batch Ingestion** | Synchronous `<= 5,000` rows (~10.2s warm) | Async background queue (Celery/Dramatiq) for `>5,000` rows |
| **ML Inference** | `scikit-learn` `IsolationForest` (~9.8ms/trade) | Treelite / ONNX compiled tree runtime for sub-millisecond scoring |
