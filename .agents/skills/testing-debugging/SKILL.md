---
name: testing-debugging
description: >-
  Use when running backend pytest suites, frontend typecheck/build/Vitest,
  Playwright browser end-to-end tests, or executing the failure repair loop.
---

# Automated Testing, Debugging & Browser E2E

## Steps
1. Backend gate: run `pytest` covering unit, API, validation, DB persistence, Alembic migrations, auth/RBAC, AI pipeline, security, regression, and `/health`.
2. Frontend gate: run `tsc --noEmit`, `pnpm build`, component tests, and Playwright E2E tests against the running stack (`http://localhost:6666`).
3. On any failure: capture full error output -> reproduce minimally -> fix root cause -> rerun failed + regression tests (bounded retries).
4. Never skip or weaken assertions to make a gate pass.
