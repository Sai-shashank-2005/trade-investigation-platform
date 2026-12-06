# Trade Sentinel AI (`trade-investigation-platform`)

Local-first AI-powered trade anomaly detection and investigation platform.

## Architecture Overview
- **Frontend**: React, Vite, TypeScript (`http://localhost:6666` -> container `5173`)
- **Backend**: FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, SQLite WAL (`http://localhost:9999`, docs at `/docs` -> container `8000`)
- **AI Engine**: Offline-trained Isolation Forest + StandardScaler + training-calibrated bounds + deterministic financial surveillance rules + hybrid explainable risk scoring
- **Orchestration & Persistence**: Antigravity (`agy`), `.agents/agents/`, `.agents/skills/`, `AGENTS.md`, GitNexus code intelligence, `tmux` + `.state/task_state.json` recovery scripts

## Quick Start (Docker Compose)
Generate a secure gitignored `.env` with cryptographic secrets and start the stack:
```bash
./scripts/init_local_env.sh
docker compose up -d --build
```
- Frontend Dashboard: `http://localhost:6666`
- Backend Health: `http://localhost:9999/health`
- API Documentation: `http://localhost:9999/docs`
