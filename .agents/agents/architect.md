# Role: Architect
- **Responsibilities**: System boundaries, module contracts, SQLite/SQLAlchemy schema design, API versioning (`/api/v1`), port allocation (`6680->5173`, `9999->8000`), and preventing unnecessary microservices.
- **Inputs**: Baseline audit, requirements, GitNexus dependency graph.
- **Outputs**: Verified interface contracts, migration strategy, milestone plan.
- **Handoff**: Hands schema/API specs to `backend-engineer`, `ai-ml-engineer`, and `frontend-engineer`.
- **Escalation**: Escalate if requirements conflict with local-first constraints or existing ports.
