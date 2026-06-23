# FinLedger — Build TODO

> Execution plan derived from `FinLedger_Requirements_v2.md`.
> We work **phase by phase**. Each phase has **checkpoints**, each checkpoint has actionable tasks.
> Do not start a new phase until every checkbox in the current phase is ticked.

## Legend
- `[ ]` not started
- `[~]` in progress
- `[x]` complete

## Progress Overview
- [x] **Phase 0 — Foundation**
- [ ] **Phase 1 — MVP Core**
- [ ] **Phase 2 — Intelligence & Real-Time**
- [ ] **Phase 3 — Investment & Risk**
- [ ] **Phase 4 — Scale & Hardening**
- [ ] **Phase 5 — Production Readiness Showcase**

---

## Phase 0 — Foundation

Goal: repo skeleton, tooling, local environment, auth foundation, and migrations in place. (Req §11 Phase 0, §10)

### Checkpoint 0.1 — Repository & Domain Scaffolding
- [x] Create monorepo folder layout: `backend/django_service/`, `services/`, `graphql_gateway/`, `rust_engine/`, `frontend/`, `docs/`, `infra/`
- [x] Define domain boundaries and bounded contexts (users, accounts, ledger, transactions, payments, budgets, goals, notifications, audit, permissions, exchange_rates)
- [x] Create Django apps skeleton under `backend/django_service/apps/` per §10.1
- [x] Add `config/settings/{base,dev,prod,test}.py` split settings
- [x] Add `config/{urls,asgi,wsgi}.py`

### Checkpoint 0.2 — Architecture Decision Records
- [x] Create `docs/adr/` directory
- [x] ADR 001 — Polyglot backend (Django + FastAPI + Rust)
- [x] ADR 002 — Money representation (`NUMERIC(19,4)`, `Decimal`, `ROUND_HALF_EVEN`)
- [x] ADR 003 — Auth strategy (cookies for web, JWT for API/service)
- [x] ADR 004 — Ledger model (single-entry MVP → double-entry Phase 2)
- [x] ADR 005 — Rust integration (PyO3 + WASM)

### Checkpoint 0.3 — Tooling & Code Quality
- [x] `pyproject.toml` with project metadata and dependencies
- [x] Configure `ruff`, `black`, `isort` for formatting/linting
- [x] Configure `mypy` strict type checking
- [x] Configure `pytest` + `factory_boy` + `pytest-cov`
- [x] Set up `pre-commit` hooks (ruff, black, isort, mypy, bandit)
- [x] Add `bandit` + `semgrep` SAST config
- [x] Add `pip-audit` dependency scanning config

### Checkpoint 0.4 — Local Docker Environment
- [x] `docker-compose.yml`: PostgreSQL (primary), Redis, PgBouncer
- [x] Add object storage emulator (MinIO / S3-compatible)
- [x] Configure PgBouncer (transaction mode) in front of PostgreSQL
- [x] `Makefile` with `make up`, `make down`, `make migrate`, `make seed`, `make test`
- [x] `.env.example` with all required config keys (no secrets committed)

### Checkpoint 0.5 — CI Pipeline (GitHub Actions)
- [x] Pipeline stages: lint → type-check → test → SAST → dependency-audit → build
- [x] Run `ruff`, `mypy`, `bandit`, `semgrep`, `pip-audit` on every PR
- [x] Block merge on high-severity SAST findings
- [x] Upload coverage report artifact

### Checkpoint 0.6 — Auth Foundation & Initial Migrations
- [x] `User` model with all §7.6 columns (UUID PK, Argon2id hash, timezone, display_currency, status, version, soft delete)
- [x] Password hashing with Argon2id
- [x] Initial database migrations for `User`
- [x] Baseline DRF + auth app wiring (no full flows yet)
- [x] Confirm Redis + PgBouncer reachable from Django

### Phase 0 Exit Criteria
- [x] `make up && make migrate && make seed` runs cleanly
- [x] CI green on a trivial PR
- [x] All Checkpoint 0.1–0.6 boxes ticked

---

## Phase 1 — MVP Core

Goal: working fintech core — auth, accounts/ledger, transactions, budgets/goals, payments, audit, notifications, exchange rates, and a first dashboard. (Req §11 Phase 1, §3 MVP)

### Checkpoint 1.1 — Authentication & Identity (§3.1, §9)
- [ ] Email/password registration (`POST /api/v1/auth/register`)
- [ ] Login (`POST /api/v1/auth/login`) with HTTP-only `Secure` `SameSite=Strict` cookie
- [ ] Logout (`POST /api/v1/auth/logout`)
- [ ] Token refresh (`POST /api/v1/auth/refresh`) — short-lived JWT for API clients (15m access / 7d refresh)
- [ ] TOTP MFA enrollment + verify (`POST /api/v1/auth/mfa/verify`)
- [ ] Password reset request + confirm endpoints
- [ ] OAuth2 / OpenID Connect login flow
- [ ] Session/device tracking and revocation
- [ ] CSRF protection via Django middleware
- [ ] User status state machine enforced (`pending_verification → active → suspended | deleted`)

### Checkpoint 1.2 — User Profile & Money Foundations (§7.1, §7.5, §3.2)
- [ ] `Money` value object (amount `Decimal` + ISO 4217 code), `ROUND_HALF_EVEN`
- [ ] Enforce `NUMERIC(19,4)` across money columns (no `float` anywhere)
- [ ] Profile management: timezone (IANA) + display_currency
- [ ] All timestamps stored as UTC `TIMESTAMPTZ`; API returns ISO 8601 UTC
- [ ] Server-side timezone-aware report boundaries
- [ ] `me` profile endpoint

### Checkpoint 1.3 — Accounts & Ledger (§3.3, §7.2, §7.6)
- [ ] `Account` model (no stored balance; status, version, soft delete)
- [ ] Account status state machine (`active → frozen | closed`)
- [ ] `LedgerEntry` model (insert-only, credit/debit, positive amount)
- [ ] Derived balance = sum of `LedgerEntry` rows
- [ ] Redis cache for derived balance (short TTL ~30s)
- [ ] Background reconciliation job validating cached vs computed balance + alert on mismatch
- [ ] Account REST endpoints (`GET/POST/GET{id}/PATCH/DELETE`)
- [ ] `POST /api/accounts` requires `Idempotency-Key`

### Checkpoint 1.4 — Transactions (§3.3, §7.6)
- [ ] `Transaction` model with status, metadata JSONB, occurred_at/posted_at
- [ ] Transaction status state machine (`pending → posted | failed | reversed`)
- [ ] `Category` model with max depth 2 (depth column + trigger)
- [ ] Listing with filtering, searching, tagging
- [ ] CSV import endpoint (`POST /api/v1/transactions/import`) — async (<30s / 1000 rows)
- [ ] Automatic categorization rules
- [ ] Duplicate detection
- [ ] Reconciliation status tracking
- [ ] `pg_trgm` index on merchant_name + description

### Checkpoint 1.5 — Payments & Transfers (§3.4, §7.3, §8.5)
- [ ] `Payment` model (idempotency_key unique, version optimistic lock, provider_reference)
- [ ] Payment status state machine (`created → pending → completed | failed → reversed`); cancellation only from created/pending
- [ ] Service-layer enforcement of valid transitions (invalid → domain exception, not persisted)
- [ ] `POST /api/v1/payments` with required `Idempotency-Key` (Redis 24h TTL)
- [ ] `GET /api/v1/payments`, `GET {id}`, `POST {id}/cancel`
- [ ] Internal wallet-to-wallet transfers
- [ ] Scheduled payments
- [ ] Recurring payments
- [ ] Optimistic locking conflict handling on Payment/Account

### Checkpoint 1.6 — Transactional Outbox & Async (§5, §7.6 OutboxEvent)
- [ ] `OutboxEvent` model (pending/published/failed, retries)
- [ ] Write OutboxEvent in same DB transaction as domain change
- [ ] Celery + Redis broker setup
- [ ] Celery outbox poller publishes pending events → marks published
- [ ] Retry with backoff; route to DLQ after MAX_RETRIES
- [ ] Idempotent / replay-safe event handling

### Checkpoint 1.7 — Budgets & Goals (§3.5, §7.2)
- [ ] `Budget` model (no stored spent_amount; period_type, limit_amount)
- [ ] Derived budget spend from `LedgerEntry` for category in period
- [ ] Budget status (`active → overspent (derived) → archived`)
- [ ] Budget overspend alerts
- [ ] `FinancialGoal` model (no stored current_amount)
- [ ] Goal status state machine (`active → achieved | cancelled | expired`)
- [ ] Derived goal progress from account balance
- [ ] Budget + Goal REST endpoints

### Checkpoint 1.8 — Exchange Rates (§7.4)
- [ ] `ExchangeRate` model (base/quote/rate/provider/fetched_at)
- [ ] Provider interface (default Open Exchange Rates, swappable)
- [ ] Celery beat job: hourly refresh for active currency pairs
- [ ] `GET /api/v1/exchange-rates?base=&quote=`
- [ ] Record rate row used in each conversion for auditability

### Checkpoint 1.9 — Audit Logging (§3.7, §7.6 AuditLog, §9)
- [ ] `AuditLog` model with SHA-256 hash chain (`record_hash = SHA256(prev_hash || event_data)`)
- [ ] INSERT-only enforcement via PostgreSQL row-level security (block UPDATE/DELETE)
- [ ] Record before_state/after_state, actor, IP, user agent
- [ ] Log all sensitive actions (auth, balance-changing, admin, consent, export/delete)
- [ ] `GET /api/v1/admin/audit-logs`

### Checkpoint 1.10 — Notifications MVP (§3.6)
- [ ] `Notification` model (channel, title, body, read_at, event_type)
- [ ] In-app notifications
- [ ] Email notifications via configurable provider (SendGrid/SES)
- [ ] Event-driven notification triggers (payment/risk events)
- [ ] `GET /api/v1/notifications`, `PATCH {id}/read`

### Checkpoint 1.11 — Admin & Ops (§3.7)
- [ ] Django Admin for user/transaction oversight
- [ ] Manual account freeze/unfreeze (`POST /api/v1/admin/users/{id}/freeze|unfreeze`)
- [ ] Approval workflow scaffold for privileged actions

### Checkpoint 1.12 — API Cross-Cutting Concerns (§8)
- [ ] RFC 7807 problem+json error format (REST)
- [ ] Cursor-based pagination (base64 cursor, default 25 / max 100)
- [ ] URL path versioning `/api/v1/`
- [ ] Rate limiting middleware via Redis (per §8.4 tiers)
- [ ] Idempotency middleware (`Idempotency-Key`, replay header)
- [ ] Strict input validation (DRF serializers)

### Checkpoint 1.13 — Dashboard UI (MVP) (§3.2, §3.8, §13)
- [ ] Next.js + TypeScript + Tailwind app bootstrap
- [ ] React Query for REST-backed queries (auth, uploads)
- [ ] Auth pages (login, register, MFA)
- [ ] Multi-currency dashboard: net worth (rate-converted), cash balance, recent activity, goals
- [ ] Transaction list view with filters
- [ ] WCAG 2.1 AA: keyboard nav, ARIA roles/labels, 4.5:1 contrast
- [ ] Frontend security headers (CSP, X-Frame-Options, Referrer-Policy, Permissions-Policy)
- [ ] `axe-core` accessibility checks in dev

### Checkpoint 1.14 — Testing & Coverage (§12)
- [ ] Unit tests: domain services, value objects, ledger derivation, state machines
- [ ] Integration tests: DB persistence, derived balance accuracy, outbox poller, idempotency
- [ ] Property-based tests: rounding (`ROUND_HALF_EVEN`), idempotency, tz boundaries
- [ ] Coverage gates: payments ≥90%, ledger ≥90%, auth ≥85%, others ≥75%
- [ ] Seed command (`make seed`): 3 users, 5 accounts each, 200 tx/account, budgets/goals

### Phase 1 Exit Criteria
- [ ] A user can register, log in (MFA), create accounts, import transactions, make a payment, and see an accurate dashboard
- [ ] Derived balances always correct; audit chain verifiable
- [ ] Coverage thresholds met; CI green

---

## Phase 2 — Intelligence & Real-Time

Goal: GraphQL gateway, WebSockets, analytics, categorization, reporting, caching, contract tests, double-entry migration. (Req §11 Phase 2, §3.9–3.12)

### Checkpoint 2.1 — GraphQL Gateway (§5, §8.8)
- [ ] `graphql_gateway/` service with Strawberry schema
- [ ] Service-to-service internal JWT (HS256, 60s TTL) minting + validation
- [ ] Queries: `me`, `dashboardSummary`, `transactions`, `budgetsSummary`, `goalsProgress`, `notificationsUnreadCount`, `exchangeRate`
- [ ] Mutations: `createPayment`, `schedulePayment`, `importTransactions`, `updateBudget`, `createGoal`, `categorizeTransaction`, `freezeAccount`
- [ ] DataLoader batching (`loaders/`) to avoid N+1
- [ ] Field-level authorization in resolvers
- [ ] GraphQL error extensions format (code + trace_id)
- [ ] Apollo Client wired into frontend

### Checkpoint 2.2 — Real-Time WebSockets (§3.11, §5)
- [ ] Django Channels setup (ASGI) for user-facing WS
- [ ] `paymentStatusUpdated` live updates
- [ ] `transactionImported` live feed
- [ ] `notificationReceived` push
- [ ] Frontend WebSocket client + UI live updates
- [ ] Notification preferences and digest modes

### Checkpoint 2.3 — Analytics Service (§3.10, §5)
- [ ] FastAPI `analytics_service` reading from PostgreSQL read replica
- [ ] Spending breakdown (category / merchant / time range)
- [ ] Income stability analysis
- [ ] Cashflow forecasting
- [ ] Comparative reports across months/quarters
- [ ] Anomaly detection for unusual transactions

### Checkpoint 2.4 — Categorization Pipeline (§3.3)
- [ ] Async categorization Celery pipeline
- [ ] Rule-based auto-categorization
- [ ] Human override (`categorizeTransaction` mutation)

### Checkpoint 2.5 — Reporting & Exports (§3.12)
- [ ] Report generation (async)
- [ ] Export statements/reports to object storage
- [ ] Document archive scaffold (statement uploads)

### Checkpoint 2.6 — Caching & Background Jobs (§4)
- [ ] Cache-friendly read models for dashboard
- [ ] Redis caching strategy with invalidation
- [ ] Verify SLOs: dashboard cached p95 <300ms, uncached <800ms

### Checkpoint 2.7 — Contract Tests (§12)
- [ ] Pact consumer contracts (GraphQL gateway)
- [ ] Pact provider verification (Django + FastAPI)
- [ ] Contract tests block deploy on failure in CI

### Checkpoint 2.8 — Double-Entry Ledger Migration (§7.2)
- [ ] Add `LedgerAccount` (chart of accounts) + `JournalEntry` models
- [ ] Every event → two journal rows (debit + credit) summing to zero
- [ ] Expand/contract migration (additive → dual-write → backfill → read-new → drop old)
- [ ] P&L / balance sheet / reconciliation reporting

### Phase 2 Exit Criteria
- [ ] GraphQL dashboard with real-time WS updates working end-to-end
- [ ] Analytics + categorization + exports functional
- [ ] Contract tests passing in CI; double-entry ledger live

---

## Phase 3 — Investment & Risk

Goal: portfolio module, Rust engine via PyO3, WASM previews, anomaly/alerts, compliance tooling, outbound webhooks. (Req §11 Phase 3, §3.9, §3.13–3.16)

### Checkpoint 3.1 — Portfolio & Holdings (§7.6)
- [ ] `Portfolio`, `Asset`, `AssetPrice`, `Holding` models (no stored current_price)
- [ ] `AssetPrice` refresh Celery beat job (every 15m for active holdings)
- [ ] Holdings view: current price looked up from `AssetPrice` at query time
- [ ] `portfolioOverview` GraphQL query
- [ ] Risk profile and suitability checks
- [ ] Asset allocation recommendations

### Checkpoint 3.2 — Rust Engine via PyO3 (§5, §10.4)
- [ ] `rust_engine/` crate with `lib.rs` PyO3 entry point
- [ ] `maturin` build → `finledger_engine` Python extension
- [ ] Portfolio risk calculations
- [ ] Scenario simulation for market changes
- [ ] Fast fee/interest computation
- [ ] Pure-Python fallback when extension unavailable (log warning)
- [ ] Verify SLO: Rust risk calc p99 <50ms

### Checkpoint 3.3 — Risk Service (§3.14, §5)
- [ ] FastAPI `risk_service` (internal WS streaming for scoring events)
- [ ] Behavioral risk scoring
- [ ] Fraud heuristics + transaction velocity checks
- [ ] Device fingerprinting support
- [ ] Rule-based escalation workflows
- [ ] `riskAlertRaised` GraphQL subscription

### Checkpoint 3.4 — WASM Simulation Previews (§10.4)
- [ ] `wasm-pack --target bundler` build of Rust sim
- [ ] Next.js dynamic import of WASM module
- [ ] Jest + jsdom tests for WASM path
- [ ] Server-side fallback if WASM fails to load

### Checkpoint 3.5 — Open Banking / Aggregation (§3.13)
- [ ] FastAPI `integration_service` with connectors
- [ ] Simulated/third-party bank connection
- [ ] Normalized financial data ingestion
- [ ] Consent lifecycle management
- [ ] Account sync jobs + inbound webhook handlers
- [ ] SSRF mitigations on external URL handling (§9)

### Checkpoint 3.6 — Outbound Webhooks (§8.6)
- [ ] Client webhook URL registration (HTTPS allowlist)
- [ ] Sign payloads with `X-FinLedger-Signature`
- [ ] At-least-once delivery, exponential backoff (1s,5s,30s,5m,30m)
- [ ] Dead-letter after 5 attempts + admin manual retry

### Checkpoint 3.7 — Multi-Tenant / B2B (§3.15)
- [ ] `Organization`/Tenant model wiring
- [ ] Team accounts + shared ledgers
- [ ] Tenant-level RBAC
- [ ] Organization dashboards
- [ ] API keys for business clients

### Checkpoint 3.8 — AI-Assisted Insights (§3.16)
- [ ] Spending recommendations
- [ ] Natural-language financial summaries
- [ ] Goal optimization suggestions
- [ ] Categorization assistance with human override

### Checkpoint 3.9 — Compliance & Admin Tooling (§9)
- [ ] Improved admin console / support tools
- [ ] GDPR data export + deletion/anonymisation workflow
- [ ] Consent tracking + purpose limitation
- [ ] Access logging for sensitive records
- [ ] WORM/immutable audit store option (S3 Object Lock)

### Phase 3 Exit Criteria
- [ ] Portfolio + Rust risk/sim engine live (with fallback)
- [ ] Risk alerts streaming to UI; outbound webhooks delivering
- [ ] Compliance workflows operational

---

## Phase 4 — Scale & Hardening

Goal: performance, resilience, messaging robustness, security pass, migration rehearsal. (Req §11 Phase 4, §4, §9)

### Checkpoint 4.1 — Load Testing & SLOs (§4)
- [ ] Load test list + dashboard endpoints against SLO targets
- [ ] Identify and remove bottlenecks
- [ ] Queue throughput testing

### Checkpoint 4.2 — Read Model Optimization (§4)
- [ ] Denormalized read models / read replicas for dashboard
- [ ] Verify indexing strategy (§7.7) including partial + composite indexes
- [ ] Partition `LedgerEntry`/`Transaction` by `occurred_at` when >50M rows

### Checkpoint 4.3 — Messaging Hardening (§5)
- [ ] RabbitMQ migration for stronger messaging semantics
- [ ] Dead-letter queues + retry policies
- [ ] Graceful duplicate event / webhook replay handling

### Checkpoint 4.4 — Resilience (§4)
- [ ] Graceful degradation when non-critical deps fail
- [ ] Circuit breakers / timeouts on outbound calls (connect 3s, read 10s)
- [ ] Idempotency + DLQ across all async ops

### Checkpoint 4.5 — Security Review (§9)
- [ ] Full SAST pass (bandit + semgrep)
- [ ] OWASP ZAP DAST against staging
- [ ] Penetration test
- [ ] Secrets rotation flows verified (DB 90d, JWT 30d overlap, provider keys)
- [ ] Field-level encryption for sensitive values; KMS at rest; TLS 1.2+/1.3

### Checkpoint 4.6 — Zero-Downtime Migration Rehearsal (§12)
- [ ] Rehearse expand/contract pattern end-to-end
- [ ] CI checks migrations are forward-only / non-destructive

### Phase 4 Exit Criteria
- [ ] SLOs met under load; resilience verified
- [ ] Security review clean; migration rehearsal documented

---

## Phase 5 — Production Readiness Showcase

Goal: Kubernetes, observability, DR, docs, polished demo. (Req §11 Phase 5, §6 DevOps, §12)

### Checkpoint 5.1 — Kubernetes Deployment
- [ ] K8s manifests for every service (Docker images)
- [ ] Health, readiness, liveness probes
- [ ] Blue/green or canary rollout strategy
- [ ] PgBouncer + load balancer in front of stateless services

### Checkpoint 5.2 — Observability (§6)
- [ ] Prometheus metrics + histograms for SLOs
- [ ] Grafana dashboards
- [ ] Loki/ELK centralized logging (structured logs)
- [ ] OpenTelemetry tracing correlation
- [ ] Sentry error monitoring
- [ ] SLO alerting rules

### Checkpoint 5.3 — Disaster Recovery (§12)
- [ ] Daily full backup + continuous WAL archiving (PITR)
- [ ] Backups in geographically separate region; 30-day retention
- [ ] DR runbook (RPO <1h, RTO <4h)
- [ ] Monthly restore test documented

### Checkpoint 5.4 — Documentation
- [ ] Comprehensive API documentation (`docs/api/`)
- [ ] Operational runbooks (`docs/runbooks/`)
- [ ] All ADRs current and complete
- [ ] README with architecture overview + run instructions

### Checkpoint 5.5 — Demo & Polish
- [ ] `make seed` demo dataset polished for showcase
- [ ] Polished frontend flows + real-time UX
- [ ] Full E2E suite (auth, payment lifecycle, dashboard, notifications)
- [ ] Cypress-Axe accessibility in E2E

### Phase 5 Exit Criteria
- [ ] One-command local bring-up + seeded demo
- [ ] Deployable to K8s with full observability + DR plan
- [ ] All documentation complete; portfolio-ready
