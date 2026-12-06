# Trade Sentinel AI — Benchmark & QA Engineering Report

## 1. Test Environment
- **Host CPU**: 13th Gen Intel Core i7-13620H (16 logical CPUs)
- **Host RAM**: 15.27 GiB (`16,397,983,744` bytes)
- **OS**: Linux (`Omarchy` / Arch Linux, `glibc 2.44`)
- **Python**: `3.12.16` (host `.venv` & `python:3.12-slim` container)
- **Docker**: `29.9.2` / Docker Compose `5.6.1`
- **Backend Configuration**: 1 Uvicorn worker, FastAPI, SQLAlchemy 2.0 + SQLite WAL, `IsolationForest(n_estimators=200, max_samples=512, contamination=0.06, random_state=42)`

---

## 2. Defects Discovered, Reproduced, and Fixed (`fix/qa-defects-and-perf`)

| ID | Severity | Component | Problem Reproduced | Root Cause | Fix & Regression Verification |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **DEFECT-01** | Medium | `backend/app/core/security.py` | `sanitize_csv_cell("\n=CMD")` returned `"\n=CMD"` unquoted | `lstrip(" ")` stripped only spaces, missing `\n`/`\v`/`\f` | Strip `" \t\r\n\v\f"` before prefix check (`test_csv_formula_injection_neutralization`) |
| **DEFECT-02** | Medium | `backend/app/services/analysis_service.py` | CSV with `>128 KB` field returned `HTTP 500`; `\x00` NUL bytes accepted | `csv.Error` uncaught; no `\x00` guard | Reject `\x00` and catch `csv.Error` as `InvalidCsvError` -> `HTTP 400` (`test_csv_invalid_structures_and_encodings`) |
| **DEFECT-03** | Low | `backend/app/services/analysis_service.py` | Duplicate CSV header (`external_trade_id,external_trade_id,...`) returned `201` and silently overwrote column values | `reader.fieldnames` collapsed into `set` before duplicate check | Check `len(header_list) != len(set(header_list))` and assign stripped `reader.fieldnames` (`HTTP 400`) |
| **DEFECT-04** | High | `backend/app/db/session.py`, `backend/app/api/deps.py` | `QueuePool limit (5+10)` timeouts at `u=100` (`100%` error) and `2.99%` `database is locked` errors at `u=50` writers | Default `QueuePool(15)` < 40 AnyIO threads + `get_current_user` left SQLite `SHARED` lock open before `INSERT` (`SHARED->RESERVED` deadlock) | Sized SQLite file pool (`30+45`), `busy_timeout=15000`, and isolated auth read via `db.merge(user, load=False)` -> **0.0% errors** at `u=100` |

---

## 3. AI/ML Evaluation (`benchmarks/model_evaluation.json`)

> **Dataset Disclosure**: Evaluated on a reproducible synthetic trade surveillance dataset (`3,000` samples, `60/20/20` stratified split = `1,800` train / `600` validation / `600` held-out test, `seed=42`, `6%` anomaly rate). Zero ID overlap across splits; scaler (`1,800` samples seen) and Isolation Forest fitted strictly on train; threshold (`62.0`) tuned on validation only. **These synthetic benchmark metrics must not be interpreted as real-world institutional fraud accuracy.**

### Held-Out Test Comparison (`n = 600`, `36` anomalies)

| Model / Strategy | Threshold | TP | TN | FP | FN | Precision | Recall | Specificity | F1 | FPR | FNR | ROC-AUC | PR-AUC |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Isolation Forest Only** | 62.0 | 34 | 563 | 1 | 2 | 0.9714 | 0.9444 | 0.9982 | 0.9577 | 0.0018 | 0.0556 | 0.9996 | 0.9943 |
| **Deterministic Rules Only** | 30.0 | 36 | 562 | 2 | 0 | 0.9474 | 1.0000 | 0.9965 | 0.9730 | 0.0035 | 0.0000 | 1.0000 | 1.0000 |
| **Deterministic Rules Only** | 60.0 | 32 | 564 | 0 | 4 | 1.0000 | 0.8889 | 1.0000 | 0.9412 | 0.0000 | 0.1111 | 1.0000 | 1.0000 |
| **Hybrid Scoring (Production)** | 60.0 | 36 | 562 | 2 | 0 | 0.9474 | 1.0000 | 0.9965 | 0.9730 | 0.0035 | 0.0000 | 1.0000 | 1.0000 |

### Robustness Highlights
- **Class Imbalance (`1%` to `30%` anomaly rate)**: Hybrid F1 stayed between `0.9600` (`6%`) and `1.0000` (`1%`, `30%`).
- **Noisy Features**: Isolation Forest-only F1 dropped from `0.9577` to `0.8642`; Hybrid retained `0.9730`.
- **Missing Optional Fields** (required columns only): Both dropped sharply (`ML F1 = 0.4063`, `Hybrid F1 = 0.4800`) because velocity, OTT ratio, and self-trade ratio default to baseline values.
- **Unseen Borderline Structuring** (`wash=0.34`, `OTT=9.5`, `vel=11` — all just below rule cutoffs): `ML-only` caught them (`F1 = 0.9793`), whereas `Hybrid` (`0.55 * ml_score + 0.45 * 0` when 0 rules fire) scored at most `55.0 < 60.0` (`F1 = 0.6486`). Preserved current scoring contract per change-control policy; documented as a future calibration improvement.

---

## 4. Model Inference Performance (`benchmarks/inference_performance.json`)

- **Cold Start**: Model load `1,139.30 ms`, first single prediction `23.45 ms`.
- **Warm Single-Trade Inference (`N = 2,000` calls)**:

| Stage | Mean (ms) | Median (ms) | p95 (ms) | p99 (ms) |
| :--- | :---: | :---: | :---: | :---: |
| Feature Extraction | 0.0363 | 0.0389 | 0.0440 | 0.0473 |
| StandardScaler Transform | 0.2027 | 0.1995 | 0.2274 | 0.2439 |
| IsolationForest `decision_function` | 9.7975 | 9.7712 | 10.0267 | 10.2264 |
| Deterministic Rules + Hybrid Eval | 0.0373 | 0.0372 | 0.0488 | 0.0574 |
| **End-to-End Single Trade** | **10.2064** | **10.1719** | **10.3622** | **10.5795** |

- **Single-Core Warm Throughput**: `97.98 TPS` (`99.7%` single-core CPU, RSS `38.66 MB -> 135.46 MB`).

---

## 5. CSV Bulk Upload Benchmark (`benchmarks/bulk_upload_results.json`)

Profiling (`cProfile`) showed `89.7%` of baseline 500-row CSV CPU time (`13.67s / 15.24s`) came from `sklearn`/`joblib.Parallel` dispatching 200 trees once per row. Implementing `ModelPredictor.predict_batch_independent` (vectorized `decision_function` across validated rows, bit-for-bit identical per-row scores, zero cross-row statistics) delivered a **6.2x speedup** at 5,000 rows:

| Rows | File Size | Baseline Time | Optimized Time | Speedup | Accepted | Rejected | Container RAM (After) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | 275 B | 0.0184s | 0.0561s | — | 1 | 0 | 131.4 MiB |
| 10 | 1.09 KB | 0.1326s | 0.0552s | 2.4x | 10 | 0 | 144.3 MiB |
| 100 | 9.45 KB | 1.2829s | 0.1967s | **6.5x** | 100 | 0 | 163.3 MiB |
| 1,000 | 94.89 KB | 12.7342s | 2.4983s | **5.1x** | 1,000 | 0 | 176.3 MiB |
| 5,000 | 478.10 KB | 63.6971s | **10.2178s** | **6.2x** | 5,000 | 0 | 220.0 MiB |
| 10,000 | 966.87 KB | 0.0449s (`413`) | 0.0702s (`413`) | — | 0 | 10,000 | 229.6 MiB |

---

## 6. API Load, Stress & Scalability (`benchmarks/api_performance.json`, `benchmarks/scalability_results.json`)

Post-fix Locust measurements against `http://127.0.0.1:9999` (1 Uvicorn worker, ~21.5k+ rows in SQLite WAL):

| Workload | Users | Successful RPS | p50 (ms) | p95 (ms) | p99 (ms) | Error Rate |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Read (`transactions`/`overview`/`investigations`) | 1 | 17.04 | 14 | 43 | 120 | 0.0% |
| Read | 10 | 63.29 | 84 | 290 | 370 | 0.0% |
| Read | 50 | 49.94 | 720 | 1,800 | 1,900 | 0.0% |
| Read | 100 | 41.96 | 1,900 | 3,300 | 3,600 | 0.0% |
| Write (`POST /live-trades`) | 1 | 13.71 | 33 | 39 | 42 | 0.0% |
| Write | 10 | 30.80 | 250 | 430 | 630 | 0.0% |
| Write | 50 | 27.34 | 720 | 3,100 | 5,000 | 0.0% |
| Write | 100 | 28.70 | 2,100 | 4,900 | 6,900 | 0.0% |
| Mixed (70% Read / 30% Write) | 25 | 37.10 | 480 | 1,700 | 1,900 | 0.0% |
| Mixed | 100 | 35.49 | 2,100 | 3,900 | 4,300 | 0.0% |
| Mixed Soak (20.46s) | 25 | 34.60 | 490 | 1,800 | 1,900 | 0.0% |
| Auth (`POST /auth/login`) | 25 | 64.84 | 300 | 430 | 520 | 0.0% |
| Bulk (`50`-row CSV uploads) | 5 | 8.16 (`408 rows/s`) | 520 | 650 | 737 | 0.0% |

- **Controlled Restart Under Load** (10 mixed users during `docker compose restart backend`): `/health` recovered to `200 OK` in **7.994s** (single-replica connections dropped during restart window as expected).

### Scalability Classification
- **A. Verified Capacity (Measured)**: Up to **100 concurrent clients** with **0.0% errors** (`41.96 RPS` read, `28.70 TPS` write, `35.49 RPS` mixed), `489.34 rows/s` on 5,000-row CSV uploads, `378.5 MiB` peak backend RAM under soak. Latency degrades past `~25` concurrent users due to single-worker GIL + `GET /analytics/overview` deserializing up to 500 JSON blobs (`p50=1,600ms` at 25 users).
- **B. Estimated Capacity (Extrapolated, Not Load-Tested)**: Adding 4 Uvicorn workers on the 16-CPU host with PostgreSQL would scale reads/stateless ML inference roughly `3–4x` (`~160–240 read RPS`, `~90–120 write TPS`), while SQLite single-writer serialization would limit multi-worker write scaling without PostgreSQL.
- **C. Future Capacity (Architectural Changes Needed)**:
  - **100 concurrent clients (<200ms p95)**: Pre-aggregate overview KPIs / cache rule counts + run 2–4 backend replicas behind Nginx.
  - **500 concurrent clients**: Migrate SQLite -> PostgreSQL (connection pooling via PgBouncer), externalize `predict_batch_independent` / ONNX or C-compiled scoring, offload large CSV ingestion to async worker queue (e.g., Celery/ARQ + Redis).
  - **1,000+ concurrent clients**: Horizontal stateless API replicas behind load balancer, read replicas for analytics/history queries, dedicated batch ingestion workers, and shared read-only model artifact store.
