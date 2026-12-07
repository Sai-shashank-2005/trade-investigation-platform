# UX, Functional, Security & Accessibility Test Report

## 1. Automated Verification Summary
All suites executed cleanly after the final code edit and container rebuild on branch `feat/enterprise-product-transformation`:

| Gate / Suite | Command | Result | Scope Covered |
| :--- | :--- | :--- | :--- |
| **Linters & Static Checks** | `make lint` (`ruff check`, `tsc --noEmit`) | **PASS (0 errors)** | Backend app/tests/alembic (`0003_onboarding_and_sim`), Frontend strict TypeScript |
| **Backend Pytest Suite** | `make test` -> `pytest` | **32 passed (15.32s)** | AI integrity (`Policy D4`, leakage, batch parity), RBAC, security headers, rate limiting, Alembic up/down migrations, onboarding/Test Lab/Simulator isolation |
| **Frontend Build & Unit Tests** | `make test` -> `tsc --noEmit && vite build && vitest run` | **PASS (4 passed in 783ms)** | Password toggle, Welcome Skip persistence, viewer RBAC restrictions, admin light-theme switch & user roster, Test Lab dataset catalog |
| **Browser E2E + WCAG 2.2 AA** | `pnpm exec playwright test --reporter=list` | **3 passed (23.7s)** | Desktop (`1280x800`), Tablet (`768x1024`), Phone (`390x844`), `@axe-core/playwright` (`wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa`), 10 UI screenshots |

## 2. Live Runtime & Latency Measurements
Measured directly against the running Docker Compose deployment (`127.0.0.1:6680` Nginx proxy -> `127.0.0.1:9999` FastAPI backend, `61,408` persisted production rows in SQLite WAL):

| Endpoint | Min Latency | Avg Latency (n=3) | Max Latency | Payload Size |
| :--- | :---: | :---: | :---: | :---: |
| `GET /health` | — | **12.99 ms** | — | — |
| `POST /api/v1/auth/login` | — | **71.59 ms** | — | JWT (`260k` PBKDF2) |
| `GET /api/v1/analytics/overview` | 28.34 ms | **28.79 ms** | 29.04 ms | 2,154 B |
| `GET /api/v1/onboarding/status` | 4.46 ms | **4.85 ms** | 5.42 ms | 1,242 B |
| `GET /api/v1/test-lab/datasets` | 3.47 ms | **4.15 ms** | 5.04 ms | 4,448 B |
| `GET /api/v1/test-lab/datasets/dataset_e_large/download` | 33.68 ms | **34.84 ms** | 36.33 ms | 63,211 B (500 rows) |
| `GET /api/v1/transactions?limit=50` | 329.41 ms | **332.63 ms** | 335.80 ms | 99,130 B |

## 3. Defects Discovered & Fixed During QA / Accessibility Testing
1. **WCAG 2.2 AA Primary Button Contrast (`3.67:1` < `4.5:1`)**: Caught by `@axe-core/playwright` on initial login scan (`#ffffff` on `#3b82f6`). Remediated by setting `--btn-bg: #2563eb` (`5.17:1` dark mode) and `#1d4ed8` (`6.7:1` light mode) in [`tokens.css`](../frontend/src/styles/tokens.css).
2. **Light-Theme Risk Badge Contrast (`4.27:1` < `4.5:1`)**: Caught by `@axe-core/playwright` on `admin-light` view (`#15803d` on `#e3f0e8`). Darkened light-theme risk tokens (`--low: #166534`, `--medium: #854d0e`, `--high: #9a3412`, `--critical: #991b1b`, `--sim: #6b21a8`) to clear `> 5.5:1`.
3. **Keyboard-Focusable Scrollable Tables**: Caught by `@axe-core/playwright` (`scrollable-region-focusable`). Added `tabIndex={0}` across all `.table-wrap` table containers.
4. **Anomaly Modal State Reset Bug**: Opening `AnomalyDetailModal` previously included parent `onClose` in `useEffect` dependencies, clearing `title`/`notes`/`msg` when background overview reloads occurred. Scoped reset strictly to `[transactionId, riskLevel]`.
5. **Independent Code/Security Review Remediations**: Converted simulator SSE streaming generator to `async def` with `MAX_SUBSCRIBERS_PER_SESSION = 5`, scoped non-admin simulation reset deletions safely, enforced `is_simulated=False` even when `?source=simulation` is queried without `include_simulated=true`, populated `is_simulated` on `POST`/`PATCH /investigations`, and guarded concurrent onboarding row creation against `IntegrityError`.

## 4. Captured UX Evidence (`docs/screenshots/ux/`)
| Screenshot | Coverage |
| :--- | :--- |
| [`01_login.png`](screenshots/ux/01_login.png) | Two-column institutional sign-in shell, health badge, password toggle, zero exposed credentials |
| [`02_onboarding_welcome.png`](screenshots/ux/02_onboarding_welcome.png) | Role-specific analyst Welcome modal with plain-English glossary & skip control |
| [`03_guided_tour.png`](screenshots/ux/03_guided_tour.png) | Active `driver.js` spotlight tour across Overview KPIs |
| [`04_overview_dark.png`](screenshots/ux/04_overview_dark.png) | Dark Slate theme overview, Getting Started checklist, `61,408` production trades |
| [`05_investigations.png`](screenshots/ux/05_investigations.png) | Case triage table, status update, inline notes edit, and audit log |
| [`06_test_lab.png`](screenshots/ux/06_test_lab.png) | Synthetic CSV packs, schema dictionary, and pre-upload validation UI |
| [`07_live_simulator.png`](screenshots/ux/07_live_simulator.png) | Real-time SSE live simulator streaming sub-threshold structuring anomalies (`[SIM]`) |
| [`08_admin_light.png`](screenshots/ux/08_admin_light.png) | Crisp Light theme Admin Console user roster, provisioning form, and security posture |
| [`09_mobile_overview.png`](screenshots/ux/09_mobile_overview.png) | Responsive `390x844` mobile phone Overview layout (`scrollWidth <= innerWidth`) |
| [`10_mobile_transactions.png`](screenshots/ux/10_mobile_transactions.png) | Mobile stacked `.mobile-cards-only` cards with `>= 44px` touch buttons |
