# Trade Sentinel AI — Reproducible Benchmark Compendium

Measured on **13th Gen Intel Core i7-13620H** (16 logical CPUs), **15.27 GiB RAM**, Linux (`glibc 2.44`), Python `3.12.16`, Docker `29.9.2`, **1 Uvicorn backend worker** with SQLite WAL.

---

## 1. AI/ML Detection & Robustness (`benchmarks/model_evaluation.json`, `benchmarks/scoring_policy_validation.json`)

> **Synthetic Benchmark Scope**: `3,000` synthetic trades (`seed=42`, `6.0%` anomalies, strict disjoint `1,800` train / `600` validation / `600` held-out test, zero split ID overlap).

### Held-Out Test Comparison (`n = 600`, `36` anomalies)
| Strategy | Threshold | TP | TN | FP | FN | Precision | Recall | F1 | FPR | ROC-AUC | PR-AUC |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Isolation Forest Only | 62.0 | 34 | 563 | 1 | 2 | 0.9714 | 0.9444 | 0.9577 | 0.0018 | 0.9996 | 0.9943 |
| Deterministic Rules Only | 30.0 | 36 | 562 | 2 | 0 | 0.9474 | 1.0000 | 0.9730 | 0.0035 | 1.0000 | 1.0000 |
| Deterministic Rules Only | 60.0 | 32 | 564 | 0 | 4 | 1.0000 | 0.8889 | 0.9412 | 0.0000 | 1.0000 | 1.0000 |
| **Remediated Hybrid (`Policy D4`)** | **60.0** | **36** | **561** | **3** | **0** | **0.9231** | **1.0000** | **0.9600** | **0.0053** | **1.0000** | **0.9992** |

### Sub-Threshold Structuring Recovery (`wash=0.34, OTT=9.5, vel=11, cp=0.62, HK`)
| Strategy | Pre-Hardening F1 | Post-Hardening F1 | Notes |
| :--- | :---: | :---: | :--- |
| Isolation Forest Only (`thresh=62.0`) | `0.9793` | `0.9793` | ML detects multivariate anomaly reliably |
| Deterministic Rules Only (`thresh=30.0`) | `0.6486` | `0.6486` | Structuring values intentionally fall below hard rule thresholds |
| **Hybrid Engine (`thresh=60.0`)** | `0.6486` (suppressed) | **`0.9799`** | `Policy D4` preserves `effective_ml >= 65.0` without diluting rules |

---

## 2. Real-World Dataset Evaluation (`benchmarks/real_world_evaluation.json`)

- **Dataset**: Credit Card Fraud Detection (`MLG-ULB & Worldline`, OpenML `#1597`, **DbCL v1.0** license)
- **Scale & Split**: `284,807` real European transactions (`492` frauds, `0.1727%`), chronologically split `60%` train (`170,884`) / `20%` validation (`56,961`) / `20%` held-out test (`56,962`, `75` frauds).

| Experiment | Subset Size | ROC-AUC | PR-AUC | Threshold | Precision | Recall | F1 | FPR |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Zero-Shot Transfer (`iforest-v1.0.0`, `Amount`-only mapped)** | `10,000` (`75` pos) | `0.5778` | `0.1663` | `62.0` (`ML`) | `1.0000` | `0.1467` | `0.2558` | `0.0000` |
| **Native 29-Feature Chronological Isolation Forest** | `56,962` (`75` pos) | **`0.9520`** | `0.0526` | `82.0` (val-tuned) | `0.0802` | `0.5600` | `0.1402` | `0.0085` |

---

## 3. Inference, Bulk Upload & Analytics Scaling (`benchmarks/inference_performance.json`, `benchmarks/bulk_upload_results.json`, `benchmarks/analytics_optimization.json`)

- **Warm Single-Trade Inference (`N=2,000`)**: `mean = 10.21 ms` (`p95 = 10.36 ms`, `p99 = 10.58 ms`, `97.98 TPS`), `96%` spent in `IsolationForest.decision_function` (`9.80 ms`).
- **5,000-Row CSV Upload**: **`10.2178s`** (`489.34 rows/s`, **6.2x faster** than `63.6971s` baseline); `10,000`-row upload rejected (`HTTP 413`) in `0.0702s`.

### `get_analytics_overview` Internal Scaling (`100` to `50,000` Rows)
| Dataset Size (Rows) | Baseline p50 / p99 | Optimized p50 / p99 | Top Rules Accuracy | Speedup (p50 / p99) |
| :---: | :---: | :---: | :--- | :---: |
| `100` | `2.62 ms` / `3.24 ms` | **`2.02 ms` / `2.91 ms`** | Exact | `1.30x` / `1.11x` |
| `1,000` | `3.76 ms` / `4.96 ms` | **`2.21 ms` / `3.07 ms`** | Exact | `1.70x` / `1.62x` |
| `10,000` | `10.11 ms` / `42.26 ms` | **`3.77 ms` / `5.01 ms`** | Fixed (`limit(500)` bug removed) | **`2.68x` / `8.44x`** |
| `25,000` | `12.06 ms` / `35.20 ms` | **`5.58 ms` / `7.16 ms`** | Exact global counts | **`2.16x` / `4.92x`** |
| `50,000` | `17.01 ms` / `43.85 ms` | **`9.91 ms` / `15.28 ms`** | Exact global counts | **`1.72x` / `2.87x`** |

---

## 4. API Concurrency & Extended 15-Minute Soak (`benchmarks/api_performance.json`, `benchmarks/soak_results.json`)

### Post-Hardening Locust Sweep (`u = 1 .. 100`)
| Workload | Max Users | Error Rate | Peak Verified RPS / TPS | p50 / p95 (`u=25`) |
| :--- | :---: | :---: | :---: | :---: |
| Read (`transactions` / `analytics/overview` / `investigations`) | 100 | **0.0%** | **105.84 RPS** (`u=10`) / `84.69 RPS` (`u=100`) | `280 ms` / `360 ms` |
| Write (`POST /api/v1/live-trades`) | 100 | **0.0%** | **36.69 TPS** (`u=10`) / `34.70 TPS` (`u=100`) | `320 ms` / `2,100 ms` |
| Mixed (`50%` txns, `20%` overview, `30%` live-trade) | 100 | **0.0%** | **65.99 RPS** (`u=10`) / `57.10 RPS` (`u=100`) | `240 ms` / `720 ms` |
| Bulk (`50`-row CSV batches) | 5 | **0.0%** | **10.57 batches/s** (`528.5 rows/s`) | `410 ms` / `520 ms` (`u=5`) |
| Live Auth Rate-Limit Probe (12 rapid failed logins) | — | Intentional `429` | `10 x HTTP 401` -> **`2 x HTTP 429`** (`Retry-After: 60`) | Throttled cleanly |

### 15-Minute Extended Mixed Soak (`u = 25`, `902.79s`)
- **Volume & Reliability**: `61,271` requests (`67.87 RPS`), **`0` failed requests (`0.0%` error rate)**, `0` backend lock/traceback logs.
- **`GET /api/v1/analytics/overview` (12,330 requests)**: **`p50 = 120.0 ms`, `p95 = 200.0 ms`, `p99 = 250.0 ms`** (down from `1,600–3,300 ms` pre-hardening).
- **Zero Latency Drift**: Early third `mean p99 = 777.36 ms` -> Middle third `738.16 ms` -> Final third `728.29 ms`.
- **Resource Stability**: Container RSS `346.7 MiB -> 396.1 MiB` (`+49.4 MiB`, plateaued), File Descriptors `113 -> 113`, DB `70.60 MB -> 106.51 MB`.
- **WAL Observation & Remediation**: Continuous unpaused readers held snapshots preventing SQLite passive checkpoints (`sentinel.db-wal` reached `1,236.01 MB`); added `PRAGMA journal_size_limit=67108864` (`64 MB`) and verified `wal_checkpoint(TRUNCATE)` resets WAL to `0 B`.
