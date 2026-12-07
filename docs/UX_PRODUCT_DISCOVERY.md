# Trade Sentinel AI — UX & Product Discovery

## 1. Purpose
This discovery record summarizes the UI/UX product gaps identified in the `v1.0.0` baseline of Trade Sentinel AI and documents the enterprise product transformation goals implemented on branch `feat/enterprise-product-transformation`.

## 2. Baseline Pain Points (`v1.0.0`)
1. **Single-tier flat navigation**: Top tab strip lacked workspace hierarchy, persistent role indicators, and theme flexibility (`Dark Slate` only).
2. **Authentication clarity**: Login lacked password visibility toggling, explicit validation feedback before network requests, rate-limit `429` messaging, and session-expiry / clean-logout notices.
3. **Zero first-time guidance**: New operators landed directly on raw KPI metrics with no role-specific orientation, guided feature walkthroughs, skip/replay controls, or onboarding persistence across sessions.
4. **No built-in safe testing datasets**: Evaluating CSV parsing, malformed-row diagnostics, or sub-threshold anomalies required constructing synthetic CSVs externally.
5. **No isolated streaming sandbox**: Live demonstration required single manual trade forms; running synthetic streams risks polluting production overview KPIs (`61,408+` ledger rows).
6. **Limited admin & mobile workflows**: Administrators had no UI console for listing/creating users; phone viewports rendered wide HTML tables with minimal touch sizing.

## 3. Target User Roles
Trade Sentinel AI currently implements three authoritative backend RBAC roles (`viewer`, `analyst`, `admin`) enforced server-side on every FastAPI route. Extended compliance roles (`investigator`, `auditor`) remain documented as planned future extensions in [`PRODUCT_USER_JOURNEYS.md`](PRODUCT_USER_JOURNEYS.md).

- **`viewer`**: Compliance Reviewer — read-only surveillance metrics, transaction filters, anomaly explanations, investigation notes, Test Lab schema & dataset downloads.
- **`analyst`**: Surveillance Analyst — live ingestion, Test Lab inspection & CSV uploads, isolated Live Simulator streams, Anomaly Detail escalation, Investigation status/note management, and Audit Trail visibility.
- **`admin`**: Platform Administrator — all analyst capabilities plus Admin Console user provisioning (`GET/POST /api/v1/auth/users`), system security oversight, and onboarding tour reset/replay.

## 4. Transformation Principles
- **Preserve Core Engine Integrity**: Offline `IsolationForest` (`iforest-v1.0.0`), `Policy D4` hybrid scoring, and held-out benchmark baselines remain unchanged.
- **Strict Simulation Isolation**: Every Test Lab (`[SIM]` option) and Live Simulator record sets `is_simulated=True` and stays excluded from production KPIs, rule counters, default ledger tables, and exports unless explicitly requested.
- **Measurable Quality & Accessibility**: Verified via `@axe-core/playwright` WCAG 2.2 AA rulesets across desktop, tablet (`768x1024`), and mobile (`390x844`).

## 5. Related Documents
- Tooling evaluation: [`UX_RESEARCH_AND_TOOLING.md`](UX_RESEARCH_AND_TOOLING.md)
- Role journeys & RBAC matrix: [`PRODUCT_USER_JOURNEYS.md`](PRODUCT_USER_JOURNEYS.md)
- Institutional design tokens: [`DESIGN_SYSTEM.md`](DESIGN_SYSTEM.md)
