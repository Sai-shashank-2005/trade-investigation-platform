---
name: repo-architecture
description: >-
  Use when performing repository reconnaissance, GitNexus code intelligence
  analysis, or architecture planning before implementing modules or structural changes.
---

# Repository Analysis & Architecture Planning

## Steps
1. Inspect repository status, branches, recent commits, and existing files (`git status -sb`, `git log -n 10 --oneline`).
2. Index or refresh GitNexus (`gitnexus analyze`) and query symbol context/impact via GitNexus MCP before editing shared interfaces.
3. Define clean module boundaries, SQLite/SQLAlchemy schemas, Pydantic contracts, and API routes without unnecessary microservices.
4. Record the milestone plan and update `.state/task_state.json` via `scripts/state_manager.py`.
