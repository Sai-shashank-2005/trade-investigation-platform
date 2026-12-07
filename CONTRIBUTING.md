# Contributing to Trade Sentinel AI

Thank you for contributing to **Trade Sentinel AI**. Please follow these engineering, testing, and Git workflow standards to keep reviews crisp and regressions near zero.

---

## 1. Local Setup
1. Fork and clone the repository:
   ```bash
   git clone https://github.com/Sai-shashank-2005/trade-investigation-platform.git
   cd trade-investigation-platform
   make setup
   make up
   ```
2. See [`docs/DEVELOPMENT_GUIDE.md`](docs/DEVELOPMENT_GUIDE.md) for local hot-reload (`make dev`), environment variables, and database migration commands.
3. Optional: install pre-commit hooks cleanly:
   ```bash
   pip install pre-commit
   pre-commit install
   ```

---

## 2. Branching & Commit Conventions
- **Branch naming**:
  - `feat/<short-scope>` for backward-compatible features
  - `fix/<short-scope>` for bug fixes
  - `docs/<short-scope>` for documentation updates
  - `chore/<short-scope>` for CI, build, and dependency tasks
- **Conventional Commits**:
  ```text
  feat: add transaction simulation reset scoping
  fix: correct WCAG contrast token in light mode
  docs: improve onboarding walkthrough guide
  test: add investigation note edit coverage
  refactor: simplify investigation response lookup
  chore: add Biome and Mypy checks to Makefile
  ```
- Never commit `.env`, SQLite `.db`/`.db-wal` files, secrets, or `.state/` runtime logs.

---

## 3. Quality Gates Required Before Opening a PR
Run every gate cleanly from the repository root:
```bash
make lint          # Ruff check + Mypy (backend) + Biome lint + tsc --noEmit (frontend)
make format-check  # Ruff format check + Biome format check
make test          # Backend pytest (32+) + Frontend production build & Vitest (4+)
```
If modifying UI or API workflows, also verify the live Docker stack:
```bash
make up
make health
make test-e2e      # Playwright E2E + @axe-core/playwright WCAG 2.2 AA audit
```

---

## 4. AI & Security Invariants
- Never modify offline `IsolationForest` training splits or retrain/fit per live request.
- Never silently dilute **Policy D4** hybrid scoring (`effective_ml >= 65.0` non-suppression) without re-evaluating held-out synthetic and structuring benchmarks.
- Keep `viewer`, `analyst`, and `admin` RBAC checks strictly enforced server-side in FastAPI dependencies.
- Keep Test Lab (`is_simulated=true`) and Live Simulator records isolated from production KPIs and rule counters.

For deeper contribution notes, read [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md).
