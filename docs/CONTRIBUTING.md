# Contributor Architecture & Review Guide

> See also the concise quick-start checklist in root [`CONTRIBUTING.md`](../CONTRIBUTING.md).

## 1. Repository Boundaries
- **`backend/app/api/v1/`**: Thin FastAPI routers validating schemas and enforcing `require_roles(...)`. Keep domain logic in `app/services/`.
- **`backend/app/services/`**:
  - `analysis_service.py`: Shared unified ingestion + SQLite transaction boundaries for both live JSON APIs and CSV batches.
  - `risk_engine.py`: Hybrid scoring combining `ml_predictor.py` (`iforest-v1.0.0`) + 8 deterministic rules + **Policy D4** (`effective_ml >= 65.0` preservation).
  - `simulator_service.py`: Bounded SSE `SimulationManager` spawning isolated short-lived SQLAlchemy sessions per tick.
- **`frontend/src/`**: Strict TypeScript modular React panels (`OverviewPanel`, `IngestPanel`, `TransactionsPanel`, `TestLabPanel`, `SimulatorPanel`, `InvestigationsPanel`, `AdminPanel`) styled via design tokens in `styles/tokens.css`.

## 2. Pull Request & Review Checklist
1. Rebase or branch cleanly from target integration branch (`feat/...`, `fix/...`, `docs/...`, `chore/...`).
2. Follow Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`).
3. Ensure `make lint`, `make format-check`, and `make test` succeed with zero warnings.
4. If altering UI layouts, modals, or tables, run `make test-e2e` against `http://127.0.0.1:6680` and confirm `AxeBuilder` (`wcag22aa`) reports `0` serious/critical findings.
5. Never commit generated screenshots unless updating documentation intentionally, and never commit `.env`, `.state/`, or SQLite databases.
