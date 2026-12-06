# Trade Sentinel AI (`trade-investigation-platform`)

A hardened, local-first financial trade surveillance and anomaly investigation platform combining an offline-trained **Isolation Forest** anomaly detector with deterministic surveillance rules, explainable risk attribution, RBAC-protected FastAPI APIs, login brute-force rate limiting, SQLite WAL persistence, and a React/TypeScript operational dashboard.

> **Release `v1.0.0`** — Independently audited (`benchmarks/final_independent_audit.md`), security-scanned with **OWASP ZAP** (`0` High/Critical/FAIL alerts), soak-tested for **15 minutes (`61,271` requests, `0.0%` errors)**, and evaluated on both synthetic surveillance splits and **284,807 real-world transactions** (`OpenML #1597`, DbCL v1.0).

---

## 1. Project Overview & Problem Statement

Financial trading desks and compliance teams must flag suspicious activity—such as wash trading, spoofing bursts, fat-finger blocks, offshore off-hours trades, and subtle multi-signal structuring—without retraining models on live traffic or surfacing opaque "black-box" scores. **Trade Sentinel AI** solves this with:

- **Stateless online inference**: A persisted `StandardScaler` + `IsolationForest` bundle is loaded once at startup and scores every incoming trade independently (`O(1)` per-trade memory, zero batch-dependent percentiles, zero historical rescoring).
- **Non-suppressive hybrid scoring (`Policy D4`)**: Combines calibrated ML anomaly scores (`0–100`), deterministic financial rules, asset/jurisdiction context calibration, and an ML preservation floor (`effective_ml >= 65.0`) so pure-ML multivariate anomalies are never drowned out by zero rule scores.
- **Unified ingestion**: Single live trades (`POST /api/v1/live-trades`) and CSV batches (`POST /api/v1/transactions/upload`, up to `5,000` rows / `5 MB`) flow through one `AnalysisService` pipeline.
- **Triage & audit lifecycle**: Analysts investigate flagged trades (`open` -> `in_review` -> `escalated` -> `resolved_confirmed` / `resolved_false_positive`) backed by an immutable audit trail and formula-safe CSV export.

---

## 2. Key Capabilities & Verification Matrix

| Capability | Implementation | Verification Evidence |
| :--- | :--- | :--- |
| Live Trade Ingestion (`POST /api/v1/live-trades`) | Unified `AnalysisService` + SQLite WAL pool | Pytest API/concurrency + Locust `u=1..100` (`0.0%` err) |
| Bulk CSV Upload (`POST /api/v1/transactions/upload`) | Streaming `5 MB` / `5,000`-row cap + vectorized ML batch | `10.22s` for `5,000` rows (`6.2x` speedup); adversarial & `413` tests |
| Non-Suppressive Hybrid AI (`iforest-v1.0.0`) | `Policy D4` + z-score & rule explanations | `model_evaluation.json` + structuring `F1 = 0.9799` |
| Auth, RBAC & Brute-Force Protection | PBKDF2-SHA256 (`260k` iters), HS256 JWT, per-IP/username `429` | `test_security.py` (`7/7`), constant-work anti-enumeration, live burst probe |
| O(1) Analytics Overview | Covering index + `rule_trigger_counts` (`0002_analytics_summary`) | `analytics_optimization.json` + live `p50 = 120 ms` under 25-user soak |
| Investigations & Audit Logs | RBAC triage workflows + concurrent WAL safety | `test_investigation_concurrency.py` (24 cases + 16 live trades parallel) |
| React/Vite/TS Dashboard & Hardened Nginx | Strict `script-src 'self'` CSP, security headers | `tsc`, `vite build`, Vitest (`2/2`), Playwright E2E, OWASP ZAP (`64 PASS`) |

---

## 3. Architecture & Engineering Flows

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

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for sequence diagrams, database ERD, and scaling topology.

---

## 4. AI/ML Evaluation & Real-World Dataset Findings

### Synthetic Trade Surveillance (`benchmarks/model_evaluation.json`, `benchmarks/scoring_policy_validation.json`)
> **Important Disclosure**: The synthetic dataset (`3,000` trades, `seed=42`, `6%` anomaly rate; `1,800` train / `600` val / `600` held-out test, zero ID overlap) evaluates behavior on synthetic manipulation scenarios and **must not be cited as real-world institutional fraud accuracy**.

| Strategy (Held-Out Test `n=600`, `36` Anomalies) | Threshold | TP | TN | FP | FN | Precision | Recall | F1 | FPR | ROC-AUC | PR-AUC |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Isolation Forest Only | `62.0` | 34 | 563 | 1 | 2 | 0.9714 | 0.9444 | 0.9577 | 0.0018 | 0.9996 | 0.9943 |
| Deterministic Rules Only | `30.0` | 36 | 562 | 2 | 0 | 0.9474 | 1.0000 | 0.9730 | 0.0035 | 1.0000 | 1.0000 |
| **Remediated Hybrid (`Policy D4`)** | **`60.0`** | **36** | **561** | **3** | **0** | **0.9231** | **1.0000** | **0.9600** | **0.0053** | **1.0000** | **0.9992** |

- **Sub-Threshold Structuring Recovery (`wash=0.34, OTT=9.5, vel=11, cp=0.62, HK`)**: Previously suppressed (`hybrid_score = 44.57 < 60.0`, `F1 = 0.6486`) because deterministic rules scored `0`. Validation-selected **`Policy D4`** (`effective_ml >= 65.0` preservation with `0.95` crypto guard) restored Hybrid F1 to **`0.9799`**.

### Real-World Public Dataset Evaluation (`benchmarks/real_world_evaluation.json`)
- **Dataset**: Credit Card Fraud Detection (`MLG-ULB & Worldline`, OpenML `#1597`, **Database Contents License DbCL v1.0**, `284,807` transactions, `492` frauds = `0.1727%`).
- **Zero-Shot Transfer (`iforest-v1.0.0`, `Amount`-only mapped)**: `ROC-AUC = 0.5778`, `Recall = 0.1467` (confirming domain-specific market-microstructure models cannot transfer blindly without `V1..V28` features).
- **Chronological 29-Feature Pipeline Validation** (`60%` train / `20%` val / `20%` held-out future `n=56,962`, `75` frauds): Unsupervised `StandardScaler + IsolationForest` achieved **`ROC-AUC = 0.9520`** (`Recall = 0.5600` at `0.85%` FPR, `Precision = 0.0802`, `PR-AUC = 0.0526` due to extreme `0.13%` class imbalance).

---

## 5. Dashboard Screenshots

| Login & Health Check | Overview & Risk Analytics |
| :---: | :---: |
| ![Login](docs/screenshots/01_login.png) | ![Overview](docs/screenshots/02_overview.png) |
| **Live Monitor & CSV Upload** | **Explainable Anomaly Modal** |
| ![Monitor and Upload](docs/screenshots/03_monitor_upload.png) | ![Anomaly Modal](docs/screenshots/04_anomaly_modal.png) |
| **Filtered Transactions** | **Investigations & Audit Trail** |
| ![Transactions](docs/screenshots/05_transactions.png) | ![Investigations](docs/screenshots/06_investigations.png) |

---

## 6. Installation & Running Locally

### Prerequisites
- Docker `29+` and Docker Compose `v2+` (or Python `3.12+` + `uv`, Node `22+` + `pnpm`)
- Free host ports **`6680`** (frontend) and **`9999`** (backend)

### Quickstart
```bash
# 1. Generate gitignored .env with cryptographic JWT secret and bootstrap passwords
./scripts/init_local_env.sh

# 2. Build and start containers (automatically runs Alembic migrations up to 0002_analytics_summary)
docker compose up -d --build

# 3. Open UI & Docs
# Frontend Dashboard: http://localhost:6680
# Swagger / OpenAPI:  http://localhost:9999/docs
# Health Endpoint:    http://localhost:9999/health
```
*(Inspect locally generated demo passwords via `grep '^BOOTSTRAP_.*_PASSWORD=' .env`. Configurable rate-limit settings live in [`.env.example`](.env.example).)*

---

## 7. Verification, Benchmarks & Security Commands

```bash
# Backend static lint + full 29-test suite (AI, security/rate-limit, concurrency, migrations, Hypothesis)
cd backend && .venv/bin/ruff check app tests alembic/versions/0002_analytics_summary.py && .venv/bin/pytest -v

# Frontend strict TypeScript build, Vitest unit tests, and Playwright E2E against :6680
cd ../frontend && pnpm build && pnpm test && pnpm test:e2e

# Reproducible benchmark & security suites
cd ..
backend/.venv/bin/python benchmarks/eval_scoring_policies.py
backend/.venv/bin/python benchmarks/run_model_eval.py
backend/.venv/bin/python benchmarks/run_load_suite.py
backend/.venv/bin/python benchmarks/run_soak_test.py --duration 900 --users 25
backend/.venv/bin/python benchmarks/run_real_world_eval.py
```

---

## 8. Performance, Soak & Scalability Summary

Measured on **Intel Core i7-13620H (16 logical CPUs), 15.27 GiB RAM, 1 Uvicorn worker**. Full telemetry lives in [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) and [`benchmarks/`](benchmarks/).

- **Single-Trade Inference (`N=2,000`)**: `mean = 10.21 ms`, `p99 = 10.58 ms` (`97.98 TPS` single-core).
- **Bulk CSV (`5,000` rows)**: `10.22s` (`489.34 rows/s`, **6.2x speedup** via `predict_batch_independent`).
- **Analytics Overview (`0002_analytics_summary`)**: Internal 50k-row `p99` reduced from `43.85 ms -> 15.28 ms`; live 25-user mixed-load `p50` reduced from `1,600–3,300 ms -> 120.0 ms`.
- **Verified API Concurrency (`u=1..100`)**: **0.0% errors** up to 100 concurrent clients (`105.84 RPS` read peak, `36.69 TPS` write peak, `65.99 RPS` mixed peak).
- **15-Minute Extended Mixed Soak (`u=25`, `902.79s`)**: **`61,271` requests**, `67.87 RPS`, **`0` errors (`0.0%`)**, `0` lock/traceback logs, `113 -> 113` FDs, zero latency drift (`p99` `777ms -> 728ms`). Exposed continuous-read SQLite WAL starvation (`1,236.01 MB` WAL growth), mitigated via `PRAGMA journal_size_limit=67108864` (`64 MB`) + documented PostgreSQL scaling path.
- **Capacity Classification**:
  - *Verified*: Single Uvicorn + SQLite WAL sustains `<= 100` concurrent mixed clients with `0%` errors and `~68 RPS` sustained over 15 minutes.
  - *Estimated*: Multi-worker Uvicorn (`4` workers) + PostgreSQL 16 + Redis rate-limit store projected (untested on this host) to scale read/stateless scoring `3–4x`.
  - *Proposed (`500–1,000` clients)*: PostgreSQL + PgBouncer, Redis login rate limiting, async CSV worker queue (`>5,000` rows), and compiled Treelite/ONNX tree scoring.

---

## 9. Security Controls & Independent Audit

- **OWASP ZAP Scans (`benchmarks/zap_report.md`)**: Executed live via `ghcr.io/zaproxy/zaproxy:stable`: frontend baseline **`64 PASS / 0 FAIL`**, backend OpenAPI active+passive **`119 PASS / 0 FAIL`**.
- **Brute-Force & Anti-Enumeration**: Constant-work PBKDF2 dummy hashing + per-IP (`20/60s`) and per-username (`10/60s`) sliding windows (`HTTP 429`, `Retry-After`). *(In-memory counters are per worker process.)*
- **Additional Documentation**: [`docs/CASE_STUDY.md`](docs/CASE_STUDY.md) · [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) · [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) · [`docs/DEMO_STORYBOARD.md`](docs/DEMO_STORYBOARD.md) · [`benchmarks/final_independent_audit.md`](benchmarks/final_independent_audit.md) · [`CHANGELOG.md`](CHANGELOG.md) · [`LICENSE`](LICENSE).
