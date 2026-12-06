# Changelog

All notable engineering milestones, defect remediations, and validation benchmarks for **Trade Sentinel AI**.

## [1.0.0] - 2026-12-06 — Hardened Production Release

### Fixed & Remediated
- **Hybrid AI Scoring (`backend/app/services/risk_engine.py`)**: Resolved ML suppression on pure-ML and sub-threshold structuring trades (`Policy D4`: preserves `effective_ml >= 65.0` with `0.95` crypto volatility guard, improving synthetic structuring F1 from `0.6486` to `0.9799`).
- **Authentication Security (`backend/app/core/rate_limit.py`, `backend/app/api/v1/auth.py`, `backend/app/services/auth_service.py`)**: Added thread-safe, bounded-memory per-IP (`20/60s`) and per-username (`10/60s`) sliding-window login rate limiting (`HTTP 429` + `Retry-After`) and constant-work PBKDF2 verification on unknown/inactive users to eliminate timing user enumeration.
- **Analytics Overview Scaling (`backend/alembic/versions/0002_analytics_summary.py`, `backend/app/services/analytics_service.py`, `backend/app/services/analysis_service.py`)**: Replaced `explanations_json` deserialization and redundant table scans with a single covering-index aggregation (`ix_transactions_analytics_cover`) and incrementally updated `rule_trigger_counts` summary table, cutting live 25-user mixed `p50` from `1,600–3,300 ms` to `120.0 ms`.
- **SQLite WAL Bounding (`backend/app/db/session.py`)**: Added `PRAGMA journal_size_limit=67108864` (`64 MB`) following the 15-minute soak finding where uninterrupted reads grew `-wal` to `1,236 MB`.
- **Security Headers (`frontend/nginx.conf`, `backend/app/main.py`)**: Added `server_tokens off`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Permissions-Policy`, `Referrer-Policy`, `Cross-Origin-Resource-Policy: same-site`, and strict `script-src 'self'` CSP, verified with OWASP ZAP (`0` Critical/High/FAIL findings).
- **QA & Regression Suites**: Reconciled `benchmarks/qa_test_report.json` 1-to-1 (`20` itemized checks matching `summary.total_checks`), added concurrent investigation + trade ingestion tests (`test_investigation_concurrency.py`), and added direct `>5,000`-row CSV rejection regression (`test_csv_over_5000_rows_rejected_413`).

### Added Documentation & Evaluation
- Added real-world evaluation against **ULB Credit Card Fraud** (`OpenML #1597`, `284,807` rows, DbCL v1.0) in `benchmarks/real_world_evaluation.json`.
- Added 15-minute extended soak telemetry in `benchmarks/soak_results.json`.
- Added `docs/CASE_STUDY.md`, `docs/ARCHITECTURE.md`, `docs/BENCHMARKS.md`, `docs/DEMO_STORYBOARD.md`, `benchmarks/zap_report.md`, `benchmarks/final_independent_audit.md`, `docs/FINAL_RELEASE_REPORT.md`, and `LICENSE`.

## [0.2.0] - 2026-12-06 — QA Hardening & Bulk Inference (`fix/qa-defects-and-perf`)
- Fixed `DEFECT-01` (CSV formula injection newline bypass), `DEFECT-02` (`csv.Error` / NUL byte handling), `DEFECT-03` (duplicate CSV headers), and `DEFECT-04` (`QueuePool` sizing + `deps.py` SQLite `SHARED->RESERVED` isolation).
- Implemented `ModelPredictor.predict_batch_independent` (`6.2x` CSV upload speedup).
- Migrated frontend host port from `6666` to `6680` to resolve Chromium `ERR_UNSAFE_PORT`.

## [0.1.0] - 2026-12-06 — Initial Modular Monolith
- Initial FastAPI backend, SQLAlchemy + Alembic `0001_initial_schema`, offline Isolation Forest pipeline (`iforest-v1.0.0`), React/Vite/TypeScript dashboard, and Docker Compose stack.
