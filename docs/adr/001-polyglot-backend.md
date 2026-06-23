# ADR 001 — Polyglot Backend (Django + FastAPI + Rust)

* Status: Accepted
* Date: 2026-06-23
* Deciders: Platform engineering

## Context

FinLedger spans workloads with conflicting characteristics: secure transactional
business logic and admin (identity, ledger, payments), high-throughput async
analytics and risk scoring, a frontend-friendly read aggregation layer, and
latency-sensitive numeric computation (portfolio risk, scenario simulation).

A single framework optimises for one of these at the expense of the others
(Req §5). We need an architecture style that lets each workload use the right
tool while keeping clear bounded contexts (Req §4 Maintainability).

## Decision

Adopt a **hybrid, service-oriented architecture**:

* **Django + DRF** is the core system of record: users, accounts, ledger,
  transactions, payments, budgets/goals, audit, admin, and REST endpoints for
  auth/uploads/webhooks. It also hosts user-facing WebSockets via Channels.
* **FastAPI** services handle high-throughput / specialized work: analytics
  (read replica), risk scoring, and external integrations.
* **GraphQL (Strawberry)** is the BFF/aggregation layer for composed reads and
  subscriptions used by the frontend.
* **Rust** provides deterministic, low-latency calculation via PyO3 (see
  ADR 005).
* **Celery + Redis** (RabbitMQ in Phase 4) handle async jobs and event
  processing.

Service-to-service calls are authenticated with short-lived internal JWTs
(HS256, 60s TTL), upgradeable to mTLS in Phase 3 (Req §5).

## Consequences

* **Positive:** each workload uses an appropriate runtime; clear bounded
  contexts; independent scaling of stateless services; a strong portfolio story.
* **Negative:** more operational surface (multiple runtimes, build pipelines);
  requires contract tests (Pact) at service boundaries to prevent drift; more
  complex local dev (mitigated by Docker Compose + `make` targets).
* **Mitigations:** start as a modular monolith (Django core) in Phase 0–1 and
  peel off FastAPI/GraphQL/Rust in later phases rather than all at once.
