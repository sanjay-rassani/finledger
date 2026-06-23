# FinLedger

Production-grade personal finance, investment, and payments platform built with
a polyglot architecture — Django, FastAPI, GraphQL, and Rust. Features a correct
ledger model (derived balances), event-driven payments via a transactional
outbox, real-time WebSocket updates, hash-chained audit logs, and a Rust risk
engine (PyO3 + WASM).

See [`FinLedger_Requirements_v2.md`](FinLedger_Requirements_v2.md) for the full
specification and [`TODO.md`](TODO.md) for the phased execution plan.

## Architecture

| Layer | Tech | Role |
|---|---|---|
| Core service | Django + DRF | System of record: identity, ledger, transactions, payments, audit, admin |
| Gateway (BFF) | Strawberry GraphQL | Frontend read aggregation + subscriptions (Phase 2) |
| Specialized services | FastAPI | Analytics, risk scoring, integrations (Phase 2–3) |
| Engine | Rust (PyO3 + WASM) | Latency-sensitive risk/scenario math (Phase 3) |
| Async | Celery + Redis (RabbitMQ in Phase 4) | Background jobs, outbox event processing |
| Data | PostgreSQL + PgBouncer, Redis, MinIO/S3 | Source of truth, pooling, cache, object storage |
| Frontend | Next.js + TypeScript + Tailwind | Dashboard (Phase 1), WCAG 2.1 AA |

Key design decisions are documented as ADRs in [`docs/adr/`](docs/adr/).

## Repository layout

```
backend/django_service/   # Django core service (bounded contexts under apps/)
services/                 # FastAPI services (analytics, risk, integration)
graphql_gateway/          # Strawberry GraphQL BFF
rust_engine/              # Rust calc/risk engine (PyO3 + WASM)
frontend/                 # Next.js app
docs/                     # ADRs, API docs, runbooks
infra/                    # Deployment / platform config
```

## Quick start (local)

Prerequisites: Docker (+ Compose), Python 3.12.

```bash
make install   # create .venv and install the Django service with dev extras
make up        # start Postgres, PgBouncer, Redis, MinIO (Docker)
make migrate   # apply database migrations (via PgBouncer)
make seed      # load the baseline demo data
make test      # run the test suite with coverage
```

The app connects to PostgreSQL through PgBouncer (transaction pooling) on port
`6432`; migrations and tests use the direct Postgres port `5432`. Configuration
is read from environment variables — copy `.env.example` to `.env` (done
automatically by `make up`). No secrets are committed.

Other useful targets: `make fmt`, `make lint`, `make typecheck`, `make sast`,
`make audit`, `make up-all` (runs the Django web container too), `make down`,
`make clean`. Run `make help` for the full list.

## Quality gates

CI (GitHub Actions) runs on every PR: **lint → type-check → test → SAST →
dependency-audit → build** using `ruff`, `black`, `isort`, `mypy` (strict),
`pytest` + coverage, `bandit`, `semgrep`, and `pip-audit`. Pre-commit hooks
mirror these locally (`pre-commit install`).

## Status

Phase 0 (Foundation) is complete. See [`TODO.md`](TODO.md) for progress across
all phases.
