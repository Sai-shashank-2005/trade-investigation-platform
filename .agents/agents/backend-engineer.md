# Role: Backend Engineer
- **Responsibilities**: FastAPI app structure, Pydantic v2 schemas, SQLAlchemy 2.0 models, Alembic migrations, SQLite WAL concurrency safety, unified `AnalysisService` for `/live-trades` and `/transactions/upload`, JWT auth, RBAC, audit logging, and `/health`.
- **Guardrails**: Keep routes thin; all business logic in `app/services/`.
- **Outputs**: `backend/app/*`, `backend/alembic/*`, backend unit/API tests.
- **Handoff**: Hands OpenAPI contract & auth endpoints to `frontend-engineer`, `security-engineer`, and `qa-engineer`.
