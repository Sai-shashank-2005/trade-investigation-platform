# CI/CD & Repository Automation Architecture

## 1. GitHub Actions Workflows

### Continuous Integration ([`.github/workflows/ci.yml`](../.github/workflows/ci.yml))
- **Triggers**: Pushes to `main`, `feat/**`, `fix/**` and pull requests targeting `main`.
- **Permissions**: Least-privilege `contents: read`.
- **Jobs**:
  1. **`backend`**: Python `3.12`, pip caching (`backend/pyproject.toml`), `pip install ".[dev]"`, `ruff check`, `ruff format --check`, `mypy app`, `pytest -v`, and `pip-audit --skip-editable`.
  2. **`frontend`**: Node `22`, `pnpm 9.15.4` with lockfile caching (`frontend/pnpm-lock.yaml`), `pnpm install --frozen-lockfile`, `pnpm lint` (Biome), `pnpm format:check`, `pnpm typecheck` (`tsc --noEmit`), `pnpm test` (Vitest), `pnpm build`, and `pnpm audit --audit-level=low`.
  3. **`docker-compose-validate`**: Validates `docker compose --env-file .env.example config --quiet` using an inline placeholder secret (no repo secrets exposed).

> **Action Pinning Note**: Third-party GitHub Actions (`actions/checkout@v4`, `actions/setup-python@v5`, `actions/setup-node@v4`, `pnpm/action-setup@v4`, `github/codeql-action/*@v3`) currently track major version tags rather than raw commit SHAs because external SHA lookup is offline-verified later when connecting to GitHub. Pinning exact commit SHAs is recommended prior to production CI enforcement.

### Security Static Analysis ([`.github/workflows/codeql.yml`](../.github/workflows/codeql.yml))
- Runs weekly (`Mon 03:30 UTC`) and on `main` pushes/PRs across `python` and `javascript-typescript` using `actions: read`, `contents: read`, `security-events: write`.

---

## 2. Dependency Management ([`.github/dependabot.yml`](../.github/dependabot.yml))
- Single coherent update source configured weekly for `pip` (`/backend`), `npm` (`/frontend`), and `github-actions` (`/`)—preventing conflicting pull requests from multiple dependency bots (no Renovate duplication).

---

## 3. Local Pre-Commit Hooks ([`.pre-commit-config.yaml`](../.pre-commit-config.yaml))
Runs project-local `ruff check`, `ruff format --check`, `mypy app`, `pnpm lint`, `pnpm format:check`, and `pnpm typecheck` natively without requiring external network hook mirrors on every commit.
