# Trade Sentinel AI — Root Developer & Operations Makefile
# Recommended contributor workflow: `make setup && make up`

SHELL := /usr/bin/env bash
.SHELLFLAGS := -euo pipefail -c
.DEFAULT_GOAL := help

COMPOSE ?= docker compose
BACKEND_SERVICE ?= backend
FRONTEND_SERVICE ?= frontend
BACKEND_PORT ?= 9999
FRONTEND_PORT ?= 6680

BACKEND_DIR := backend
FRONTEND_DIR := frontend
VENV_DIR := $(BACKEND_DIR)/.venv
PYTHON_BIN := $(VENV_DIR)/bin/python
PYTEST_BIN := $(VENV_DIR)/bin/pytest
RUFF_BIN := $(VENV_DIR)/bin/ruff
MYPY_BIN := $(VENV_DIR)/bin/mypy
PIP_AUDIT_BIN := $(VENV_DIR)/bin/pip-audit
ALEMBIC_BIN := $(VENV_DIR)/bin/alembic
UVICORN_BIN := $(VENV_DIR)/bin/uvicorn

.PHONY: help check doctor setup install env \
	up down restart status logs logs-backend logs-frontend health build \
	dev dev-backend dev-frontend \
	test test-backend test-frontend test-e2e lint format format-check typecheck audit \
	db-upgrade db-current db-history clean

##@ General
help: ## Show available commands and descriptions
	@awk 'BEGIN {FS = ":.*## "; printf "\n\033[1mTrade Sentinel AI — Make Targets\033[0m\n"} \
		/^##@/ { printf "\n\033[36m%s\033[0m\n", substr($$0, 5); next } \
		/^[a-zA-Z0-9_-]+:.*## / { printf "  \033[32m%-16s\033[0m %s\n", $$1, $$2 }' $(MAKEFILE_LIST)
	@printf "\nRecommended first-time start:\n  make setup && make up\n\n"

check: ## Verify core Docker, Compose, environment, and Compose config
	@command -v docker >/dev/null 2>&1 || { echo "ERROR: docker is required"; exit 1; }
	@$(COMPOSE) version >/dev/null 2>&1 || { echo "ERROR: '$(COMPOSE)' is required"; exit 1; }
	@docker info >/dev/null 2>&1 || { echo "ERROR: Docker daemon is not running or inaccessible"; exit 1; }
	@if [ ! -f .env ] && [ ! -f .env.example ]; then echo "ERROR: neither .env nor .env.example found"; exit 1; fi
	@if [ -f .env ]; then $(COMPOSE) config --quiet; fi
	@echo "Core Docker & Compose checks passed."

doctor: ## Run full environment diagnostic (Docker, Python, Node, pnpm, ports, venv)
	@echo "=== Tooling Diagnostic ==="
	@command -v git >/dev/null 2>&1 && git --version || echo "MISSING: git"
	@command -v docker >/dev/null 2>&1 && docker --version || echo "MISSING: docker"
	@$(COMPOSE) version 2>/dev/null || echo "MISSING: docker compose"
	@command -v python3 >/dev/null 2>&1 && python3 --version || echo "MISSING: python3"
	@command -v uv >/dev/null 2>&1 && uv --version || echo "OPTIONAL: uv (pip fallback supported)"
	@command -v node >/dev/null 2>&1 && node --version || echo "MISSING: node"
	@command -v pnpm >/dev/null 2>&1 && pnpm --version || echo "MISSING: pnpm"
	@echo "=== Workspace & Env State ==="
	@if [ -f .env ]; then echo ".env: present"; else echo ".env: missing (run 'make env')"; fi
	@if [ -x "$(PYTHON_BIN)" ]; then echo "backend/.venv: ready ($$($(PYTHON_BIN) --version))"; else echo "backend/.venv: not installed (run 'make install')"; fi
	@if [ -d "$(FRONTEND_DIR)/node_modules" ]; then echo "frontend/node_modules: ready"; else echo "frontend/node_modules: not installed (run 'make install')"; fi
	@echo "=== Port Listeners (6680 / 9999) ==="
	@ss -tlnp 2>/dev/null | grep -E ':(6680|9999)\b' || echo "Ports 6680 and 9999 are currently free."

##@ Installation & Setup
env: ## Create gitignored .env from secure generator if missing (never overwrites existing .env)
	@if [ -f .env ]; then \
		echo ".env already exists (leaving untouched)"; \
	elif [ -x ./scripts/init_local_env.sh ]; then \
		./scripts/init_local_env.sh; \
	elif [ -f .env.example ]; then \
		cp .env.example .env && echo "Copied .env.example to .env"; \
	else \
		echo "ERROR: no .env.example or scripts/init_local_env.sh found"; exit 1; \
	fi

install: ## Idempotently install backend (.venv) and frontend (pnpm lockfile) dependencies
	@if [ ! -x "$(PYTHON_BIN)" ]; then \
		if command -v uv >/dev/null 2>&1; then \
			uv venv "$(VENV_DIR)" --python 3.12 || uv venv "$(VENV_DIR)"; \
		else \
			python3 -m venv "$(VENV_DIR)"; \
		fi; \
	fi
	@if command -v uv >/dev/null 2>&1; then \
		cd "$(BACKEND_DIR)" && uv pip install --python .venv/bin/python -r pyproject.toml --extra dev; \
	else \
		cd "$(BACKEND_DIR)" && .venv/bin/pip install --upgrade pip && \
			.venv/bin/python -c 'import tomllib,subprocess,sys; d=tomllib.load(open("pyproject.toml","rb")); pkgs=d["project"]["dependencies"]+d["project"]["optional-dependencies"]["dev"]; subprocess.check_call([sys.executable,"-m","pip","install",*pkgs])'; \
	fi
	@cd "$(FRONTEND_DIR)" && pnpm install --frozen-lockfile

setup: ## Full contributor setup (verify tools, create .env safely, install deps, validate Compose)
	@echo "[1/5] Checking required tools..."
	@command -v git >/dev/null 2>&1 || { echo "ERROR: git not found"; exit 1; }
	@command -v docker >/dev/null 2>&1 || { echo "ERROR: docker not found"; exit 1; }
	@$(COMPOSE) version >/dev/null 2>&1 || { echo "ERROR: docker compose not found"; exit 1; }
	@command -v python3 >/dev/null 2>&1 || { echo "ERROR: python3 (>=3.12) not found"; exit 1; }
	@command -v node >/dev/null 2>&1 || { echo "ERROR: node not found"; exit 1; }
	@command -v pnpm >/dev/null 2>&1 || { echo "ERROR: pnpm not found"; exit 1; }
	@echo "[2/5] Ensuring environment configuration..."
	@$(MAKE) env
	@echo "[3/5] Installing backend & frontend dependencies..."
	@$(MAKE) install
	@echo "[4/5] Validating Docker Compose configuration..."
	@$(COMPOSE) config --quiet
	@echo "[5/5] Setup complete!"
	@printf "\nNext steps:\n  make up\n\nOnce healthy, access:\n  Frontend Dashboard: http://localhost:%s\n  Backend API Health: http://localhost:%s/health\n  Swagger / OpenAPI:  http://localhost:%s/docs\n\n" "$(FRONTEND_PORT)" "$(BACKEND_PORT)" "$(BACKEND_PORT)"

##@ Docker Lifecycle
build: env ## Build Docker images cleanly
	@$(COMPOSE) build

up: env ## Build/start Docker Compose stack and wait for healthy containers (preserves sentinel_data volume)
	@$(COMPOSE) up -d --build --wait

down: ## Stop Docker Compose containers cleanly (preserves persistent volumes and .env)
	@$(COMPOSE) down

restart: ## Restart running Docker Compose services
	@$(COMPOSE) restart

status: ## Show Docker Compose service status
	@$(COMPOSE) ps

logs: ## Stream Docker logs for all services
	@$(COMPOSE) logs -f --tail=100

logs-backend: ## Stream backend container logs
	@$(COMPOSE) logs -f --tail=100 $(BACKEND_SERVICE)

logs-frontend: ## Stream frontend container logs
	@$(COMPOSE) logs -f --tail=100 $(FRONTEND_SERVICE)

health: ## Verify HTTP 200 health on backend (/health) and frontend (/)
	@curl -fsS "http://127.0.0.1:$(BACKEND_PORT)/health" && echo ""
	@fe_code=$$(curl -sS -o /dev/null -w "%{http_code}" "http://127.0.0.1:$(FRONTEND_PORT)/"); \
		echo "Frontend http://127.0.0.1:$(FRONTEND_PORT)/ -> HTTP $$fe_code"; \
		test "$$fe_code" = "200"

##@ Local Development
dev-backend: ## Run FastAPI locally on port 9999 with hot reload (uses local SQLite dev DB)
	@test -x "$(UVICORN_BIN)" || { echo "Missing $(UVICORN_BIN). Run 'make setup' first."; exit 1; }
	@cd "$(BACKEND_DIR)" && APP_ENV=$${APP_ENV:-development} DATABASE_URL=$${DATABASE_URL:-sqlite:///./sentinel.db} .venv/bin/alembic upgrade head && \
		APP_ENV=$${APP_ENV:-development} DATABASE_URL=$${DATABASE_URL:-sqlite:///./sentinel.db} .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port "$(BACKEND_PORT)" --reload

dev-frontend: ## Run Vite dev server locally on port 5173 (proxies /api -> 127.0.0.1:9999)
	@test -d "$(FRONTEND_DIR)/node_modules" || { echo "Missing frontend/node_modules. Run 'make setup' first."; exit 1; }
	@cd "$(FRONTEND_DIR)" && pnpm dev

dev: ## Run both local backend (:9999) and Vite frontend (:5173) dev servers concurrently
	@trap 'kill 0' EXIT INT TERM; \
		$(MAKE) dev-backend & \
		$(MAKE) dev-frontend & \
		wait

##@ Testing & Quality
test-backend: ## Run backend pytest suite
	@test -x "$(PYTEST_BIN)" || { echo "Missing $(PYTEST_BIN). Run 'make setup' first."; exit 1; }
	@cd "$(BACKEND_DIR)" && .venv/bin/pytest -v

test-frontend: ## Typecheck, build, and run Vitest unit tests
	@test -d "$(FRONTEND_DIR)/node_modules" || { echo "Missing frontend/node_modules. Run 'make setup' first."; exit 1; }
	@cd "$(FRONTEND_DIR)" && pnpm build && pnpm test

test-e2e: ## Run Playwright end-to-end tests against live frontend (:6680)
	@test -d "$(FRONTEND_DIR)/node_modules" || { echo "Missing frontend/node_modules. Run 'make setup' first."; exit 1; }
	@cd "$(FRONTEND_DIR)" && pnpm test:e2e

test: test-backend test-frontend ## Run backend pytest and frontend build + Vitest suites

lint: ## Run backend Ruff/mypy and frontend Biome/TypeScript checks
	@test -x "$(RUFF_BIN)" || { echo "Missing $(RUFF_BIN). Run 'make setup' first."; exit 1; }
	@cd "$(BACKEND_DIR)" && .venv/bin/ruff check app tests alembic/versions/0002_analytics_summary.py alembic/versions/0003_onboarding_and_sim.py
	@if [ -x "$(MYPY_BIN)" ]; then cd "$(BACKEND_DIR)" && .venv/bin/mypy app; fi
	@cd "$(FRONTEND_DIR)" && pnpm lint && pnpm typecheck

typecheck: ## Run backend mypy and frontend TypeScript strict typecheck
	@test -x "$(MYPY_BIN)" || { echo "Missing $(MYPY_BIN). Run 'make setup' first."; exit 1; }
	@cd "$(BACKEND_DIR)" && .venv/bin/mypy app
	@cd "$(FRONTEND_DIR)" && pnpm typecheck

format: ## Auto-format backend Python (Ruff) and frontend TS/CSS (Biome)
	@test -x "$(RUFF_BIN)" || { echo "Missing $(RUFF_BIN). Run 'make setup' first."; exit 1; }
	@cd "$(BACKEND_DIR)" && .venv/bin/ruff format app tests alembic/versions/0002_analytics_summary.py alembic/versions/0003_onboarding_and_sim.py
	@cd "$(FRONTEND_DIR)" && pnpm format

format-check: ## Verify formatting across backend and frontend without modifying files
	@test -x "$(RUFF_BIN)" || { echo "Missing $(RUFF_BIN). Run 'make setup' first."; exit 1; }
	@cd "$(BACKEND_DIR)" && .venv/bin/ruff format --check app tests alembic/versions/0002_analytics_summary.py alembic/versions/0003_onboarding_and_sim.py
	@cd "$(FRONTEND_DIR)" && pnpm format:check

audit: ## Run dependency vulnerability audits (pip-audit + pnpm audit)
	@if [ -x "$(PIP_AUDIT_BIN)" ]; then cd "$(BACKEND_DIR)" && .venv/bin/pip-audit --skip-editable; else echo "OPTIONAL: pip-audit not installed (run 'make install')."; fi
	@cd "$(FRONTEND_DIR)" && pnpm audit --audit-level=low

##@ Database
db-current: ## Show current Alembic migration head for local dev database
	@test -x "$(ALEMBIC_BIN)" || { echo "Missing $(ALEMBIC_BIN). Run 'make setup' first."; exit 1; }
	@cd "$(BACKEND_DIR)" && DATABASE_URL=$${DATABASE_URL:-sqlite:///./sentinel.db} .venv/bin/alembic current

db-history: ## Show Alembic migration history
	@test -x "$(ALEMBIC_BIN)" || { echo "Missing $(ALEMBIC_BIN). Run 'make setup' first."; exit 1; }
	@cd "$(BACKEND_DIR)" && .venv/bin/alembic history --verbose

db-upgrade: ## Apply Alembic migrations up to head (targets local dev DB unless DATABASE_URL set)
	@test -x "$(ALEMBIC_BIN)" || { echo "Missing $(ALEMBIC_BIN). Run 'make setup' first."; exit 1; }
	@cd "$(BACKEND_DIR)" && DATABASE_URL=$${DATABASE_URL:-sqlite:///./sentinel.db} .venv/bin/alembic upgrade head

##@ Maintenance
clean: ## Remove safe generated caches/build outputs (never deletes .env, DBs, or Docker volumes)
	@rm -rf "$(BACKEND_DIR)/.pytest_cache" "$(BACKEND_DIR)/.ruff_cache" "$(BACKEND_DIR)/.hypothesis" \
		"$(FRONTEND_DIR)/dist" "$(FRONTEND_DIR)/test-results" "$(FRONTEND_DIR)/playwright-report"
	@find "$(BACKEND_DIR)" -type d -name "__pycache__" -prune -exec rm -rf {} +
	@echo "Cleaned safe temporary caches and frontend build outputs (.env, DBs, volumes preserved)."
