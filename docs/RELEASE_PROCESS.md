# Release Engineering & Semantic Versioning Process

## 1. Versioning Policy ([SemVer 2.0.0](https://semver.org/))
- **`MAJOR` (`X.0.0`)**: Breaking API schema/endpoint removals, incompatible database schema resets, or fundamental scoring scale changes.
- **`MINOR` (`0.X.0`)**: Backward-compatible new features (`Test Lab`, `Live Simulator`, onboarding persistence, developer tooling, brand identity) and additive Alembic migrations.
- **`PATCH` (`0.0.X`)**: Backward-compatible bug fixes, security dependency updates, contrast/accessibility fixes, and documentation clarifications.

> **Current Repository Baseline**: `v1.0.0` (`eb6de87`, annotated tag `6cafa9d`) is published on `main`. Upcoming `v1.1.0` (enterprise UX/simulation) and `v1.2.0` (branding/DX/CI) milestones are staged cleanly on feature branches and must be merged/tagged explicitly only by the repository maintainer.

---

## 2. Pre-Release Gate Checklist
Before tagging any version (`vX.Y.Z`):
1. Confirm `CHANGELOG.md` moves entries from `Unreleased` to `[X.Y.Z] - YYYY-MM-DD`.
2. Confirm version strings across [`frontend/package.json`](../frontend/package.json), [`backend/pyproject.toml`](../backend/pyproject.toml), UI labels (`App.tsx`), and README/docs match consistently.
3. Run all automated gates on the exact release candidate commit:
   ```bash
   make lint
   make format-check
   make test
   make up && make health && make test-e2e
   make audit
   ```
4. Verify git working tree contains zero untracked scratch/secret files (`git status --short`), `.env` is excluded (`git ls-files .env` empty), and container builds succeed cleanly with `--frozen-lockfile`.
5. Wait for GitHub Actions `CI` and `CodeQL` green checks on `main`, then create an explicit annotated Git tag (`git tag -a vX.Y.Z -m "Release vX.Y.Z"`). Never overwrite or move existing release tags such as `v1.0.0`.
