# FinLedger — developer task runner (Req §11 Phase 0).
# Infra runs in Docker; Django management commands run in the local venv
# against PgBouncer.

SHELL := /bin/bash

VENV := .venv
PY := $(CURDIR)/$(VENV)/bin/python
PIP := $(CURDIR)/$(VENV)/bin/pip
DJANGO_DIR := backend/django_service
MANAGE := cd $(DJANGO_DIR) && $(PY) manage.py
# Prefer the Compose v2 plugin (`docker compose`); fall back to the standalone
# `docker-compose` binary.
COMPOSE := $(shell if docker compose version >/dev/null 2>&1; then echo "docker compose"; else echo "docker-compose"; fi)

# Load .env for host-run management commands if present.
ifneq (,$(wildcard ./.env))
include .env
export
endif

.DEFAULT_GOAL := help

.PHONY: help
help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

# ---------------------------------------------------------------------------
# Environment setup
# ---------------------------------------------------------------------------
.PHONY: venv
venv: ## Create the virtualenv if missing
	@test -d $(VENV) || python3 -m venv $(VENV)

.PHONY: install
install: venv ## Install the Django service with dev extras
	$(PIP) install --upgrade pip wheel
	cd $(DJANGO_DIR) && $(PIP) install -e ".[dev]"

.PHONY: env
env: ## Create .env from .env.example if missing
	@test -f .env || (cp .env.example .env && echo "Created .env from .env.example")

# ---------------------------------------------------------------------------
# Docker stack
# ---------------------------------------------------------------------------
.PHONY: up
up: env ## Start infrastructure (postgres, pgbouncer, redis, minio)
	$(COMPOSE) up -d postgres pgbouncer redis minio minio-setup
	@echo "Waiting for PgBouncer to be healthy..."
	@$(COMPOSE) ps

.PHONY: up-all
up-all: env ## Start infrastructure AND the Django web service
	$(COMPOSE) --profile app up -d --build

.PHONY: down
down: ## Stop the stack (keep volumes)
	$(COMPOSE) down

.PHONY: clean
clean: ## Stop the stack and remove volumes (DESTRUCTIVE)
	$(COMPOSE) down -v

.PHONY: logs
logs: ## Tail stack logs
	$(COMPOSE) logs -f

.PHONY: build
build: ## Build the Django service image
	$(COMPOSE) build web

.PHONY: ps
ps: ## Show stack status
	$(COMPOSE) ps

# ---------------------------------------------------------------------------
# Django management
# ---------------------------------------------------------------------------
.PHONY: makemigrations
makemigrations: ## Generate migrations
	$(MANAGE) makemigrations

.PHONY: migrate
migrate: ## Apply migrations
	$(MANAGE) migrate

.PHONY: seed
seed: ## Load demo/seed data (idempotent; dev only)
	$(MANAGE) seed_demo

.PHONY: superuser
superuser: ## Create a Django superuser
	$(MANAGE) createsuperuser

.PHONY: run
run: ## Run the dev server on the host
	$(MANAGE) runserver 0.0.0.0:8000

.PHONY: shell
shell: ## Open a Django shell
	$(MANAGE) shell

# ---------------------------------------------------------------------------
# Quality gates
# ---------------------------------------------------------------------------
.PHONY: fmt
fmt: ## Auto-format (black + isort + ruff --fix)
	cd $(DJANGO_DIR) && $(CURDIR)/$(VENV)/bin/ruff check --fix . && \
		$(CURDIR)/$(VENV)/bin/black . && $(CURDIR)/$(VENV)/bin/isort .

.PHONY: lint
lint: ## Lint (ruff + format check)
	cd $(DJANGO_DIR) && $(CURDIR)/$(VENV)/bin/ruff check . && \
		$(CURDIR)/$(VENV)/bin/black --check . && \
		$(CURDIR)/$(VENV)/bin/isort --check-only .

.PHONY: typecheck
typecheck: ## Static type checking (mypy strict)
	cd $(DJANGO_DIR) && $(CURDIR)/$(VENV)/bin/mypy .

.PHONY: sast
sast: ## SAST (bandit + semgrep)
	cd $(DJANGO_DIR) && $(CURDIR)/$(VENV)/bin/bandit -c pyproject.toml -r apps config
	$(CURDIR)/$(VENV)/bin/semgrep --config p/python --config p/django \
		--config .semgrep.yml --error --quiet backend/django_service

.PHONY: audit
audit: ## Dependency vulnerability scan (pip-audit)
	cd $(DJANGO_DIR) && $(CURDIR)/$(VENV)/bin/pip-audit

.PHONY: test
test: ## Run the test suite with coverage
	cd $(DJANGO_DIR) && DJANGO_SETTINGS_MODULE=config.settings.test \
		$(CURDIR)/$(VENV)/bin/pytest --cov --cov-report=term-missing

.PHONY: coverage-gates
coverage-gates: ## Enforce per-module coverage gates (Req §12): payments/ledger >=90, auth >=85
	cd $(DJANGO_DIR) && \
		$(CURDIR)/$(VENV)/bin/coverage report --include="*/payments/*" --fail-under=90 && \
		$(CURDIR)/$(VENV)/bin/coverage report --include="*/ledger/*" --fail-under=90 && \
		$(CURDIR)/$(VENV)/bin/coverage report --include="*/users/*" --fail-under=85

.PHONY: check
check: lint typecheck test coverage-gates ## Run lint + typecheck + tests + coverage gates
