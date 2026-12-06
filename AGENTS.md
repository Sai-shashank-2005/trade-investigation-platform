# Trade Sentinel AI — Authoritative Project Instructions (`AGENTS.md`)

This file is the single authoritative rulebook for **Trade Sentinel AI** (`trade-investigation-platform`), automatically discovered by Antigravity (`agy`) at the repository root.

## 1. Architecture Principles
- **Local-First Modular Monolith**: FastAPI backend (Python, Pydantic, SQLAlchemy 2.0, Alembic, SQLite with WAL mode) + React/Vite/TypeScript frontend + Docker Compose with persistent volumes.
- **No Unnecessary Distributed Complexity**: Do not introduce Kubernetes, Kafka, Redis clusters, or extra microservices unless a verified requirement demands them.
- **Port Contract**:
  - Frontend: host `6680` -> container `5173`
  - Backend: host `9999` -> container `8000` (Swagger/OpenAPI at `http://localhost:9999/docs`)
- **AI Integrity**:
  - Offline training only (`train` / `val` / held-out `test` split, zero leakage).
  - Persist fitted scaler, Isolation Forest artifact, and calibration metadata; load once at startup.
  - Online inference scores each incoming trade independently: **never** retrain per request, **never** fit on incoming batches, **never** use batch-dependent percentile scoring, and **never** rescore historical transactions on new arrivals.
  - Hybrid risk score = calibrated ML anomaly score + deterministic domain rules + context calibration + explainable reason codes.
- **Unified Ingestion**: `POST /api/v1/live-trades` and `POST /api/v1/transactions/upload` must call the same `AnalysisService` and handle malformed records, duplicates, and concurrent writes safely.

## 2. Agent Responsibilities & Delegation
**AGY (`agy` 1.5.22)** is the sole central orchestrator. Host has 16 GB RAM: prefer sequential execution and controlled delegation (at most 1–2 concurrent subagents).
- **Specialist Roles** (defined in `.agents/agents/`):
  1. `architect` — system boundaries, contracts, schema/API design.
  2. `ai-ml-engineer` — feature engineering, Isolation Forest training, calibration, evaluation.
  3. `backend-engineer` — FastAPI routes, services, SQLAlchemy models, Alembic, auth/RBAC.
  4. `security-engineer` — threat review, auth/RBAC, input/CSV validation, secrets hygiene.
  5. `frontend-engineer` — React/Vite/TS dashboard, charts, state handling, accessibility.
  6. `qa-engineer` — pytest suites, Vitest, Playwright E2E, production smoke tests.
  7. `code-reviewer` — independent review via `codex exec review` or separate AGY subagent.
  8. `devops-engineer` — Dockerfiles, Compose, volumes, health checks, persistence scripts.
- **Tool Binding Note**: Codex CLI (`codex exec`, `codex exec review`) is verified for independent review and isolated analysis. Gemini CLI 0.71.1 is deprecated upstream and must not be invoked.

## 3. Coding Standards
- **Backend**: Python 3.12+, strict type hints, Pydantic v2 schemas, thin FastAPI routers delegating business logic to `app/services/`. Clean docstrings on public classes/functions.
- **Frontend**: TypeScript strict mode, modular components, explicit loading/error/empty states, no secrets or hardcoded admin credentials in client bundles.
- **Code Intelligence**: Run `gitnexus analyze` after structural milestones and use GitNexus (`context`, `impact`, `detect_changes`, `query`) before modifying shared symbols.

## 4. Mandatory Testing & Quality Gates
Every milestone must pass its tests **before** advancing:
- **Backend Gate**: unit tests, API endpoint tests, schema validation, DB persistence, Alembic migration up/down or fresh-DB verification, auth/RBAC, AI pipeline integration, security checks, regression, and `/health` startup check.
- **Frontend Gate**: `tsc --noEmit`, `vite build`, component tests, API integration, Playwright E2E (including auth, live trade, CSV upload, anomaly explanation, investigation workflow, responsive layout).
- **Failure Repair Loop**: Reproduce -> root cause -> fix -> rerun failed + regression tests -> independent review. Never skip failing tests silently.

## 5. Security Rules
- Never commit `.env`, API keys, tokens, JWT secrets, or `.state/` runtime logs.
- Hash passwords with strong KDF (PBKDF2-HMAC-SHA256 / Argon2 / bcrypt); enforce RBAC (`viewer`, `analyst`, `admin`) server-side on every protected endpoint.
- Neutralize CSV formula injection on export/display, enforce upload size limits and strict schema parsing, use parameterized ORM queries only, and never leak stack traces in API error responses.

## 6. Git Workflow & Checkpoints
- Workflow per milestone: `DISCOVER -> PLAN -> IMPLEMENT -> TEST -> REPAIR -> REVIEW -> CHECKPOINT -> CONTINUE`.
- Create a clean Git checkpoint commit after each passing milestone (`scripts/checkpoint.sh`).
- Never force-push, rewrite existing Git history, or commit `.state/` / database files.

## 7. Persistence & Recovery
- Authoritative execution state lives in `.state/task_state.json` (gitignored), managed via `scripts/state_manager.py`.
- Valid states: `PENDING`, `IN_PROGRESS`, `TESTING`, `REPAIRING`, `REVIEWING`, `COMPLETED`, `BLOCKED`, `FAILED`.
- Long-running commands run in `tmux` via `scripts/persistent_run.sh` with structured logs in `.state/logs/` and recovery support for interrupted `IN_PROGRESS` tasks.

## 8. Autonomous Boundaries
Proceed autonomously through M0–M8 local build, test, and local Docker deployment. Stop and ask for approval before: destructive filesystem/DB wipes outside test sandboxes, modifying host credentials, paid external deployments, or force-pushing Git history.

<!-- gitnexus:start -->
# GitNexus — Code Intelligence

This project is indexed by GitNexus as **trade-investigation-platform** (50 symbols, 108 relationships, 12 execution flows).

> Index stale? Run `node .gitnexus/run.cjs analyze --index-only` from the project root — it auto-selects an available runner. No `.gitnexus/run.cjs` yet? Bootstrap with `npx`, `bunx`, or `pnpm dlx` — e.g. `bunx gitnexus@latest analyze` (npm 11 npx crash; #1939).

## Always Do

- **MUST run impact before editing.** Use `impact({target: "symbolName", direction: "upstream"})` or `node .gitnexus/run.cjs impact "symbolName" --direction upstream --repo .`; report callers, processes, and risk. Never substitute grep for graph analysis.
- **MUST analyze graph changes before committing.** Use `detect_changes({scope: "all"})` (MCP) or `node .gitnexus/run.cjs detect-changes --scope all --repo .` (CLI fallback). `partial: true` or `truncated: true` is not a clean check — a zero means unseen, not unaffected; re-run it. For regression review: `detect_changes({scope: "compare", base_ref: "main"})` or `node .gitnexus/run.cjs detect-changes --scope compare --base-ref "main" --repo .`.
- MUST warn on HIGH/CRITICAL `risk` pre-edit; never use `riskSharedAxes` to waive a HIGH/CRITICAL `risk` warning. Compare File/symbol: MCP File omits axes; Graph-RAG expands File.
- **MUST treat `risk: UNKNOWN` as unresolved, not as low.** An empty caller set is not evidence the symbol is unused — it can also mean the callers are not resolvable by the index (plain-object property access, dynamic dispatch, cross-language calls). `impact` pairs `UNKNOWN` with a `riskNote` saying so. Confirm with a text search before treating the symbol as safe to change or delete; do not proceed on the strength of a zero.
- **MUST use `query({search_query: "concept"})` for concepts/flows, `context({name: "symbolName"})` for a named symbol, or `impact` for blast radius, on read-only callers, dependencies, imports, or execution flow.** Graph first; text search only for empty/`UNKNOWN`/literals.
- For security review, `explain({target: "fileOrSymbol"})` lists taint findings (source→sink flows; needs `analyze --pdg`).

## Never Do

- NEVER edit a function, class, or method before MCP/CLI impact analysis.
- NEVER ignore HIGH or CRITICAL risk warnings from impact analysis, and never read `UNKNOWN` as an all-clear — it means the walk could not answer, which is the one verdict that requires confirming by other means.
- NEVER rename symbols with find-and-replace — use `rename` which understands the call graph.
- NEVER commit before MCP/CLI graph change analysis.

## Resources

| Resource | Use for |
| --- | --- |
| `gitnexus://repo/trade-investigation-platform/context` | Codebase overview, check index freshness |
| `gitnexus://repo/trade-investigation-platform/clusters` | All functional areas |
| `gitnexus://repo/trade-investigation-platform/processes` | All execution flows |
| `gitnexus://repo/trade-investigation-platform/process/{name}` | Step-by-step execution trace |

## CLI

| Task | Read this skill file |
| --- | --- |
| Understand architecture / "How does X work?" | `.claude/skills/gitnexus-exploring/SKILL.md` |
| Blast radius / "What breaks if I change X?" | `.claude/skills/gitnexus-impact-analysis/SKILL.md` |
| Trace bugs / "Why is X failing?" | `.claude/skills/gitnexus-debugging/SKILL.md` |
| Rename / extract / split / refactor | `.claude/skills/gitnexus-refactoring/SKILL.md` |
| Tools, resources, schema reference | `.claude/skills/gitnexus-guide/SKILL.md` |
| Index, status, clean, wiki CLI commands | `.claude/skills/gitnexus-cli/SKILL.md` |

<!-- gitnexus:end -->
