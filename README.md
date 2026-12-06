# Trade Sentinel AI (`trade-investigation-platform`)

A local-first, modular trade surveillance and anomaly investigation platform combining an offline-trained **Isolation Forest** anomaly detector with deterministic financial surveillance rules, explainable risk attribution, RBAC-protected FastAPI APIs, SQLite WAL persistence, and a React/TypeScript operational dashboard.

---

## 1. Project Overview & Problem Statement

Financial trading desks and compliance teams must detect anomalous activity—such as wash trading, spoofing bursts, fat-finger blocks, and high-risk offshore off-hours execution—without retraining models on live traffic or introducing opaque "black-box" scores. **Trade Sentinel AI** solves this with:

- **Stateless online inference**: A persisted `StandardScaler` + `IsolationForest` artifact is loaded once at startup and scores every incoming trade independently (`O(1)` per-trade memory, zero batch-dependent percentiles, zero historical rescoring).
- **Hybrid explainable scoring**: Combines calibrated ML anomaly scores (`0–100`) with deterministic domain rules, context calibration, triggered rule codes, and per-feature z-score attributions.
- **Unified ingestion**: Both single live trades (`POST /api/v1/live-trades`) and CSV batches (`POST /api/v1/transactions/upload`) execute the exact same `AnalysisService` and risk engine.
- **Case & audit lifecycle**: Analysts triage flagged trades into investigation cases (`open` → `in_review` → `escalated` → `resolved_confirmed` / `resolved_false_positive`) backed by an immutable audit trail.

---

## 2. Key Capabilities

| Capability | Implementation Status | Verification Status |
| :--- | :--- | :--- |
| Live Trade Ingestion (`POST /api/v1/live-trades`) | Implemented | Verified (unit, API, concurrency, Locust, E2E) |
| Bulk CSV Upload (`POST /api/v1/transactions/upload`) | Implemented | Verified (1–5,000 rows, adversarial, 413 limit) |
| Offline Isolation Forest + Hybrid Rules | Implemented | Verified (`model_evaluation.json`, `inference_performance.json`) |
| JWT Auth + PBKDF2-HMAC-SHA256 + RBAC | Implemented | Verified (`viewer`, `analyst`, `admin` tests) |
| Investigations & Audit Logs | Implemented | Verified (lifecycle transitions + audit trail) |
| Formula-Safe CSV Export (`GET /api/v1/transactions/export`) | Implemented | Verified (Hypothesis fuzzing + explicit payloads) |
| React/Vite/TypeScript Operational Dashboard | Implemented | Verified (Vitest + Playwright across 4 viewports) |
| Docker Compose + Persistent SQLite WAL Volume | Implemented | Verified (Alembic migrations + restart persistence) |

---

## 3. Architecture & Process Diagrams

### System Architecture
```mermaid
flowchart LR
    Browser["Operator Browser (http://localhost:6680)"] -->|HTTP / SPA| Nginx["Frontend Container (Nginx :5173)"]
    Nginx -->|"/api/* & /health"| API["Backend Container (FastAPI / Uvicorn :8000 -> :9999)"]
    API --> Auth["Auth & RBAC (JWT + PBKDF2)"]
    API --> Analysis["Unified AnalysisService"]
    Analysis --> ML["ModelPredictor (Isolation Forest + Scaler)"]
    Analysis --> Rules["RiskEngine (Deterministic Rules + Context)"]
    API --> DB[("SQLite WAL Volume (/data/sentinel.db)")]
    ML -.->|Startup Load| Artifacts[("Persisted Artifacts (.joblib + .json)")]
```

### AI/ML Pipeline (Offline Training vs. Online Inference)
```mermaid
flowchart TD
    subgraph Offline["Offline Training (Zero Test Leakage)"]
        DS["Disjoint Splits (60% Train / 20% Val / 20% Test)"] --> Fit["Fit StandardScaler + IsolationForest on Train Only"]
        Fit --> Cal["Derive Calibration Bounds (p5..p99.5) + Val Threshold"]
        Cal --> Save["Persist model_bundle.joblib + model_metadata.json"]
    end
    subgraph Online["Online Stateless Inference"]
        Save -->|Loaded Once at Lifespan| Pred["ModelPredictor (predict_one / predict_batch_independent)"]
        Pred --> CalScore["Calibrated ML Score [0..100] + Feature Z-Scores"]
    end
```

### Single Live Transaction Processing
```mermaid
sequenceDiagram
    participant C as Client / UI
    participant R as FastAPI Router (/live-trades)
    participant A as Auth (RBAC: analyst/admin)
    participant S as AnalysisService
    participant D as SQLite WAL
    C->>R: POST /api/v1/live-trades (JSON)
    R->>A: Validate JWT & Role (isolated read session)
    R->>S: ingest_live_trade(payload)
    S->>S: extract_trade_features -> predict_one -> RiskEngine.evaluate
    S->>D: INSERT transaction + audit_log (commit)
    D-->>C: 201 Created (ml_score, rule_score, hybrid_score, explanations)
```

### Bulk CSV Upload Flow
```mermaid
flowchart LR
    Upload["POST /api/v1/transactions/upload"] --> Ext{"Filename .csv?"}
    Ext -->|No| E400["400 Bad Request"]
    Ext -->|Yes| Stream["Stream 64KB Chunks (<= 5 MB)"]
    Stream -->|> 5 MB| E413["413 Payload Too Large"]
    Stream --> Decode["UTF-8 BOM Decode + NUL/Duplicate/Header Validation"]
    Decode -->|Invalid| E400
    Decode --> Cap["Iterate <= 5,000 Rows"]
    Cap -->|> 5,000| E413
    Cap --> RowVal["Per-Row LiveTradeRequest Validation"]
    RowVal --> BatchML["Vectorized predict_batch_independent (Per-Row Independent)"]
    BatchML --> Savepoint["Per-Row Savepoint INSERT (Skip Duplicate IDs)"]
    Savepoint --> Summary["201 Created (inserted, skipped_duplicates, failed_count, errors)"]
```

### Deployment Architecture
```mermaid
flowchart TB
    Host["Host Machine (Linux)"] --> P1["Port 6680 -> frontend:5173"]
    Host --> P2["Port 9999 -> backend:8000"]
    subgraph Compose["Docker Compose Network"]
        FE["trade-sentinel-frontend (Nginx 1.27 Alpine)"]
        BE["trade-sentinel-backend (Python 3.12 Slim)"]
        VOL[("Named Volume: sentinel_data -> /data")]
        FE -->|proxy_pass /api/ & /health| BE
        BE --> VOL
    end
```

---

## 4. Technology Stack

- **Frontend**: React 18, TypeScript (strict), Vite 6, Lucide React, Nginx 1.27 Alpine
- **Backend**: Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, PyJWT, Uvicorn
- **Database**: SQLite with `WAL` mode, `foreign_keys=ON`, `busy_timeout=15000`, `QueuePool(30+45)`
- **AI/ML**: `scikit-learn` (`IsolationForest`, `StandardScaler`), `numpy`, `joblib`
- **Testing & QA**: `pytest`, `hypothesis`, `ruff`, `vitest`, `@testing-library/react`, `playwright`, `locust`

---

## 5. AI/ML Methodology & Evaluation

### Feature Engineering (`backend/app/ml/features.py`)
Each trade is transformed statelessly into 10 finite numerical features (`FEATURE_NAMES`):
`log_notional`, `log_quantity`, `price_deviation_pct` (capped at `10,000%`), `off_hours_score`, `velocity_1h`, `order_to_trade_ratio`, `counterparty_risk`, `cross_border_flag`, `self_trade_ratio`, and `volatility_zscore` (capped at `50.0`).

### Model Training, Calibration & Hybrid Scoring
- **Training** (`app/ml/trainer.py`): `StandardScaler` and `IsolationForest(n_estimators=200, max_samples=512, contamination=0.06, random_state=42)` are fitted strictly on the `train` split (`1,800` samples). Training raw anomaly scores (`-decision_function`) define `cal_low` (5th percentile) and `cal_high` (99.5th percentile). The ML anomaly threshold (`62.0`) is tuned on `validation` (`600` samples) only.
- **Hybrid Scoring** (`app/services/risk_engine.py`): Combines `0.55 * ml_score + 0.45 * rule_score` with asset/jurisdiction context calibration (`[0.90, 1.10]`), deterministic rule triggers (`RULE_EXTREME_NOTIONAL`, `RULE_ELEVATED_NOTIONAL`, `RULE_PRICE_DEVIATION`, `RULE_VELOCITY_BURST`, `RULE_SPOOFING_OTT`, `RULE_WASH_TRADE`, `RULE_HIGH_RISK_COUNTERPARTY`, `RULE_OFF_HOURS_BLOCK`), and severity floors for multi-rule / critical signals. Risk levels map to `LOW` (`<35`), `MEDIUM` (`35–64.99`), `HIGH` (`65–84.99`), and `CRITICAL` (`>=85`), with `is_anomaly = hybrid_score >= 60.0`.

### Dataset & Leakage Audit (`benchmarks/model_evaluation.json`)
> **Important Disclosure**: The dataset (`3,000` trades, `seed=42`, `6%` anomalies across wash trading, spoofing bursts, fat-finger blocks, and offshore off-hours patterns) is **synthetic**. Reported metrics measure behavior on this benchmark distribution and **must not be cited as real-world institutional fraud detection accuracy**.

- **Split Isolation**: `1,800` train / `600` val / `600` held-out test (`0` overlapping IDs; `scaler_n_samples_seen = 1,800`; `batch_independent_inference = true`).

### Held-Out Test Evaluation (`n = 600`, `36` anomalies)

| Strategy | Threshold | TP | TN | FP | FN | Precision | Recall | Specificity | F1 | FPR | FNR | ROC-AUC | PR-AUC |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Isolation Forest Only | 62.0 | 34 | 563 | 1 | 2 | 0.9714 | 0.9444 | 0.9982 | 0.9577 | 0.0018 | 0.0556 | 0.9996 | 0.9943 |
| Deterministic Rules Only | 30.0 | 36 | 562 | 2 | 0 | 0.9474 | 1.0000 | 0.9965 | 0.9730 | 0.0035 | 0.0000 | 1.0000 | 1.0000 |
| Deterministic Rules Only | 60.0 | 32 | 564 | 0 | 4 | 1.0000 | 0.8889 | 1.0000 | 0.9412 | 0.0000 | 0.1111 | 1.0000 | 1.0000 |
| **Hybrid Scoring** | **60.0** | **36** | **562** | **2** | **0** | **0.9474** | **1.0000** | **0.9965** | **0.9730** | **0.0035** | **0.0000** | **1.0000** | **1.0000** |

**False Positive / False Negative Analysis**:
- **Isolation Forest-only (`fn=2`)** missed two moderate anomalies that deterministic rules recovered (`fn: 2 -> 0`, raising recall from `0.9444` to `1.0000`).
- **False positives (`fp=2` on Hybrid)** came from legitimate large institutional block trades overlapping elevated rule thresholds.
- **Borderline structuring robustness test**: On synthetic sub-threshold anomalies (`self_trade_ratio=0.34`, `OTT=9.5`, `velocity=11`), ML-only achieved `F1=0.9793`, whereas Hybrid (`0.55 * ml_score` with 0 rules triggered, max `55.0 < 60.0`) scored `F1=0.6486`. Raising the pure-ML contribution or adding a high-ML floor (`ml_score >= 85`) is noted on the roadmap.

---

## 6. API, Authentication & Database Design

### Endpoints (`/api/v1` + Health)
| Method & Path | Roles Allowed | Purpose |
| :--- | :--- | :--- |
| `GET /health` | Public | DB + preloaded AI model status check |
| `POST /api/v1/auth/login` | Public | Issue HS256 JWT token + log `USER_LOGIN` |
| `GET /api/v1/auth/me` | `viewer`, `analyst`, `admin` | Current authenticated user profile |
| `GET /api/v1/auth/users` | `analyst`, `admin` | List registered users |
| `POST /api/v1/auth/users` | `admin` | Create new user |
| `POST /api/v1/live-trades` | `analyst`, `admin` | Ingest & score a single live trade |
| `POST /api/v1/transactions/upload` | `analyst`, `admin` | Bulk `.csv` ingestion (`<=5 MB`, `<=5,000` rows) |
| `GET /api/v1/transactions` | `viewer`, `analyst`, `admin` | Filterable, paginated transaction history |
| `GET /api/v1/transactions/export` | `viewer`, `analyst`, `admin` | Formula-safe CSV export |
| `GET /api/v1/transactions/{id}` | `viewer`, `analyst`, `admin` | Full trade details & explainable risk breakdown |
| `GET /api/v1/analytics/overview` | `viewer`, `analyst`, `admin` | KPIs, risk distribution, top rules, model metrics |
| `GET /api/v1/investigations` | `viewer`, `analyst`, `admin` | List investigation cases |
| `POST /api/v1/investigations` | `analyst`, `admin` | Open investigation case |
| `PATCH /api/v1/investigations/{id}` | `analyst`, `admin` | Update status, priority, notes, or assignee |
| `GET /api/v1/audit-logs` | `analyst`, `admin` | Query operational & security audit trail |

### Database Schema (`alembic/versions/0001_initial_schema.py`)
- `users`: `id`, `username` (unique), `email` (unique), `hashed_password` (PBKDF2-HMAC-SHA256, 260k iterations), `role`, `is_active`, `created_at`
- `transactions`: `id`, `external_trade_id` (unique), `account_id`, `symbol`, `asset_class`, `side`, `quantity`, `price`, `reference_price`, `notional_value`, `counterparty`, `jurisdiction`, `trade_timestamp`, feature columns, `ml_score`, `rule_score`, `hybrid_score`, `risk_level`, `is_anomaly`, `model_version`, `explanations_json`, `features_json`, `source`, `ingested_by_id` (FK), `created_at`
- `investigations`: `id`, `transaction_id` (FK cascade), `status`, `priority`, `title`, `notes`, `assigned_to_id` (FK), `created_by_id` (FK), `created_at`, `updated_at`
- `audit_logs`: `id`, `actor_id` (FK), `actor_username`, `action`, `resource_type`, `resource_id`, `details_json`, `created_at`

---

## 7. Dashboard Screenshots

| Login & Health Check | Overview & Risk Benchmark |
| :---: | :---: |
| ![Login](docs/screenshots/01_login.png) | ![Overview](docs/screenshots/02_overview.png) |
| **Live Monitor & CSV Upload** | **Explainable Anomaly Modal** |
| ![Monitor and Upload](docs/screenshots/03_monitor_upload.png) | ![Anomaly Modal](docs/screenshots/04_anomaly_modal.png) |
| **Filtered Transactions** | **Investigations & Audit Trail** |
| ![Transactions](docs/screenshots/05_transactions.png) | ![Investigations](docs/screenshots/06_investigations.png) |

---

## 8. Installation & Running Locally

### Prerequisites
- Docker `29+` and Docker Compose `v2+` (or Python `3.12+` with `uv`, Node `22+` with `pnpm` for local dev)
- Free host ports `6680` (frontend) and `9999` (backend)

### Environment Variables (`.env.example`)
Generate a gitignored `.env` with strong cryptographic secrets:
```bash
./scripts/init_local_env.sh
```
Key variables: `APP_ENV` (`production` enforces non-default `JWT_SECRET_KEY` >= 32 chars and non-default bootstrap passwords), `DATABASE_URL`, `JWT_SECRET_KEY`, `CORS_ORIGINS` (`http://localhost:6680,http://127.0.0.1:6680`), `SEED_DEFAULT_USERS`, and `BOOTSTRAP_*_PASSWORD`.

### Start with Docker Compose
```bash
docker compose up -d --build
```
- **Frontend Dashboard**: `http://localhost:6680`
- **Backend Health**: `http://localhost:9999/health`
- **Swagger / OpenAPI Docs**: `http://localhost:9999/docs`

*(View locally generated bootstrap passwords in your terminal via `grep '^BOOTSTRAP_.*_PASSWORD=' .env`.)*

---

## 9. Testing & Benchmark Commands

```bash
# Backend lint + unit/API/security/migration/property tests
cd backend
.venv/bin/ruff check app tests
.venv/bin/pytest -v

# Frontend typecheck, production build, Vitest, and Playwright E2E (against port 6680)
cd ../frontend
pnpm build
pnpm test
pnpm test:e2e

# Reproducible AI evaluation & microbenchmarks
cd ..
backend/.venv/bin/python benchmarks/run_model_eval.py
backend/.venv/bin/python benchmarks/run_inference_bench.py
backend/.venv/bin/python benchmarks/run_bulk_upload_bench.py
backend/.venv/bin/python benchmarks/run_load_suite.py
```

---

## 10. Performance Benchmarks & Scalability Analysis

Measured on **13th Gen Intel Core i7-13620H (16 logical CPUs), 15.27 GiB RAM, 1 Uvicorn worker**. Full artifacts live in [`benchmarks/`](benchmarks/benchmark_report.md).

### Inference & Bulk CSV Upload
- **Warm Single-Trade Inference (`N=2,000`)**: `mean = 10.21 ms`, `p95 = 10.36 ms`, `p99 = 10.58 ms` (`97.98 TPS` single-core), where `IsolationForest.decision_function` accounts for `9.80 ms` (`96%`).
- **5,000-Row CSV Upload**: Improved from `63.6971s` (`78.50 rows/s`) to **`10.2178s` (`489.34 rows/s`, 6.2x faster)** via vectorized independent batch scoring (`predict_batch_independent`), with container RAM peaking at `220.0 MiB`.

### API Concurrency (`fix/qa-defects-and-perf`)
| Workload | Max Tested Users | Error Rate | Verified Peak RPS / TPS | p50 / p95 at 10 Users |
| :--- | :---: | :---: | :---: | :---: |
| Read (`transactions`/`overview`/`investigations`) | 100 | 0.0% | 63.29 RPS (`u=10`) / 41.96 RPS (`u=100`) | 84 ms / 290 ms |
| Write (`POST /live-trades`) | 100 | 0.0% | 30.80 TPS (`u=10`) / 28.70 TPS (`u=100`) | 250 ms / 430 ms |
| Mixed (70% Read / 30% Write) | 100 | 0.0% | 37.10 RPS (`u=25`) / 35.49 RPS (`u=100`) | 150 ms / 570 ms |
| Auth (`POST /auth/login`) | 25 | 0.0% | 64.84 RPS (`u=25`) | 130 ms / 150 ms |
| Bulk (`50`-row CSV uploads) | 5 | 0.0% | 8.16 batches/s (`408 rows/s`) | 520 ms / 650 ms (`u=5`) |

### Scalability Assessment
- **Verified Capacity**: Single Uvicorn + SQLite WAL instance handles up to **100 concurrent clients with 0.0% errors** (`35.49 RPS` mixed, `378.5 MiB` soak RAM), with latency rising past ~25 users due to single-worker GIL contention and `GET /analytics/overview` JSON scanning.
- **Estimated Capacity (Multi-Worker)**: Adding 4 Uvicorn workers + PostgreSQL on this host is estimated (not yet load-tested) to scale stateless reads/inference ~`3–4x`.
- **Future Capacity (`100` / `500` / `1,000` Concurrent Clients)**:
  - **100+ clients (<200ms p95)**: Pre-aggregate overview KPIs + run 2–4 backend replicas behind Nginx.
  - **500 clients**: Migrate SQLite → PostgreSQL + PgBouncer, move large CSV jobs to background workers, and optimize/compile tree scoring (e.g., ONNX/Treelite).
  - **1,000+ clients**: Stateless horizontal API replicas behind a load balancer, read replicas for history/analytics, and shared artifact storage.

---

## 11. Security Controls & Known Limitations

### Security Controls
- Fail-closed production configuration (`APP_ENV=production` rejects default/short `JWT_SECRET_KEY` and default bootstrap passwords).
- PBKDF2-HMAC-SHA256 (`260,000` iterations, 16-byte random salt) and server-side RBAC on every protected route.
- Streaming 64 KB CSV upload byte limit (`413`), row cap (`5,000`), duplicate/unknown header rejection, NUL byte & `csv.Error` handling (`400`), finite float bounds, parameterized SQLAlchemy queries, security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`), and formula-injection neutralization on CSV export.

### Known Limitations & Roadmap
- **Single-replica availability**: Restarting the backend container under active load incurs a `~8s` downtime window (`7.994s` measured to `/health` `200 OK`).
- **Synthetic training data**: Production deployments must retrain offline on real historical trade data.
- **OWASP ZAP**: Automated dynamic scanner was not installed (`NOT TESTED`), though OWASP ASVS / API Security Top 10 checks were verified via `test_security.py` and independent Codex code reviews.
- **Roadmap**: PostgreSQL migration profile, async CSV job queue for `>5,000` row files, pre-aggregated analytics table, high-ML anomaly floor calibration, and automated ZAP CI scanning.
