# Final Independent Engineering & Security Audit (`fix/final-production-hardening`)

- **Audit Date**: `2026-12-06`
- **Branch Audited**: `fix/final-production-hardening` (compared against `fix/qa-defects-and-perf` `8d90744` and `main` `9b5aba2`)
- **Independent Tools Used**:
  - OpenAI Codex CLI (`codex exec review --base fix/qa-defects-and-perf`)
  - GitNexus (`analyze --index-only .` & `detect-changes --scope all`)
  - OWASP ZAP (`ghcr.io/zaproxy/zaproxy:stable` — `zap-baseline.py` & `zap-api-scan.py`)
  - Programmatic reproduction scripts (`eval_scoring_policies.py`, `run_model_eval.py`, `bench_analytics.py`, `run_load_suite.py`, `run_soak_test.py`, `run_real_world_eval.py`)

---

## 1. Verified Claims & Remediations

| Area | Claim / Remediation | Independent Verification Evidence | Verdict |
| :--- | :--- | :--- | :--- |
| **Hybrid AI Suppression Fix** | `Policy D4` (`effective_ml >= 65.0`, `0.95` crypto guard) eliminates rule dilution when `rule_score == 0` or `1` weak rule fires | Threshold selected strictly on validation (`benchmarks/scoring_policy_validation.json`); held-out structuring `F1` improved from `0.6486` -> `0.9799`; probe `(wash=0.34, OTT=9.5, vel=11, cp=0.62, HK)` now flags `is_anomaly=True` (`ml_score=81.03`, `hybrid_score=81.03`) | **VERIFIED** |
| **Login Rate Limiting** | Per-IP (`20/60s`) and per-username (`10/60s`) sliding-window limiter with `HTTP 429` + `Retry-After` and constant-PBKDF2 anti-enumeration | Unit & window-recovery tests (`test_security.py`), live API burst test (`10 x 401`, `2 x 429`, `Retry-After: 60` in `benchmarks/api_performance.json`) | **VERIFIED** |
| **Analytics Overview Optimization** | Eliminate repeated `explanations_json` deserialization via `rule_trigger_counts` summary table + covering index `ix_transactions_analytics_cover` | Alembic `0002_analytics_summary` roundtrip + backfill test (`test_migrations.py`); 50k-row internal `p99` cut `43.85ms -> 15.28ms` (`benchmarks/analytics_optimization.json`); live 25-user mixed `p50` cut `1,600-3,300ms -> 120-130ms` (`benchmarks/soak_results.json`) | **VERIFIED** |
| **Investigation & Trade Concurrency** | Concurrent `POST /investigations`, `PATCH /investigations/{id}`, and `POST /live-trades` succeed without SQLite lock errors | `test_investigation_concurrency.py` (24 creates + 16 live trades + 24 updates all 201/200) | **VERIFIED** |
| **>5,000-Row CSV Cap** | Uploads exceeding `max_csv_rows=5000` under 5 MB byte cap return `HTTP 413` | `test_csv_over_5000_rows_rejected_413` passes cleanly | **VERIFIED** |
| **OWASP ZAP Scans** | Live dynamic baseline (`:6680`) and OpenAPI active/passive (`:9999/openapi.json`) scans executed | `64 PASS / 0 FAIL` on frontend, `119 PASS / 0 FAIL` on backend OpenAPI (`benchmarks/zap_report.md`) | **VERIFIED** |
| **15-Minute Extended Soak** | 900s (`902.79s`) 25-user mixed soak with latency drift, RSS, FD, and DB/WAL telemetry | `61,271` reqs, `0.0%` err, `67.87 RPS`, `113->113` FDs, `0` lock errors (`benchmarks/soak_results.json`); exposed WAL growth defect (`1,236MB`), mitigated via `PRAGMA journal_size_limit=67108864` | **VERIFIED** |
| **QA Report Consistency** | `benchmarks/qa_test_report.json` reconciles mathematically (`total_checks == len(tests)`) | Reconciled at `20` itemized rows = `20` passed (`29` pytest assertions, `2` Vitest, Playwright E2E, ZAP, load, soak, real-world eval) | **VERIFIED** |
| **Real-World Dataset Eval** | Evaluated against OpenML `#1597` (ULB Credit Card Fraud, `284,807` rows, DbCL v1.0) | Schema transfer confirmed unsuitable (`ROC-AUC 0.5778`), while chronological 29-feature `IsolationForest` achieved `ROC-AUC 0.9520` (`benchmarks/real_world_evaluation.json`) | **VERIFIED** |

---

## 2. Independent Review Findings (`codex exec review`) & Dispositions

`codex exec review --base fix/qa-defects-and-perf` inspected all 22 changed files (`+1,007 / -665`) and raised two findings:

1. **`[P1]` `rule_trigger_counts` consistency on out-of-band deletions/mutations**:
   - *Analysis*: Ingestions (`ingest_live_trade`, `ingest_csv_batch`) increment `rule_trigger_counts` inside the same database transaction as `INSERT INTO transactions`, so failed/rolled-back transactions roll back atomically. Currently there are no `DELETE /transactions` or `PATCH /transactions` routes in the API (the surveillance ledger is append-only). However, any future administrative delete/retention job must either run inside a maintenance transaction that recomputes `rule_trigger_counts` or truncate/rebuild the counter table cleanly.
2. **`[P2]` Rule code length bound before summary upsert (`analysis_service.py`)**:
   - *Resolution*: Fixed immediately in `AnalysisService._increment_rule_counts` by slicing normalized rule codes to `[:64]` (`String(64)` primary key bound), ensuring portability across strict SQL backends (PostgreSQL/MySQL) as well as SQLite.

---

## 3. GitNexus Blast Radius & Change Summary

- `node .gitnexus/run.cjs detect-changes --scope all --repo .`: identified `22` changed tracked files, `34` modified symbols, and `17` affected execution flows (`CRITICAL` change risk classification because core auth, DB session, analytics, and risk scoring paths were hardened).
- Every modified critical flow (`login`, `evaluate`, `get_analytics_overview`, `ingest_live_trade`, `ingest_csv_batch`, `build_engine`) has direct unit, integration, concurrency, and Docker E2E coverage passing after the final edit.

---

## 4. Remaining Risks & Architectural Caveats

1. **In-Memory Rate Limiter Scope**: `SlidingWindowLoginLimiter` is process-local. Multi-worker (`--workers N > 1`) or multi-container deployments must move login counters to shared Redis or edge Nginx `limit_req`.
2. **SQLite WAL Growth Under Unpaused Readers**: Continuous uninterrupted read+write traffic prevents `PASSIVE` checkpoints from reclaiming WAL pages (`1,236.01 MB` observed during 15m unpaused soak). `PRAGMA journal_size_limit=67108864` bounds post-checkpoint retention on disk, but sustained high-concurrency write production workloads should use PostgreSQL 16 + PgBouncer.
3. **Single-Replica Availability & Large Batch Blocking**: Single Uvicorn container restart takes `~8s`; synchronous 5,000-row CSV uploads hold one request worker for `~10.2s` (or `~7s` warm).
4. **Domain Transferability of ML Model**: `iforest-v1.0.0` is calibrated strictly on synthetic trade-microstructure distributions and must be retrained offline on real historical market-surveillance data before institutional production use.
