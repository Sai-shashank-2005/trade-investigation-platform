# Role-Based Onboarding & Guided Walkthroughs

## 1. Architecture Overview
Onboarding state is stored per user in SQLite via [`UserOnboardingState`](../backend/app/models/user_onboarding.py) (Alembic migration `0003_onboarding_and_sim`) and exposed through authenticated endpoints:

- `GET /api/v1/onboarding/status`: Returns the caller's persisted onboarding status (`NOT_STARTED`, `IN_PROGRESS`, `COMPLETED`, `SKIPPED`), active `current_step`, role-specific `checklist_items`, checklist completion map, and `role_changed` flag (if their server role changed since last session).
- `PATCH /api/v1/onboarding/status`: Persists step progression (`current_step`), completion/skip transitions (`status`), checklist item toggles (`complete_checklist_item`), checklist banner dismissal (`checklist_dismissed`), or explicit onboarding reset (`reset: true`).

## 2. Welcome Experience & Optional Skip
When an authenticated user has `status === "NOT_STARTED"`, [`OnboardingWelcomeModal`](../frontend/src/components/onboarding/OnboardingWelcomeModal.tsx) greets them with their verified server role summary and plain-English surveillance terminology (`Hybrid Score`, `Policy D4`, `Simulation Isolation`, `Server-Side RBAC`), offering:
- **Start guided tour**: Begins the multi-step `driver.js` walkthrough tailored to their role.
- **Resume tour**: Appears automatically when `status === "IN_PROGRESS"` at the last saved `current_step`.
- **Skip introduction** (or `Escape`): Persists `status = "SKIPPED"` immediately on the server so subsequent page reloads or logins never re-open the modal automatically.

## 3. Guided Walkthroughs (`driver.js`)
[`useProductTour.ts`](../frontend/src/components/onboarding/useProductTour.ts) and [`tourDefinitions.ts`](../frontend/src/components/onboarding/tourDefinitions.ts) orchestrate cross-tab spotlight tours with **Next**, **Back**, close/skip controls, and automatic tab navigation (`waitForSelector`):

| Role | Tour Stops | Highlighted Targets |
| :--- | :---: | :--- |
| **`viewer`** | 5 stops | Overview KPIs -> Nav Transactions -> Transactions Table -> Investigations Queue -> Test Lab Datasets & Schema |
| **`analyst`** | 6 stops | Surveillance Dashboard -> Test Lab Datasets -> Pre-Upload Inspection -> Live Simulator Controls -> Transactions Triage -> Investigation Lifecycle |
| **`admin`** | 5 stops | System & Surveillance KPIs -> User & Role Roster -> Security & Runtime Oversight -> Audit Trail -> Live Simulator |

Users can also launch standalone contextual feature tours (`test_lab_tour`, `simulator_tour`) or replay/reset their walkthrough at any time from the top-bar **Help** menu.

## 4. Role-Specific Getting Started Checklist
[`GettingStartedChecklist`](../frontend/src/components/onboarding/GettingStartedChecklist.tsx) renders on the **Overview** workspace with persistent per-item checkboxes, completion percentage counter (`N of M steps completed`), single-click `Guide me` launchers, `Replay tour`, and server-persisted dismissal.
