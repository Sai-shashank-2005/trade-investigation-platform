---
name: backend-api-db
description: >-
  Use when implementing FastAPI endpoints, service-layer business logic,
  SQLAlchemy models, Alembic migrations, or JWT authentication and RBAC.
---

# Backend, API, Database & Authentication

## Steps
1. Keep route handlers thin in `backend/app/api/v1/`; place all business logic in `backend/app/services/`.
2. Define strict Pydantic v2 request/response schemas in `backend/app/schemas/`.
3. Ensure SQLite runs with WAL mode, foreign keys enabled, and busy timeout for concurrent live/batch ingestion.
4. Manage schema changes exclusively with Alembic migrations (`alembic upgrade head`); test migrations on a fresh DB.
5. Enforce JWT validation and server-side RBAC (`viewer`, `analyst`, `admin`) plus audit logging on state-changing operations.
