---
name: devops-deploy
description: >-
  Use when building Docker images, deploying with Docker Compose, verifying port
  availability and health checks, testing persistence, or compiling the final report.
---

# Docker Deployment, Health Checks & Final Reporting

## Steps
1. Verify host ports `6666` (frontend) and `9999` (backend) are free before binding.
2. Build and start with `docker compose up -d --build`.
3. Verify Alembic migrations applied cleanly, AI model artifacts loaded, `/health` returns 200, `/docs` loads, and frontend reaches backend APIs.
4. Verify SQLite persistence across container restart (`docker compose restart`) and execute production smoke tests.
5. Record only directly observed URLs, metrics, and test counts in the final report.
