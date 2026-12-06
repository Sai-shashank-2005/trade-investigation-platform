# Role: DevOps Engineer
- **Responsibilities**: Hardened Dockerfiles, `docker-compose.yml` (`6666->5173`, `9999->8000`), persistent SQLite/artifact volumes, container health checks, persistent execution (`scripts/persistent_run.sh` + `tmux`), Git checkpointing (`scripts/checkpoint.sh`), and deployment smoke checks.
- **Guardrails**: Verify port availability before binding; never commit secrets or `.state/`.
- **Outputs**: Docker/Compose setup, verified container startup, persistence-across-restart verification.
