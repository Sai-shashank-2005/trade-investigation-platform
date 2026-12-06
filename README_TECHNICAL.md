# Trade Sentinel AI (`trade-investigation-platform`) — Technical Reference

> **New to this project?** Read [README.md](README.md) first for a beginner-friendly walkthrough.

A hardened, local-first financial trade surveillance and anomaly investigation platform combining an offline-trained **Isolation Forest** anomaly detector with deterministic surveillance rules, explainable risk attribution, RBAC-protected FastAPI APIs, login brute-force rate limiting, SQLite WAL persistence, and a React/TypeScript operational dashboard.

> **Release `v1.0.0`** — Independently audited ([`final_independent_audit.md`](benchmarks/final_independent_audit.md), [`PRE_RELEASE_AUDIT.md`](docs/PRE_RELEASE_AUDIT.md)), dynamically scanned with **OWASP ZAP** (`0` High/Critical/FAIL findings), soak-tested for **15 minutes (`61,271` requests, `0.0%` errors)**, and evaluated on both synthetic surveillance splits and **284,807 real-world transactions** (`OpenML #1597`, DbCL v1.0).

---

## 1. Project Overview & Core Problem

Financial trading desks and compliance analysts must detect anomalous activity—such as wash trading, spoofing bursts, fat-finger blocks, offshore off-hours trades, and subtle multi-signal structuring—without retraining models on live traffic, surfacing opaque "black-box" alerts, or requiring distributed infrastructure.

**Trade Sentinel AI** delivers:
- **Stateless online inference**: A persisted `StandardScaler` + `IsolationForest` artifact loads once at FastAPI startup and scores every incoming trade independently (`O(1)` per-trade memory, zero batch-dependent percentiles, zero historical rescoring).
- **Non-suppressive hybrid scoring (`Policy D4`)**: Combines calibrated ML anomaly scores (`0–100`), 8 deterministic domain rules, asset/jurisdiction context multipliers, and an ML preservation floor (`effective_ml >= 65.0`) so pure-ML detections are not diluted below threshold when deterministic rules score `0`.
- **Unified ingestion**: Both single live trades (`POST /api/v1/live-trades`) and CSV batches (`POST /api/v1/transactions/upload`, up to `5,000` rows / `5 MB`) invoke the exact same `AnalysisService` pipeline.
- **Investigation triage & auditability**: Role-scoped case lifecycle (`open` -> `in_review` -> `escalated` -> `resolved_confirmed` / `resolved_false_positive`), immutable audit logs, and formula-injection-safe CSV export.

---

## 2. System, AI & Deployment Architecture

### Application & Security Architecture
```mermaid
flowchart LR
    Browser["Operator Browser (http://localhost:6680)"] -->|Hardened Headers / CSP| Nginx["Frontend Container (Nginx 1.27 Alpine :5173)"]
    Nginx -->|"/api/* & /health"| API["Backend Container (FastAPI / Uvicorn :8000 -> :9999)"]
    API --> RL["SlidingWindowLoginLimiter (Per-IP & Per-Username)"]
    API --> Auth["Auth (PBKDF2 + HS256 JWT + RBAC)"]
    API --> Analysis["Unified AnalysisService"]
    Analysis --> ML["ModelPredictor (Isolation Forest + Scaler)"]
    Analysis --> Rules["RiskEngine (Policy D4 Hybrid)"]
    API --> Analytics["analytics_service (Covering Index + rule_trigger_counts)"]
    API --> DB[("SQLite WAL Volume (/data/sentinel.db)")]
    ML -.->|Startup Load| Artifacts[("Persisted Artifacts (.joblib + .json)")]
```

### Offline Training vs. Stateless Online Inference
```mermaid
flowchart TD
    subgraph Offline["Offline Training (Zero Test Leakage)"]
        DS["Disjoint Splits (60% Train / 20% Val / 20% Test)"] --> Fit["Fit StandardScaler + IsolationForest on Train Only"]
        Fit --> Cal["Derive Calibration Bounds (p5..p99.5) + Val Threshold (62.0)"]
        Cal --> Save["Persist model_bundle.joblib + model_metadata.json"]
    end
    subgraph Online["Online Stateless Inference"]
        Save -->|Loaded Once at Startup| Pred["ModelPredictor (predict_one / predict_batch_independent)"]
        Pred --> CalScore["Calibrated ML Score [0..100] + Feature Z-Scores"]
    end
```

### Bulk CSV Ingestion & Docker Runtime Topology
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
    BatchML --> Savepoint["Per-Row Savepoint INSERT + Rule Counter Upsert"]
    Savepoint --> Summary["201 Created (inserted, skipped_duplicates, failed_count, errors)"]
```

- **Frontend**: React `18.3`, TypeScript (`5.6`, strict mode), Vite `6.0`, Lucide React, Nginx `1.27-alpine` proxying `/api/*` and `/health` to backend.
- **Backend**: Python `3.12+`, FastAPI (`0.165` in `.venv`), Pydantic v2 (`2.14`), SQLAlchemy `2.1` + Alembic (`1.20`), PyJWT (`2.15`), Uvicorn (`0.55`).
- **Database**: SQLite WAL mode (`foreign_keys=ON`, `synchronous=NORMAL`, `busy_timeout=15000`, `journal_size_limit=67108864`, `QueuePool(30+45)`), migrations `0001_initial_schema` & `0002_analytics_summary`.
- **AI/ML**: `scikit-learn` (`IsolationForest(n_estimators=200, max_samples=512, contamination=0.06, random_state=42)` + `StandardScaler`), `numpy`, `joblib`.
- **QA & Security**: `pytest` (`8.4`), `hypothesis`, `ruff`, `vitest` (`2.1`), `@playwright/test` (`1.65`), `locust`, OWASP ZAP (`ghcr.io/zaproxy/zaproxy:stable`).

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for sequence diagrams, ERD schema, and scaling guidance.

---

## 3. Prerequisites

### Docker Workflow (Recommended Default)
- **Git** (`2.x+`)
- **Docker** (`29.9+` verified) & **Docker Compose** (`5.6+` / v2 CLI plugin)
- Free host ports **`6680`** (frontend) and **`9999`** (backend)

### Local Development & Test Tooling
- **Python** `3.12+` (verified with container `3.12.16` and host `uv 0.13.10` / Python `3.14.8` creating `.venv`)
- **Node.js** (`v24.22.3` verified; `20+` compatible) and **pnpm** (`9.15.4` verified) for frontend dev, Vitest, typecheck, and Playwright E2E

---

## 4. Quick Start (Docker Compose)

```bash
git clone https://github.com/Sai-shashank-2005/trade-investigation-platform.git
cd trade-investigation-platform
make setup
make up
```

Once healthy (`make health` or `make status`), open:
- **Frontend Dashboard**: `http://localhost:6680`
- **Backend API**: `http://localhost:9999` (`http://localhost:9999/health`)
- **API Documentation (Swagger / OpenAPI)**: `http://localhost:9999/docs`

*(View locally generated demo passwords without exposing them in Git via `grep '^BOOTSTRAP_.*_PASSWORD=' .env`.)*

---

## 5. Make Commands Reference

All workflows are exposed through the root [`Makefile`](Makefile):

| Command | Description |
| :--- | :--- |
| `make help` | Show available commands grouped by category |
| `make check` | Verify Docker, Docker Compose, running daemon, `.env`/`.env.example`, and Compose config |
| `make doctor` | Run full diagnostic across Git, Docker, Python, `uv`, Node, `pnpm`, ports, and `.venv`/`node_modules` |
| `make setup` | Check tools, generate missing `.env` safely, install backend & frontend deps, and validate Compose |
| `make install` | Idempotently create `backend/.venv` + install Python `[dev]` deps and `frontend` `pnpm` lockfile deps |
| `make env` | Create gitignored `.env` via `./scripts/init_local_env.sh` if missing (never overwrites existing `.env`) |
| `make up` | Build and start Docker Compose stack in background (preserves persistent `sentinel_data` volume) |
| `make down` | Stop containers cleanly while preserving `.env` and persistent database volumes |
| `make restart` | Restart running Docker Compose services |
| `make status` | Show Docker Compose container status and port bindings |
| `make logs` | Tail Docker Compose logs for all services |
| `make logs-backend` | Tail backend container logs |
| `make logs-frontend` | Tail frontend Nginx container logs |
| `make health` | Verify HTTP `200` on `http://127.0.0.1:9999/health` and `http://127.0.0.1:6680/` |
| `make build` | Build Docker images cleanly without starting containers |
| `make dev` | Run local FastAPI (`:9999`) and Vite (`:5173`) dev servers concurrently |
| `make dev-backend` | Run local Uvicorn with hot reload on port `9999` (targets local `backend/sentinel.db`) |
| `make dev-frontend` | Run Vite dev server on port `5173` (proxies `/api` to `127.0.0.1:9999`) |
| `make test` | Run backend `pytest` suite and frontend build + Vitest tests |
| `make test-backend` | Run backend `pytest -v` (`29` unit, API, security, migration, property & concurrency tests) |
| `make test-frontend` | Run frontend `tsc --noEmit && vite build` and Vitest component tests |
| `make test-e2e` | Run Playwright end-to-end browser test against live `http://127.0.0.1:6680` |
| `make lint` | Run backend Ruff linter and frontend TypeScript strict typecheck |
| `make db-upgrade` | Apply Alembic migrations up to `head` (targets local dev DB unless `DATABASE_URL` is set) |
| `make db-current` | Show current Alembic migration revision for local dev database |
| `make db-history` | Show full Alembic migration history |
| `make clean` | Remove safe generated caches (`__pycache__`, `.pytest_cache`, `dist`, `playwright-report`); preserves `.env`, DBs, and Docker volumes |

---

## 6. Local Development & Testing

```bash
# 1. One-time dependency & env setup
make setup

# 2. Option A: Full containerized stack (Nginx on :6680 + FastAPI on :9999)
make up && make health

# 3. Option B: Local hot-reload development (FastAPI on :9999 + Vite on :5173)
make dev-backend   # terminal 1 (runs Alembic upgrade head on backend/sentinel.db first)
make dev-frontend  # terminal 2 (proxies /api -> http://127.0.0.1:9999)

# 4. Run full quality gates
make lint
make test
make test-e2e      # requires Docker stack running on :6680 (`make up`)
```

Database migrations use Alembic (`backend/alembic/versions/`):
- `0001_initial_schema`: `users`, `transactions`, `investigations`, `audit_logs`
- `0002_analytics_summary`: covering index `ix_transactions_analytics_cover` + backfilled `rule_trigger_counts` summary table

---

## 7. AI Evaluation & Performance Benchmarks

### Synthetic Trade Surveillance (`benchmarks/model_evaluation.json`, `benchmarks/scoring_policy_validation.json`)
> **Important Disclosure**: The synthetic dataset (`3,000` trades, `seed=42`, `6%` anomaly rate; `1,800` train / `600` val / `600` held-out test, zero split ID overlap) evaluates behavior on synthetic manipulation scenarios and **must not be cited as real-world institutional fraud accuracy**.

| Strategy (Held-Out Test `n=600`, `36` Anomalies) | Threshold | TP | TN | FP | FN | Precision | Recall | F1 | FPR | ROC-AUC | PR-AUC |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Isolation Forest Only | `62.0` | 34 | 563 | 1 | 2 | 0.9714 | 0.9444 | 0.9577 | 0.0018 | 0.9996 | 0.9943 |
| Deterministic Rules Only | `30.0` | 36 | 562 | 2 | 0 | 0.9474 | 1.0000 | 0.9730 | 0.0035 | 1.0000 | 1.0000 |
| **Remediated Hybrid (`Policy D4`)** | **`60.0`** | **36** | **561** | **3** | **0** | **0.9231** | **1.0000** | **0.9600** | **0.0053** | **1.0000** | **0.9992** |

- **Sub-Threshold Structuring Recovery (`wash=0.34, OTT=9.5, vel=11, cp=0.62, HK`)**: Previously suppressed (`hybrid_score = 44.57 < 60.0`, `F1 = 0.6486`); validation-selected `Policy D4` restored Hybrid F1 to **`0.9799`**.

### Real-World Public Dataset Evaluation (`benchmarks/real_world_evaluation.json`)
- **Dataset**: Credit Card Fraud Detection (`MLG-ULB & Worldline`, OpenML `#1597`, **Database Contents License DbCL v1.0**, `284,807` transactions, `492` frauds = `0.1727%`).
- **Zero-Shot Transfer (`iforest-v1.0.0`, `Amount`-only mapped)**: `ROC-AUC = 0.5778`, `Recall = 0.1467` (confirms domain-specific market-microstructure models do not transfer without `V1..V28` features).
- **Chronological 29-Feature Pipeline Validation** (`60%` train / `20%` val / `20%` held-out future `n=56,962`, `75` frauds): `StandardScaler + IsolationForest` achieved **`ROC-AUC = 0.9520`** (`Recall = 0.5600` at `0.85%` FPR, `Precision = 0.0802`, `PR-AUC = 0.0526` under `0.13%` base rate).

### Inference, Concurrency & 15-Minute Soak (`docs/BENCHMARKS.md`)
- **Single-Trade Inference (`N=2,000`)**: `mean = 10.21 ms`, `p99 = 10.58 ms` (`97.98 TPS` single-core).
- **5,000-Row CSV Batch**: `10.22s` (`489.34 rows/s`, **6.2x speedup** via vectorized `predict_batch_independent`).
- **API Concurrency (`u=1..100`)**: `0.0%` errors across `read` (`105.84 RPS` peak), `write` (`36.69 TPS` peak), and `mixed` (`65.99 RPS` peak).
- **15-Minute Soak (`u=25`, `902.79s`)**: `61,271` requests (`67.87 RPS`, `0.0%` err, `0` lock errors, `113 -> 113` FDs, `GET /api/v1/analytics/overview` `p50 = 120.0 ms`). Observed continuous-read SQLite WAL growth (`1,236.01 MB`), mitigated via `PRAGMA journal_size_limit=67108864` (`64 MB`).

---

## 8. Dashboard Screenshots

| Login & Health Check | Overview & Risk Analytics |
| :---: | :---: |
| ![Login](docs/screenshots/01_login.png) | ![Overview](docs/screenshots/02_overview.png) |
| **Live Monitor & CSV Upload** | **Explainable Anomaly Modal** |
| ![Monitor and Upload](docs/screenshots/03_monitor_upload.png) | ![Anomaly Modal](docs/screenshots/04_anomaly_modal.png) |
| **Filtered Transactions** | **Investigations & Audit Trail** |
| ![Transactions](docs/screenshots/05_transactions.png) | ![Investigations](docs/screenshots/06_investigations.png) |

---

## 9. Security Controls & Limitations

- **Fail-Closed Secrets**: `APP_ENV=production` rejects short/default `JWT_SECRET_KEY` and default bootstrap passwords.
- **Auth & RBAC**: PBKDF2-HMAC-SHA256 (`260,000` iterations) + HS256 JWT + server-side `viewer`/`analyst`/`admin` RBAC + constant-work PBKDF2 probe mitigation on unknown usernames.
- **Rate Limiting**: Per-IP (`20/60s`) and per-username (`10/60s`) sliding-window limiter (`HTTP 429`, `Retry-After`). *Process-local in memory; multi-replica deployments require Redis or edge rate limiting.*
- **Input & Transport Hardening**: Streaming `5 MB` / `5,000`-row CSV caps, NUL/`csv.Error`/duplicate-header validation, formula-injection neutralization on export, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Permissions-Policy`, `Cross-Origin-Resource-Policy: same-site`, `server_tokens off`, and CSP (`script-src 'self'`).
- **Dynamic Scans**: Executed OWASP ZAP (`benchmarks/zap_report.md`) — Frontend `64 PASS / 0 FAIL`, Backend OpenAPI `119 PASS / 0 FAIL`. *Automated security scans and unit tests significantly reduce risk but cannot guarantee total security across all deployment environments or zero-day threats.*

---

## 10. Troubleshooting

| Symptom | Likely Cause | Fix |
| :--- | :--- | :--- |
| `ERROR: Docker daemon is not running or inaccessible` | Docker service stopped or user lacks socket permission | Start daemon (`sudo systemctl start docker`) or add user to `docker` group; verify with `make check` |
| Port `6680` or `9999` already bound | Existing app or stale container listening | Run `make doctor` to see active listeners, stop conflicting service or set `FRONTEND_PORT` / `BACKEND_PORT` |
| `ValueError: APP_ENV=production requires a strong JWT_SECRET_KEY` | Running Compose with incomplete `.env` | Run `make env` (or `./scripts/init_local_env.sh`) to generate strong gitignored secrets cleanly |
| `make setup` fails on `pnpm install --frozen-lockfile` | Missing `pnpm` or Node version mismatch | Install Node `20+` & `pnpm` (`corepack enable`), then rerun `make setup` |
| Alembic migration error (`table already exists` / stale local DB) | Out-of-sync manual local SQLite test file | Check `make db-current` & `make db-history`; never wipe Docker `/data/sentinel.db`—test migrations with `pytest tests/test_migrations.py` |
| Backend `/health` returns non-200 or `degraded` | Startup failure, missing artifacts, or migration error | Inspect `make logs-backend` and verify `backend/artifacts/model_bundle.joblib` exists |
| Frontend `http://localhost:6680` unavailable | Frontend container unhealthy or stopped | Check `make status` and `make logs-frontend`; run `make up` |
| Need full container diagnostics | Runtime error or slow DB lock investigation | Run `make logs` (or `make logs-backend` / `make logs-frontend`) and `make health` |

---

## 11. Documentation & Artifact Index

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — System boundaries, Hybrid `Policy D4` diagram, rate limiting, and ERD
- [`docs/CASE_STUDY.md`](docs/CASE_STUDY.md) — Root-cause engineering analysis across all 8 remediated defects
- [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) — Full AI, CSV, analytics scaling, soak, and real-world tables
- [`docs/DEMO_STORYBOARD.md`](docs/DEMO_STORYBOARD.md) — 3-minute live walkthrough script
- [`docs/FINAL_RELEASE_REPORT.md`](docs/FINAL_RELEASE_REPORT.md) — Release readiness scorecard (`v1.0.0`)
- [`docs/PRE_RELEASE_AUDIT.md`](docs/PRE_RELEASE_AUDIT.md) — Pre-publication Git, secret, dependency, and remote verification
- [`benchmarks/final_independent_audit.md`](benchmarks/final_independent_audit.md) — Independent `codex exec review` & GitNexus audit
- [`benchmarks/zap_report.md`](benchmarks/zap_report.md) — OWASP ZAP baseline & OpenAPI scan results
- [`CHANGELOG.md`](CHANGELOG.md) · [`LICENSE`](LICENSE)
