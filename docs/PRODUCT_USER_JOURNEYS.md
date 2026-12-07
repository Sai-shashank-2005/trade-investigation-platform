# Product Discovery, Verified Roles & User Journeys (`docs/PRODUCT_USER_JOURNEYS.md`)

> **Backend Authority**: FastAPI server-side `require_roles(...)` decorators (`backend/app/api/v1/*.py`) and `User.role` (`Literal["viewer", "analyst", "admin"]`) are the single source of truth for permissions. Frontend navigation visibility never replaces backend authorization.

---

## 1. Actually Implemented Backend Roles vs. Planned Future Roles

| Role | Backend Status | Description & Primary Persona |
| :--- | :--- | :--- |
| **`viewer`** | **Implemented** (`auth_service.py`, `require_roles("viewer", "analyst", "admin")`) | Read-only Compliance Reviewer / Executive Auditor. Inspects surveillance KPIs, transaction history, risk explanations, open/resolved investigation cases, and Test Lab dataset schemas/downloads; exports formula-safe CSV reports. |
| **`analyst`** | **Implemented** (`require_roles("analyst", "admin")`) | Surveillance Analyst & Investigator. Ingests live trades and CSV batches, runs isolated live trade simulations, investigates anomalies, opens/assigns/escalates/resolves cases, updates investigation notes, and inspects audit trails. |
| **`admin`** | **Implemented** (`require_roles("admin")` + all `analyst` rights) | Platform & Security Administrator. Manages user provisioning and role assignment (`GET /auth/users`, `POST /auth/users`), oversees rate-limit/system posture, audits platform activity, and accesses all analyst & testing capabilities. |
| **`investigator`** *(dedicated role)* | **Not Yet Implemented (Future)** | Currently merged with `analyst` permissions (`POST/PATCH /investigations`). Documented as future granular RBAC separation if read/triage vs. ingestion duties must split. |
| **`auditor`** *(dedicated role)* | **Not Yet Implemented (Future)** | Currently `viewer` covers read-only transaction/case inspection while `GET /audit-logs` requires `analyst` or `admin`. Dedicated read-only `auditor` access to `/audit-logs` is planned for future compliance separation. |

---

## 2. Permission Matrix (Verified Against Backend Routes)

| Capability / API Route | `viewer` | `analyst` | `admin` |
| :--- | :---: | :---: | :---: |
| `GET /api/v1/analytics/overview` | Allow | Allow | Allow |
| `GET /api/v1/transactions`, `/{id}`, `/export` | Allow | Allow | Allow |
| `GET /api/v1/investigations` | Allow | Allow | Allow |
| `GET/PATCH /api/v1/onboarding/status` | Allow | Allow | Allow |
| `GET /api/v1/test-lab/datasets` & `/download` | Allow | Allow | Allow |
| `POST /api/v1/live-trades`, `POST /api/v1/transactions/upload` | `403` | Allow | Allow |
| `POST/PATCH /api/v1/investigations` | `403` | Allow | Allow |
| `GET /api/v1/audit-logs`, `GET /api/v1/auth/users` | `403` | Allow | Allow |
| `POST/DELETE /api/v1/simulator/*` | `403` | Allow | Allow |
| `POST /api/v1/auth/users` | `403` | `403` | Allow |

---

## 3. Role Journeys & First-Time Learning Needs

### Persona 1: `viewer` (Compliance & Risk Reviewer)
- **Responsibilities**: Monitor portfolio anomaly rates, inspect individual trade explanations (`ml_score`, `rule_score`, `hybrid_score`, feature z-scores), track case progress, download synthetic sample schemas/CSVs for compliance reference, and export formula-safe CSV extracts.
- **Dashboard & Onboarding Focus**: Explain why an alert (`>= 60`) is *suspicious*, not proven fraud; explain `Policy D4` hybrid scoring clearly; show read-only boundaries transparently without cluttering UI with disabled write forms; offer `Viewer Walkthrough` (Overview -> Transactions -> Risk Explanation -> Investigations -> Test Lab Schema).
- **Getting-Started Checklist**: Understand Overview KPIs -> Explore Transaction Filters -> Inspect a Risk Explanation -> Review Investigation Queue -> Export CSV / View Schema.

### Persona 2: `analyst` (Surveillance Analyst & Case Investigator)
- **Responsibilities**: Triage incoming live/CSV transactions, test detection edge cases via Test Lab & Live Simulator without polluting production metrics, escalate flagged anomalies into cases, transition case statuses (`open -> in_review -> escalated -> resolved_*`), record notes, and audit operational events.
- **Dashboard & Onboarding Focus**: Unified Ingestion (`Test Lab` CSV + Live Form), `Live Simulator` streaming scenarios & isolation rules (`[SIM]` badge), Anomaly Triage Modal -> Case Creation, Investigation Lifecycle updates, and Audit Log review.
- **Getting-Started Checklist**: Review Surveillance Overview -> Download/Upload a Test Lab CSV -> Run a Live Simulation Scenario -> Inspect Flagged Anomaly & Open Case -> Transition Case Status & Verify Audit Log.

### Persona 3: `admin` (Platform & Security Administrator)
- **Responsibilities**: Provision and assign user roles safely (`viewer`, `analyst`, `admin`), verify model/database health and login rate-limit posture, inspect audit logs across all operators, and oversee isolated simulation/test governance.
- **Dashboard & Onboarding Focus**: Administration Console (User Provisioning, Role Roster, Security/System Status), Audit Trail, plus full Surveillance & Testing access.
- **Getting-Started Checklist**: Inspect System & Security Posture -> Review User Roster & Roles -> Inspect Audit Trail -> Understand Simulation Isolation -> Complete End-to-End Triage Check.
