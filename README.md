<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/brand/logo-horizontal-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="assets/brand/logo-horizontal-light.svg" />
    <img alt="Trade Sentinel AI — Explainable Surveillance Engine" src="assets/brand/png/logo-horizontal-dark.png" width="540" />
  </picture>

  <h1>Trade Sentinel AI</h1>
  <p>
    <strong>Explainable financial trade surveillance, anomaly investigation, and live simulation — local-first, offline-trained, and ready in two commands.</strong>
  </p>

  <p>
    <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-F97316.svg?style=flat-square" /></a>
    <a href="#technology-stack"><img alt="Python 3.12+" src="https://img.shields.io/badge/Python-3.12%2B-3776AB.svg?style=flat-square&logo=python&logoColor=white" /></a>
    <a href="#technology-stack"><img alt="React 18 + TypeScript" src="https://img.shields.io/badge/Frontend-React%2018%20%7C%20TS-3178C6.svg?style=flat-square&logo=typescript&logoColor=white" /></a>
    <a href="docs/UX_TEST_REPORT.md"><img alt="Accessibility: WCAG 2.2 AA" src="https://img.shields.io/badge/Accessibility-WCAG%202.2%20AA-166534.svg?style=flat-square" /></a>
    <a href="benchmarks/zap_report.md"><img alt="OWASP ZAP: 0 FAIL" src="https://img.shields.io/badge/OWASP%20ZAP-0%20FAIL-0F172A.svg?style=flat-square" /></a>
  </p>

  <p>
    <a href="#installation--quick-start">Quick Start</a> ·
    <a href="#live-product-demonstration">Product Demo</a> ·
    <a href="#system--ai-architecture">Architecture</a> ·
    <a href="README_TECHNICAL.md">Technical Reference</a> ·
    <a href="docs/BRAND_GUIDELINES.md">Brand Kit</a>
  </p>
</div>

---

## Live Product Demonstration

### Application Walkthrough (Captured Live in Headless Chromium)

![Trade Sentinel AI End-to-End Walkthrough](docs/assets/demos/app-walkthrough.webp)

> Full walkthrough recorded directly against the live Docker Compose stack (`http://127.0.0.1:6680`): masked login, Surveillance Overview KPIs, Test Lab isolated `[SIM]` CSV batch inspection & scoring, Anomaly Detail modal (`RULE_*` + feature z-scores), Investigation Case creation, SSE Live Trade Simulator, safe simulated-only reset, and Dark/Light themes. Fallback GIF: [`app-walkthrough.gif`](docs/assets/demos/app-walkthrough.gif).

### Developer CLI Workflow (`make doctor`, `make status`, `make health`)

<details>
<summary><strong>Verified terminal session output &amp; Asciinema recording status</strong></summary>

*Note: `asciinema` and `agg` CLI tools are not installed on this build workstation, so no fake `.cast` recording was generated. Contributors with `asciinema` + `agg` can record a `.cast` and rasterize `.gif` cleanly via [`scripts/record_terminal_demo.sh`](scripts/record_terminal_demo.sh). Verbatim verified CLI output from the live stack:*

```text
$ make doctor
=== Tooling Diagnostic ===
git version 2.56.0
Docker version 29.9.2, build a82e528901
Docker Compose version 5.6.1
Python 3.14.8
uv 0.13.10 (x86_64-unknown-linux-gnu)
v24.22.3
9.15.4
=== Workspace & Env State ===
.env: present
backend/.venv: ready (Python 3.12.16)
frontend/node_modules: ready
=== Port Listeners (6680 / 9999) ===
LISTEN 0 4096 127.0.0.1:9999 0.0.0.0:*
LISTEN 0 4096 127.0.0.1:6680 0.0.0.0:*

$ make health
{"status":"ok","service":"Trade Sentinel AI","version":"0.1.0","database":"ok","model_loaded":true,"model_version":"iforest-v1.0.0"}
Frontend http://127.0.0.1:6680/ -> HTTP 200
```

</details>

---

## What Trade Sentinel AI Does

Financial compliance and surveillance teams monitor thousands of stock, cryptocurrency, and FX trades per hour to spot suspicious patterns—such as wash/self-trading, spoofing order bursts, off-market price spikes, offshore routing, and sub-threshold structuring—without relying on opaque "black-box" scores.

**Trade Sentinel AI** evaluates each trade **independently and statelessly** at ingestion time, outputs a calibrated `0–100` hybrid risk score (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`), explains **why** the score fired using deterministic rule tags and feature outlier z-scores, and equips compliance teams with investigation workflows and isolated synthetic simulation sandboxes.

> **Suspicious Activity ≠ Confirmed Fraud**: A flagged trade highlights statistical or rule anomalies for **human investigator triage**—never automatic account blocking.

---

## Key Capabilities

- **Hybrid Explainable Detection (`Policy D4`)**: Combines an offline-trained **Isolation Forest** model (`iforest-v1.0.0`) with **8 deterministic surveillance rules** (`RULE_WASH_TRADE`, `RULE_SPOOFING_OTT`, `RULE_VELOCITY_BURST`, `RULE_PRICE_DEVIATION`, `RULE_EXTREME_NOTIONAL`, `RULE_HIGH_RISK_COUNTERPARTY`, `RULE_OFF_HOURS_BLOCK`, `RULE_CROSS_BORDER_FLOW`) and preserves strong ML signals (`effective_ml >= 65.0`) even when zero rules trigger.
- **Unified Live & Bulk CSV Ingestion**: Single API trades (`POST /api/v1/live-trades`) and spreadsheets up to `5,000` rows / `5 MB` (`POST /api/v1/transactions/upload`) execute the exact same `AnalysisService` scoring and duplicate-skip pipeline.
- **Role-Based Onboarding & Guided Tours**: Server-persisted per-user onboarding state (`viewer`, `analyst`, `admin`) with Welcome skip/resume, interactive `driver.js` walkthroughs, and a persistent Getting Started checklist ([`ROLE_BASED_ONBOARDING.md`](docs/ROLE_BASED_ONBOARDING.md)).
- **Synthetic Test Lab & Schema Inspector**: One-click CSV downloads (`Datasets A–E` + Template), 14-column data dictionary, client pre-upload header/row checks, and opt-in `[SIM]` isolation ([`TEST_LAB.md`](docs/TEST_LAB.md)).
- **Isolated Live Trade Simulator (SSE)**: Real-time Server-Sent Events streaming across 6 synthetic scenarios (`structuring`, `high_frequency`, `unusual_amounts`, `repeated_patterns`, `mixed`, `normal`), bounded concurrency, and one-click safe `Reset Simulated Data` preserving production records ([`LIVE_SIMULATOR.md`](docs/LIVE_SIMULATOR.md)).
- **RBAC Investigation Lifecycle & Admin Console**: Case triage (`open` -> `in_review` -> `escalated` -> `resolved_confirmed` / `resolved_false_positive`), inline analyst notes, immutable audit trail, and Admin user provisioning.
- **Accessible Desktop, Tablet & Mobile UI**: Dark Slate and Crisp Light themes, zero serious/critical `@axe-core/playwright` WCAG 2.2 AA violations, slide-over mobile navigation, and `>= 44px` touch cards ([`DESIGN_SYSTEM.md`](docs/DESIGN_SYSTEM.md), [`MOBILE_ACCESS.md`](docs/MOBILE_ACCESS.md)).

---

## Application Screenshots

| Sign-In Experience (`Dark Slate`) | Overview & Onboarding Checklist |
| :---: | :---: |
| ![Login Screen](docs/screenshots/ux/01_login.png) | ![Overview Dark](docs/screenshots/ux/04_overview_dark.png) |
| **Synthetic Test Lab & Schema** | **Isolated Live Simulator (SSE)** |
| ![Test Lab](docs/screenshots/ux/06_test_lab.png) | ![Live Simulator](docs/screenshots/ux/07_live_simulator.png) |
| **Admin Console (`Crisp Light`)** | **Mobile Transactions (`390x844`)** |
| ![Admin Light](docs/screenshots/ux/08_admin_light.png) | ![Mobile Transactions](docs/screenshots/ux/10_mobile_transactions.png) |

---

## How the Investigation Workflow Works

1. **Ingest / Simulate**: Submit a trade via `Monitor & Upload`, inspect & upload a synthetic CSV in `Test Lab`, or stream synthetic events in `Live Simulator`.
2. **Score Statessly**: Backend extracts 10 numeric/temporal features, computes calibrated ML outlier score + deterministic rule triggers + `Policy D4` hybrid blend in `~10–30 ms`.
3. **Explain**: Click **Inspect** on any trade to view triggered rule weights and top 4 training-baseline z-score deviations (`AnomalyDetailModal`).
4. **Escalate & Audit**: Open an **Investigation Case**, update statuses and editable notes in `Investigations`, and verify every operator action in the **Audit Trail** (or safely clear `[SIM]` experiments without altering production KPIs).

---

## System & AI Architecture

```mermaid
flowchart LR
    Browser["Browser (127.0.0.1:6680 · Dark/Light UI)"] -->|CSP + SSE proxy| Nginx["Nginx 1.27 Alpine (:5173)"]
    Nginx -->|"/api/* & /health"| API["FastAPI Backend (127.0.0.1:9999 -> :8000)"]
    API --> Auth["PBKDF2-SHA256 + HS256 JWT + Rate Limiter"]
    API --> Sim["SimulationManager (Bounded SSE)"]
    API --> Analysis["Unified AnalysisService"]
    Sim --> Analysis
    Analysis --> ML["IsolationForest + Scaler (Stateless O(1))"]
    Analysis --> Rules["Policy D4 Hybrid Engine (8 Rules)"]
    API --> DB[("SQLite WAL + Alembic 0003 (/data/sentinel.db)")]
```

Detailed architectural notes, concurrency boundaries, and entity diagrams live in [`README_TECHNICAL.md`](README_TECHNICAL.md) and [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## Technology Stack

| Layer | Technologies | Role |
| :--- | :--- | :--- |
| **Backend API** | FastAPI, Python 3.12, Pydantic v2, PyJWT, Uvicorn | Typed REST + SSE endpoints, server RBAC, rate limiting |
| **AI / Risk Engine** | `scikit-learn` (`IsolationForest`), NumPy, Joblib | Offline-fitted artifact (`iforest-v1.0.0`) + Policy D4 rules |
| **Database** | SQLAlchemy 2.0, Alembic (`0001`–`0003`), SQLite (`WAL` + `64 MB` journal limit) | Zero-setup durable persistence + covering analytics indexes |
| **Frontend UI** | React 18, TypeScript (strict), Vite 6, `driver.js`, `motion`, `lucide-react` | Dark/Light themes, guided tours, responsive card/table layouts |
| **Quality & Security** | Ruff, Mypy, `pip-audit`, Biome, Vitest, Playwright + `@axe-core/playwright`, GitHub Actions, CodeQL | Automated lint, strict types, E2E browser + accessibility gates |
| **Containers** | Docker, Docker Compose, Nginx `1.27-alpine`, `python:3.12-slim` | Local-first loopback deployment (`127.0.0.1:6680` & `:9999`) |

---

## Installation & Quick Start

### Prerequisites
- **Git**, **Docker + Docker Compose**, **Python `3.12+`**, **Node.js `20+` / `22+`**, **pnpm `9.x`**
- Free local ports **`6680`** and **`9999`**

### Launch in Two Commands
```bash
git clone https://github.com/Sai-shashank-2005/trade-investigation-platform.git
cd trade-investigation-platform
make setup
make up
```

- **Dashboard UI**: `http://localhost:6680`
- **Backend API & Swagger Docs**: `http://localhost:9999` · `http://localhost:9999/docs`
- **Retrieve local generated passwords**: `grep '^BOOTSTRAP_.*_PASSWORD=' .env`

---

## Makefile Command Reference

| Command | Action |
| :--- | :--- |
| `make help` | Print categorized command reference |
| `make setup` | Check tools, generate secure `.env` safely, install backend `.venv` + frontend packages |
| `make doctor` | Diagnose Docker, Python, `uv`, Node, `pnpm`, `.env`, and port listeners |
| `make up` / `make down` | Start (build + migrate + wait healthy) or stop containers cleanly (preserves DB volume) |
| `make health` / `make status` | Check live HTTP 200 health endpoints and Docker container statuses |
| `make dev` | Run hot-reload FastAPI (`:9999`) + Vite (`:5173`) locally without Docker |
| `make lint` / `make format-check` | Run Ruff, Mypy, Biome lint/format checks, and `tsc --noEmit` |
| `make format` | Auto-format Python (`ruff format`) and TypeScript/CSS (`biome format`) |
| `make test` | Run backend `pytest` (`32` specs) + frontend Vite build + Vitest (`4` specs) |
| `make test-e2e` | Run Playwright E2E + `@axe-core/playwright` WCAG 2.2 AA audit against `:6680` |
| `make audit` | Run `pip-audit --skip-editable` and `pnpm audit --audit-level=low` |
| `make db-current` / `make db-upgrade` | Inspect or upgrade local SQLite Alembic migration head |
| `make clean` | Safely prune build/test caches (never deletes `.env`, DBs, or Docker volumes) |

---

## Testing Instructions

```bash
# 1. Static checks, strict types & formatting
make lint && make format-check

# 2. Backend pytest + Frontend build & Vitest unit suites
make test

# 3. Full browser E2E + WCAG 2.2 AA audit (requires stack running via `make up`)
make health && make test-e2e
```

Verified results on branch `feat/v1.2-branding-developer-experience` are detailed in [`docs/UX_TEST_REPORT.md`](docs/UX_TEST_REPORT.md) and [`docs/V1.2.0_IMPLEMENTATION_REPORT.md`](docs/V1.2.0_IMPLEMENTATION_REPORT.md).

---

## Security Information

- **Auth & Access Control**: `PBKDF2-HMAC-SHA256` (`260k` iterations), equal-work dummy verification, per-IP/per-user rate limiting (`HTTP 429` + `Retry-After`), HS256 JWTs (`APP_ENV=production` default-secret rejection), server-enforced RBAC.
- **Data & Web Safety**: CSV formula prefix neutralization, strict `5 MB` / `5,000`-row upload caps, `X-Frame-Options: DENY`, strict `script-src 'self'` CSP, and default `127.0.0.1` localhost bindings.
- **Dependency Audit (`pip-audit` + `pnpm audit`)**: **0 known vulnerabilities** across backend Python dependencies (`pytest 9.2.0` passes `pip-audit --skip-editable`) and **0 known vulnerabilities** across frontend runtime and dev dependencies (`vitest 4.1.12` + `vite 6.4.6` pass `pnpm audit --audit-level=low`). Read [`SECURITY.md`](SECURITY.md) before reporting vulnerabilities.

---

## Performance Benchmarks

| Measurement | Metric / Scope | Verified Result | Source |
| :--- | :--- | :---: | :--- |
| **CSV Batch Throughput** | Vectorized `predict_batch_independent` vs. sequential | **6.2x faster** (`3,300` rows/s path) | [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) |
| **Analytics Overview (50k–61k rows)** | Covering index + `rule_trigger_counts` table | **`28.79 ms` avg** live Docker; **`120.0 ms` p50** at 25 users | [`docs/UX_TEST_REPORT.md`](docs/UX_TEST_REPORT.md) / [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) |
| **15-Minute Load Soak** | Sustained multi-endpoint load test | **`61,271` requests · `0.0%` errors** | [`benchmarks/soak_results.json`](benchmarks/soak_results.json) |
| **Onboarding / Test Lab Endpoints** | Live Docker Stack (`61,408` prod rows) | **`4.85 ms`** (`/onboarding/status`), **`4.15 ms`** (`/test-lab/datasets`) | [`docs/UX_TEST_REPORT.md`](docs/UX_TEST_REPORT.md) |

---

## AI Limitations & Evaluation Methodology

| Evaluation Dataset | Precision | Recall | F1 | ROC-AUC | FPR | Notes |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Synthetic Trade Surveillance (`n=600` test)** | `0.9231` | `1.0000` | `0.9600` | `1.0000` | `0.0053` | Disjoint `60/20/20` split (`val` calibrated threshold `62.0`) |
| **Synthetic Sub-Threshold Structuring** | `—` | `—` | `0.9799` | `—` | `—` | `Policy D4` prevents ML suppression (`RULE_* = 0`) |
| **Real ULB Credit Card (`OpenML #1597`, zero-shot)** | `1.0000` | `0.1467` | `0.2558` | `0.5778` | `0.0000` | Missing market microstructure features (`Amount` only) |
| **Real ULB (`OpenML #1597`, native 29-feat re-fit)** | `0.0802` | `0.5600` | `0.1402` | `0.9520` | `0.0085` | Strong ranking (`0.952`), moderate recall (`42/75`) -> triage aid |

> **Honest Limitations**: The shipped artifact (`iforest-v1.0.0`) is fitted on synthetic surveillance data (`6%` anomaly mix). Unsupervised isolation models degrade under domain shift and rare-class real-world streams (`0.13%` base rate in ULB `#1597`, **DbCL v1.0**, Dal Pozzolo et al. 2015), so all detections require analyst verification.

---

## Project Structure

```text
trade-investigation-platform/
├── assets/brand/          # Original Aperture Pulse Hex SVG logos, PNG exports & OG card
├── backend/               # FastAPI routers, services, Policy D4 ML engine, Alembic 0001-0003, pytest suite
├── frontend/              # React 18 TypeScript workspace, Biome config, Vite, Nginx proxy, Playwright E2E
├── benchmarks/            # AI evaluation, soak, scalability, bulk upload & OWASP ZAP reports
├── docs/                  # Brand kit, onboarding/simulator guides, screenshots, demos & implementation reports
├── scripts/               # Env bootstrap (`init_local_env.sh`), checkpoint & terminal recording helpers
├── .github/               # Actions CI (`ci.yml`), `codeql.yml`, `dependabot.yml`, PR & Issue templates
├── .pre-commit-config.yaml
├── CHANGELOG.md
├── CONTRIBUTING.md
├── SECURITY.md
├── Makefile
├── docker-compose.yml
├── README.md
└── README_TECHNICAL.md    # Complete v1.0.0 technical specification & architecture compendium
```

---

## Contributing

Contributions are welcome! Please read [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`docs/DEVELOPMENT_GUIDE.md`](docs/DEVELOPMENT_GUIDE.md), follow Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`), and ensure `make lint`, `make format-check`, and `make test` pass before opening a pull request.

---

## License

Released under the [MIT License](LICENSE). Third-party real-world evaluation references the *Credit Card Fraud Detection* dataset (`OpenML #1597`, MLG-ULB & Worldline, DbCL v1.0).

---

## Support & Documentation Index

- **Issues & Bug Reports**: [GitHub Issues](https://github.com/Sai-shashank-2005/trade-investigation-platform/issues/new/choose)
- **Security Disclosures**: See [`SECURITY.md`](SECURITY.md)
- **Full Documentation Suite**:
  - [`README_TECHNICAL.md`](README_TECHNICAL.md) · [`docs/BRAND_GUIDELINES.md`](docs/BRAND_GUIDELINES.md) · [`docs/DEVELOPMENT_GUIDE.md`](docs/DEVELOPMENT_GUIDE.md) · [`docs/CI_CD.md`](docs/CI_CD.md)
  - [`docs/RELEASE_PROCESS.md`](docs/RELEASE_PROCESS.md) · [`docs/ROLE_BASED_ONBOARDING.md`](docs/ROLE_BASED_ONBOARDING.md) · [`docs/TEST_LAB.md`](docs/TEST_LAB.md) · [`docs/LIVE_SIMULATOR.md`](docs/LIVE_SIMULATOR.md)
  - [`docs/MOBILE_ACCESS.md`](docs/MOBILE_ACCESS.md) · [`docs/README_ASSETS.md`](docs/README_ASSETS.md) · [`docs/UX_TEST_REPORT.md`](docs/UX_TEST_REPORT.md) · [`docs/V1.2.0_IMPLEMENTATION_REPORT.md`](docs/V1.2.0_IMPLEMENTATION_REPORT.md)
