# Changelog

All notable changes to **Trade Sentinel AI** follow [Semantic Versioning](https://semver.org/) (`MAJOR.MINOR.PATCH`).

> **Release State Note**: `v1.0.0` (`eb6de87`, annotated tag `6cafa9d`) is the latest published Git tag in this repository. Both the `v1.1.0` product transformation and `v1.2.0` branding/DX upgrades are prepared cleanly in the working tree on `feat/v1.2-branding-developer-experience` pending review and tagging.

---

## [1.2.0] - Unreleased (Prepared on `feat/v1.2-branding-developer-experience`)

### Added
- **Original Brand Identity (`assets/brand/`, `frontend/public/`)**: Designed the geometric **Aperture Pulse Hex** SVG brand system across Dark Slate, Crisp Light, and Monochrome marks (`symbol-*.svg`, `logo-horizontal-*.svg`, `og-card.svg`), PNG exports (`assets/brand/png/`), `favicon.svg`, `favicon.ico`, `apple-touch-icon.png`, React [`BrandMark.tsx`](frontend/src/components/BrandMark.tsx), and [`docs/BRAND_GUIDELINES.md`](docs/BRAND_GUIDELINES.md).
- **Animated Product Demo & CLI Recipe**: Captured a real Playwright walkthrough converted via `ffmpeg` into [`docs/assets/demos/app-walkthrough.webp`](docs/assets/demos/app-walkthrough.webp) (`1.7 MB`) and [`docs/assets/demos/app-walkthrough.gif`](docs/assets/demos/app-walkthrough.gif) (`2.4 MB`), plus [`scripts/record_terminal_demo.sh`](scripts/record_terminal_demo.sh) (`asciinema` + `agg` CLI prerequisites documented honestly).
- **Developer Tooling & Makefile**: Added `mypy`, `pip-audit`, and Biome (`@biomejs/biome`) cleanly; added `format`, `format-check`, `typecheck`, and `audit` Makefile targets; upgraded Docker builds to copy `pnpm-lock.yaml` (`--frozen-lockfile`); upgraded dev dependencies `pytest` to `>=9.0.3,<10.0.0` (resolving `PYSEC-2026-1845`) and `vitest` to `4.1.12` (resolving all 15 dev-dependency advisories).
- **GitHub Automation & Community Ecosystem**: Added [`.github/workflows/ci.yml`](.github/workflows/ci.yml), [`.github/workflows/codeql.yml`](.github/workflows/codeql.yml), [`.github/dependabot.yml`](.github/dependabot.yml), [`.pre-commit-config.yaml`](.pre-commit-config.yaml), PR/Issue templates, root [`CONTRIBUTING.md`](CONTRIBUTING.md), [`SECURITY.md`](SECURITY.md), [`docs/DEVELOPMENT_GUIDE.md`](docs/DEVELOPMENT_GUIDE.md), [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md), [`docs/RELEASE_PROCESS.md`](docs/RELEASE_PROCESS.md), [`docs/CI_CD.md`](docs/CI_CD.md), [`docs/README_ASSETS.md`](docs/README_ASSETS.md), and [`docs/V1.2.0_IMPLEMENTATION_REPORT.md`](docs/V1.2.0_IMPLEMENTATION_REPORT.md).

### Changed
- Overhauled [`README.md`](README.md) with adaptive `<picture>` dark/light branding, live walkthrough animation, clear badges, Make reference, benchmarks, AI limitations, and documentation index while keeping [`README_TECHNICAL.md`](README_TECHNICAL.md) intact.
- Fixed minor static type annotations (`mypy` cleanly across 50 files) and React accessibility/JSX lint issues (`Biome` 0 errors).

---

## [1.1.0] - Unreleased Staging (`feat/enterprise-product-transformation`, Untagged Prerequisite)

### Added
- **UI/UX Redesign & Accessibility**: Institutional sidebar layout, sticky top bar, Dark Slate & Crisp Light themes, tabular numbers, `?` tooltips, toast notifications, responsive tablet drawer (`<=960px`), stacked mobile cards (`<=640px`, `>=44px` buttons), and `@axe-core/playwright` WCAG 2.2 AA verification (`0` serious/critical violations).
- **Server-Persisted Role Onboarding**: Alembic `0003_onboarding_and_sim`, `GET/PATCH /api/v1/onboarding/status`, role-specific Welcome modal with Skip/Resume/Replay (`viewer`, `analyst`, `admin`), `driver.js` spotlight walkthroughs, and Overview Getting Started checklist.
- **Synthetic Test Lab & Isolated Live Simulator**: `GET /api/v1/test-lab/datasets` + `/download` (Datasets `A–E` + Template), client-side pre-upload CSV validation, async SSE `/api/v1/simulator/*` streams (`MAX_GLOBAL_ACTIVE=2`, `MAX_USER_ACTIVE=1`, `MAX_SUBSCRIBERS_PER_SESSION=5`), `Policy D4` sub-threshold ML structuring demo, strict `is_simulated=False` analytics/export/ledger isolation, and safe `DELETE /api/v1/simulator/reset`.
- **Admin Console & Hardening**: Account roster & user provisioning UI (`AdminPanel.tsx`), loopback-only default Docker port bindings (`127.0.0.1:9999` and `127.0.0.1:6680`), and Nginx SSE `proxy_buffering off`.

---

## [1.0.0] - 2026-12-06 — Hardened Production Release (`tag: v1.0.0` @ `eb6de87`)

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
