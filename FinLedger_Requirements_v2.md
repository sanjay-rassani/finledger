# FinLedger — Requirements Document v2.0

> **Changelog from v1:** 42 issues resolved — critical fintech design flaws corrected, architecture gaps filled, data model hardened, API contracts specified, security tightened, and operational requirements completed. See inline `[FIX]` callouts for context on each change.

---

## 1. Project Overview & Vision

### Project Name

**FinLedger** — a production-grade personal finance, investment, and payments management platform.

### Vision

Build a modern, secure, scalable fintech platform that helps users unify financial accounts, track net worth, manage budgets, execute payments, simulate investment strategies, and receive intelligent financial insights. The platform should feel like a real-world product used by a fintech startup and should strongly demonstrate advanced backend engineering, distributed systems design, secure architecture, and clean frontend integration.

### Portfolio Positioning

This project is designed to showcase:

* Backend architecture and domain modeling
* High-scale data handling and asynchronous processing
* Finance-grade security and compliance awareness
* Modern API design: REST + GraphQL
* Polyglot architecture with Django, FastAPI, and Rust
* Real-time interactions via WebSockets
* Operational readiness: observability, CI/CD, deployment, and testing

### Product Principles

* Security-first by default
* Correctness over convenience for financial workflows
* Strong separation of concerns
* Scalable by design, not patched later
* Clear auditability for every sensitive action
* Fast, responsive UX on web and mobile-ready APIs

---

## 2. Target Users & Use Cases

### Primary User Segments

1. **Individual users**
   * Track spending, income, savings, investments, and recurring bills
   * View net worth and cashflow trends
   * Make and track payments
   * Receive alerts and recommendations

2. **Power users / financially active users**
   * Manage multiple accounts, investment buckets, and goal-based allocations
   * Analyze portfolio risk, asset exposure, and scenario outcomes
   * Automate transfers and budgets

3. **Operations / support / compliance users**
   * Review suspicious activity
   * Inspect audit logs and transaction traces
   * Handle disputes, freezes, and manual overrides

4. **Internal admin users**
   * Manage feature flags, user onboarding status, compliance workflows, and service health

### Core Use Cases

* Connect bank and wallet accounts
* Categorize transactions automatically
* Schedule recurring payments and transfers
* Track net worth and financial goals
* Simulate investment allocation outcomes
* View spending insights and anomaly alerts
* Receive real-time notifications on financial events
* Search transaction history and download reports
* Admin review of flagged activity and audit trails

---

## 3. Core Features

> [FIX #5] Feature groups are now labelled as MVP, Phase 2, and Phase 3 to avoid numbering conflicts with the development roadmap in Section 11.

---

### MVP

#### 3.1 Authentication & Identity

* Email/password login with secure hashing
* OAuth2/OpenID Connect support for external identity providers
* MFA support using TOTP
* Session management with refresh tokens and device tracking
* Account recovery and password reset flows

#### 3.2 User Profile & Financial Dashboard

* User profile management (including preferred timezone and display currency)
* Multi-currency dashboard with exchange-rate-converted net worth
* Net worth summary
* Cash balance overview
* Recent activity feed
* Savings goals overview

#### 3.3 Accounts & Transactions

* Manual account creation
* Import of transactions via CSV
* Transaction listing, filtering, searching, and tagging
* Automatic categorization rules
* Duplicate detection
* Reconciliation status tracking

#### 3.4 Payments & Transfers

* Internal wallet-to-wallet transfers
* Scheduled payments
* Recurring payments
* Payment status lifecycle: `created → pending → completed | failed | reversed` (see Section 7 for full state machines)
* Inbound webhook handlers for payment status updates from external providers (HMAC-SHA256 signature verified)
* Outbound webhooks to notify B2B clients of payment events

#### 3.5 Budgets & Goals

* Monthly budget setup by category
* Goal definitions with target amount and deadline
* Progress tracking (derived from transaction data, not stored counters — see Section 7)
* Budget overspend alerts

#### 3.6 Notifications

* In-app notifications
* Email notifications (via configurable provider: SendGrid, AWS SES, or equivalent)
* WebSocket live updates for status changes (via Django Channels — see Section 5)
* Event-driven notifications for payment and risk events

#### 3.7 Admin & Audit

* Immutable, hash-chained audit logs for sensitive actions (see Section 7 and Section 9)
* Basic admin panel for user and transaction oversight
* Manual account freeze/unfreeze

#### 3.8 Accessibility

> [FIX #35] Added as an MVP requirement, not an afterthought.

* All UI must meet WCAG 2.1 Level AA compliance
* Full keyboard navigation support
* Screen reader compatibility (ARIA roles and labels)
* Minimum colour contrast ratio of 4.5:1

---

### Phase 2

#### 3.9 Investment Module

* Portfolio creation and asset allocation
* Holdings view with real-time performance tracking (prices refreshed via scheduled job — see Section 7)
* Risk profile and suitability checks
* Asset allocation recommendations
* Scenario simulation for market changes (Rust engine)

#### 3.10 Advanced Analytics

* Spending breakdown by category, merchant, and time range
* Income stability analysis
* Cashflow forecasting
* Anomaly detection for unusual transactions
* Comparative reports across months and quarters

#### 3.11 Real-Time Eventing

* Live transaction updates
* Payment status streams
* Notification preferences and digest modes
* Support console for internal ops

#### 3.12 Document & Statement Management

* Statement uploads
* OCR extraction pipeline for PDFs/images
* Searchable document archive
* Export statements and reports

---

### Phase 3

#### 3.13 Open Banking / Aggregation Layer

* Bank account connection via third-party providers or simulated connectors
* Normalized financial data ingestion
* Consent lifecycle management
* Account sync jobs and webhook handlers

#### 3.14 Advanced Risk Engine

* Behavioral risk scoring
* Fraud heuristics
* Transaction velocity checks
* Device fingerprinting support
* Rule-based escalation workflows

#### 3.15 Multi-Tenant / B2B Extensions

* Team accounts
* Shared ledgers
* Role-based access control at tenant level
* Organization dashboards
* API keys for business clients

#### 3.16 AI-Assisted Insights

* Spending recommendations
* Natural-language financial summaries
* Goal optimization suggestions
* Categorization assistance with human override

---

## 4. Non-Functional Requirements

### Scalability

* Support horizontal scaling across stateless application services
* Background workloads must be fully queue-based
* Reads must be cache-friendly and index-driven
* Separate hot-path transactional flows from analytical workloads
* Architecture should support millions of transactions and high notification volume

### Performance

> [FIX #27] Expanded SLO targets to cover more than just the dashboard.

| Operation | Target | Measurement |
|---|---|---|
| Dashboard load (cached path) | p95 < 300 ms | Prometheus histogram |
| Dashboard load (uncached) | p95 < 800 ms | Prometheus histogram |
| Payment creation | p99 < 500 ms | Prometheus histogram |
| Transaction list (first page) | p95 < 200 ms | Prometheus histogram |
| Notification delivery | p99 < 5 s | Queue lag metric |
| CSV import (1 000 rows) | < 30 s (async) | Job duration metric |
| Rust risk calculation | p99 < 50 ms | Internal timer |

* Async processing for heavy tasks: categorization, report generation, sync jobs
* Use read replicas or denormalized read models where appropriate

### Reliability

* Services should degrade gracefully when non-critical dependencies fail
* Retries, idempotency, and dead-letter queues for async operations
* Graceful handling of duplicate events and webhook replays

### Security

* Strong encryption in transit and at rest
* MFA, RBAC, and least-privilege access control
* Audit logging for all sensitive actions
* Secrets management outside source control
* Protection against OWASP Top 10 risks

### Maintainability

* Modular monolith or service-oriented architecture with clear bounded contexts
* High code coverage for critical flows (minimum 80% for payment, ledger, and auth paths)
* Strict typing and linting
* Domain-driven design and explicit interfaces
* Architecture Decision Records (ADRs) stored in `/docs/adr/` for every significant design choice

### Compliance Awareness

* GDPR-friendly data handling patterns
* PCI-DSS-aware payment design boundaries
* Data retention and deletion workflows
* Consent tracking and purpose limitation
* Tamper-evident audit logs

---

## 5. System Architecture

### Recommended Architecture Style

A **hybrid architecture**:

* **Django** as the core business platform for identity, admin, user management, ledger, and operations
* **FastAPI** for high-throughput or specialized services: analytics, risk scoring, streaming APIs, and external integrations
* **GraphQL** as the frontend aggregation layer for complex read operations
* **Rust** for performance-critical calculation or risk engine components, compiled as a shared library (via PyO3) for in-process calls from Django/FastAPI, with an optional WASM build for browser-side simulation previews
* **Celery + Redis/RabbitMQ** for async jobs and event processing

### Why This Structure

* Django excels at rapid, secure business application development and admin workflows
* FastAPI is ideal for async-first, lightweight, high-performance microservices
* GraphQL reduces frontend over-fetching and supports flexible UI composition
* Rust provides deterministic performance for calculation-heavy or latency-sensitive code paths via PyO3 (zero-copy FFI, no network hop)
* Queue-based processing keeps user-facing APIs responsive

### REST vs GraphQL — Frontend Decision Boundary

> [FIX #8] Explicit rule replacing the previous vague guidance.

| Use GraphQL when… | Use REST when… |
|---|---|
| Reading nested / composed data (dashboard, portfolio overview, transaction feed) | Authenticating (login, logout, token refresh, MFA) |
| The UI drives the field selection | Uploading files (CSV import, document upload) |
| Aggregating data from multiple backend services | Receiving inbound webhooks from external providers |
| Implementing real-time subscriptions | Performing simple, single-resource writes with idempotency headers |

### WebSocket Responsibility

> [FIX #7] Single assignment replaces the previous ambiguity.

* **Django Channels** handles all user-facing WebSocket connections: payment status updates, notification pushes, and live transaction feeds. This keeps user session context in one place.
* **FastAPI** WebSocket endpoints are used only for internal service-to-service streaming (e.g. the risk service streaming scoring events to an internal consumer). These are never exposed to the browser.

### High-Level Components

1. **Frontend**
   * Next.js + TypeScript
   * Apollo Client for GraphQL
   * React Query for REST-backed queries
   * Tailwind CSS + component library
   * WebSocket client connected to Django Channels
   * WASM module (optional, Phase 3) for in-browser simulation previews

2. **API Gateway / BFF**
   * GraphQL API with Strawberry
   * Aggregates data from Django and FastAPI services
   * Enforces request shaping and frontend-friendly contracts
   * Authenticates users via cookie/JWT before forwarding requests

3. **Django Core Service**
   * Users, accounts, ledger entries, transactions, payments, budgets, audit logs, permissions
   * Django Admin for internal ops
   * Django REST Framework for auth, operational, and webhook endpoints
   * Django Channels for WebSocket user connections

4. **FastAPI Services**
   * Analytics service (reads from PostgreSQL read replica)
   * Risk scoring service
   * Notification service
   * Document processing service
   * Open banking/integration adapters

5. **Rust Engine**
   * Compiled as a Python extension via PyO3 and imported directly by Django/FastAPI
   * Portfolio risk calculations
   * Scenario simulations
   * Fast fee/interest computation
   * Optional `wasm-pack` WASM build for frontend simulation previews (served as a static asset via Next.js)

6. **Infrastructure Services**
   * PostgreSQL (primary) as system of record
   * PostgreSQL read replica for analytics queries
   * PgBouncer for connection pooling (transaction mode for stateless services)
   * Redis for cache, rate limiting, Celery broker, and short-lived state
   * RabbitMQ (Phase 2+) for stronger messaging semantics and dead-letter queue support
   * Object storage (AWS S3 or compatible) for documents and exports
   * Observability stack: Prometheus, Grafana, Loki/ELK, OpenTelemetry, Sentry

### Service-to-Service Authentication

> [FIX #9] New section.

Internal service calls (GraphQL gateway → Django, GraphQL gateway → FastAPI, Django → FastAPI) are authenticated using short-lived internal JWTs signed with a shared HMAC secret (HS256). Each service validates the JWT on every inbound internal request. The gateway mints the internal token after validating the user-facing credential. Internal tokens have a 60-second TTL and carry the calling service name and user context.

For higher-assurance environments (Phase 3+), replace shared HMAC with mTLS using a service mesh (e.g. Istio or Linkerd).

### Communication Patterns

* Synchronous: REST, GraphQL, internal HTTP with service-to-service JWT
* Asynchronous: Celery tasks, transactional outbox events, message broker
* Real-time: Django Channels WebSockets for user-facing connections

### Data Flow Example: Payment

1. User submits payment request via frontend
2. GraphQL mutation validates input and forwards to Django REST endpoint with idempotency key
3. Django writes a `Payment` record and a corresponding `OutboxEvent` in the same database transaction
4. Django returns the new payment to the GraphQL gateway
5. Celery outbox poller picks up the `OutboxEvent` and publishes it to the broker
6. Risk service evaluates the payment; result updates payment status via internal API
7. Notification service sends email and in-app notification
8. Django Channels pushes status update to the user's WebSocket connection
9. Every stage is recorded in the append-only `AuditLog`

---

## 6. Detailed Tech Stack With Justification

### Backend

* **Django**: Core transactional backend, ORM, auth, admin, mature ecosystem, strong security defaults
* **Django REST Framework**: Stable REST endpoints for auth, uploads, and operational APIs
* **FastAPI**: Async services, low-latency endpoints, typed request/response models, excellent OpenAPI support
* **Strawberry GraphQL**: Type-first GraphQL schema with Python typing alignment
* **Celery**: Distributed background job execution, scheduled tasks, event processing
* **Django Channels**: WebSockets and live updates within Django ecosystem
* **Redis**: Caching, rate limiting, Celery broker, pub/sub
* **RabbitMQ**: Reliable task/event delivery for stronger messaging semantics (Phase 2+)
* **PostgreSQL**: Relational source of truth; transactions, indexing, JSONB, partitioning
* **PgBouncer**: Connection pooling between application services and PostgreSQL
* **PyO3**: Rust-Python FFI bridge for in-process Rust calls
* **Rust + wasm-pack**: Performance-sensitive computations and optional WASM browser build
* **pytest + factory_boy**: Expressive testing and efficient fixtures
* **mypy**: Static type checking for safer refactors
* **ruff / black / isort**: Formatting and linting discipline
* **bandit + semgrep**: SAST security scanning in CI
* **pip-audit**: Dependency vulnerability scanning in CI

### Frontend

* **Next.js + TypeScript**: Modern, SEO-friendly, structured frontend with type safety
* **Apollo Client**: GraphQL data management
* **React Query**: REST-backed queries (auth, file uploads)
* **Tailwind CSS + component library**: Fast, consistent UI implementation
* **WebSocket client**: Live updates and notifications
* **react-intl / next-intl** (Phase 2): Internationalisation support

### DevOps / Platform

* **Docker + Docker Compose**: Reproducible local development (includes seed data via `make seed`)
* **Kubernetes-ready manifests**: Production deployment portability
* **GitHub Actions**: CI/CD pipelines (lint → test → SAST → build → deploy)
* **Prometheus + Grafana**: Metrics collection and dashboards
* **Loki or ELK**: Centralized logging and search
* **OpenTelemetry**: Tracing and observability correlation
* **Sentry**: Error monitoring and alerting
* **OWASP ZAP**: DAST against staging environment before each release

### Security / Auth

* **OAuth2 / OpenID Connect**: Federated login and standard auth flows
* **HTTP-only secure session cookies** for web frontend (mitigates XSS token theft; Django CSRF protection applies)
* **Short-lived JWTs** for mobile API clients and service-to-service calls
* **TOTP MFA**: Stronger account security
* **Vault or cloud secrets manager**: Secrets storage with 90-day rotation cadence for DB credentials, on-demand rotation on compromise
* **KMS-backed encryption**: Key management for sensitive data at rest

---

## 7. Data Architecture

### 7.1 Money Representation

> [FIX #2] Mandatory across the entire codebase.

All monetary amounts are stored as **`NUMERIC(19, 4)`** in PostgreSQL. This accommodates fiat currencies (2 decimal places) and most crypto assets (up to 4 decimal places). Use Python's `decimal.Decimal` throughout the application layer — never `float`. Financial arithmetic uses the `decimal` standard library with `ROUND_HALF_EVEN` (banker's rounding).

For currencies that require more precision (e.g. 8 decimal places for Bitcoin), extend to `NUMERIC(30, 8)` and document the exception.

A `Money` value object (amount + ISO 4217 currency code) is used throughout the domain layer.

### 7.2 Ledger Model

> [FIX #1] Replaces the dangerous stored `balance` pattern.

FinLedger uses a **single-entry ledger** for the MVP, evolving to **double-entry** in Phase 2.

**MVP — Append-only transaction log:**
* `Account.balance` is **not stored**. It is derived by summing `LedgerEntry` rows for the account.
* A `LedgerEntry` row is created for every balance-changing event (credit or debit).
* The derived balance is cached in Redis with a short TTL (e.g. 30 seconds) to avoid full scans on every dashboard load.
* A background reconciliation job periodically validates cached balances against the sum of ledger entries and raises an alert on discrepancy.

**Phase 2 — Double-entry bookkeeping:**
* Every financial event creates two `JournalEntry` rows: one debit and one credit, always summing to zero.
* Adds `LedgerAccount` (chart of accounts) to the data model.
* Enables proper P&L, balance sheet, and reconciliation reporting.

**Similarly:**
* `Budget.spent_amount` is derived by summing `LedgerEntry` rows for the budget's category in the budget period.
* `FinancialGoal.current_amount` is derived from the associated account's balance.
* Neither is stored as a mutable column.

### 7.3 State Machines

> [FIX #3] State machines for every entity with a `status` field.

#### User Status
```
pending_verification → active → suspended | deleted
                                ↑
                           (admin action)
```

#### Account Status
```
active → frozen | closed
         ↑
    (admin or user action; frozen accounts block new transactions but retain history)
```

#### Transaction Status
```
pending → posted | failed | reversed
```

#### Payment Status
```
created → pending → completed
                 └→ failed → reversed (optional, if already settled)
```
Cancellation is only permitted from `created` or `pending`. Terminal states: `completed`, `reversed`, `failed` (non-reversed).

#### FinancialGoal Status
```
active → achieved | cancelled | expired
```

#### Budget Status
```
active → overspent (soft state, derived)
       → archived
```

All status transitions are enforced at the service layer, not just the API layer. Invalid transitions raise a domain exception and are not persisted.

### 7.4 Exchange Rates

> [FIX #24] New section.

* An `ExchangeRate` table stores daily rates from a configured provider (default: Open Exchange Rates; swappable via interface).
* A Celery beat job refreshes rates once per hour for actively used currency pairs.
* Net worth on the dashboard is computed by converting all account balances to the user's `display_currency` using the most recent available rate.
* The `ExchangeRate` row used in a report or conversion is recorded alongside the result for auditability.

### 7.5 Timezone Handling

> [FIX #25] System-wide invariant.

* All timestamps are stored as UTC `TIMESTAMPTZ` in PostgreSQL.
* The user's `timezone` preference (IANA tz string, e.g. `Asia/Karachi`) is stored on their profile.
* All date-based report boundaries (e.g. "this month's spending") are computed server-side using the user's timezone.
* The API always returns timestamps in ISO 8601 UTC format. The frontend performs local display conversion.

### 7.6 Database Schema

#### User
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| email | VARCHAR UNIQUE | |
| password_hash | VARCHAR | Argon2id |
| full_name | VARCHAR | |
| phone_number | VARCHAR | |
| timezone | VARCHAR | IANA tz string, default `UTC` |
| display_currency | CHAR(3) | ISO 4217, default `USD` |
| status | VARCHAR | See state machine §7.3 |
| mfa_enabled | BOOLEAN | |
| version | INTEGER | Optimistic locking |
| deleted_at | TIMESTAMPTZ NULL | Soft delete |
| created_at | TIMESTAMPTZ | |
| updated_at | TIMESTAMPTZ | |

#### Organization / Tenant
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| name | VARCHAR | |
| owner_id | UUID FK → User | |
| plan | VARCHAR | |
| status | VARCHAR | |
| created_at | TIMESTAMPTZ | |
| updated_at | TIMESTAMPTZ | |

#### Account
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| user_id | UUID FK → User | |
| organization_id | UUID FK → Organization NULL | |
| account_type | VARCHAR | checking, savings, investment, wallet |
| currency | CHAR(3) | ISO 4217, validated |
| status | VARCHAR | See state machine §7.3 |
| external_provider_id | VARCHAR NULL | |
| version | INTEGER | Optimistic locking |
| deleted_at | TIMESTAMPTZ NULL | Soft delete |
| created_at | TIMESTAMPTZ | |
| updated_at | TIMESTAMPTZ | |

> Note: No `balance` column. Balance is derived from `LedgerEntry` (see §7.2).

#### LedgerEntry
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| account_id | UUID FK → Account | |
| transaction_id | UUID FK → Transaction NULL | |
| payment_id | UUID FK → Payment NULL | |
| entry_type | VARCHAR | credit, debit |
| amount | NUMERIC(19,4) | Always positive |
| currency | CHAR(3) | |
| occurred_at | TIMESTAMPTZ | |
| created_at | TIMESTAMPTZ | Insert-only; no updates |

#### Transaction
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| account_id | UUID FK → Account | |
| user_id | UUID FK → User | |
| amount | NUMERIC(19,4) | |
| currency | CHAR(3) | ISO 4217, validated |
| category_id | UUID FK → Category NULL | |
| merchant_name | VARCHAR | |
| description | VARCHAR | |
| transaction_type | VARCHAR | income, expense, transfer, fee |
| status | VARCHAR | See state machine §7.3 |
| occurred_at | TIMESTAMPTZ | |
| posted_at | TIMESTAMPTZ NULL | |
| metadata | JSONB | Schema: `{source, import_id, raw_description, geo: {lat, lng}, merchant_category_code}` |
| created_at | TIMESTAMPTZ | |
| updated_at | TIMESTAMPTZ | |

#### Category
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| name | VARCHAR | |
| parent_id | UUID FK → Category NULL | Max depth: 2 levels; enforced by trigger |
| depth | SMALLINT | 0 = root, 1 = sub-category; computed on insert |
| system_category | BOOLEAN | System categories cannot be deleted |
| created_at | TIMESTAMPTZ | |
| updated_at | TIMESTAMPTZ | |

> [FIX #29] Depth column and max-depth constraint added to prevent runaway recursion.

#### Payment
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| from_account_id | UUID FK → Account | |
| to_account_id | UUID FK → Account NULL | Null for external payments |
| amount | NUMERIC(19,4) | |
| currency | CHAR(3) | ISO 4217 |
| status | VARCHAR | See state machine §7.3 |
| scheduled_for | TIMESTAMPTZ NULL | |
| idempotency_key | VARCHAR UNIQUE | UUID v4; unique index; 24h TTL enforced in Redis |
| provider_reference | VARCHAR NULL | |
| version | INTEGER | Optimistic locking |
| created_at | TIMESTAMPTZ | |
| updated_at | TIMESTAMPTZ | |

#### Budget
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| user_id | UUID FK → User | |
| category_id | UUID FK → Category | |
| period_type | VARCHAR | monthly, quarterly |
| limit_amount | NUMERIC(19,4) | |
| currency | CHAR(3) | |
| start_date | DATE | |
| end_date | DATE | |
| created_at | TIMESTAMPTZ | |
| updated_at | TIMESTAMPTZ | |

> Note: No `spent_amount` column. Spending is derived from `LedgerEntry` (see §7.2).

#### FinancialGoal
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| user_id | UUID FK → User | |
| goal_type | VARCHAR | savings, debt_payoff, investment |
| target_amount | NUMERIC(19,4) | |
| currency | CHAR(3) | |
| target_date | DATE | |
| status | VARCHAR | See state machine §7.3 |
| created_at | TIMESTAMPTZ | |
| updated_at | TIMESTAMPTZ | |

> Note: No `current_amount` column. Progress is derived (see §7.2).

#### ExchangeRate
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| base_currency | CHAR(3) | ISO 4217 |
| quote_currency | CHAR(3) | ISO 4217 |
| rate | NUMERIC(30,10) | |
| provider | VARCHAR | e.g. `open_exchange_rates` |
| fetched_at | TIMESTAMPTZ | |

#### Portfolio
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| user_id | UUID FK → User | |
| name | VARCHAR | |
| risk_profile | VARCHAR | conservative, balanced, aggressive, custom |
| created_at | TIMESTAMPTZ | |
| updated_at | TIMESTAMPTZ | |

#### Asset
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| symbol | VARCHAR UNIQUE | |
| name | VARCHAR | |
| asset_type | VARCHAR | stock, etf, crypto, bond, cash_equivalent |
| market | VARCHAR | |
| created_at | TIMESTAMPTZ | |
| updated_at | TIMESTAMPTZ | |

#### AssetPrice
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| asset_id | UUID FK → Asset | |
| price | NUMERIC(30,8) | |
| currency | CHAR(3) | |
| source | VARCHAR | e.g. `yahoo_finance`, `coingecko` |
| fetched_at | TIMESTAMPTZ | |

> [FIX #4] Replaces the `Holding.current_price` anti-pattern. Prices are maintained by a scheduled Celery beat job that refreshes every 15 minutes for active holdings. The `Holding` entity references the latest `AssetPrice` at query time.

#### Holding
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| portfolio_id | UUID FK → Portfolio | |
| asset_id | UUID FK → Asset | |
| quantity | NUMERIC(30,8) | |
| average_cost | NUMERIC(30,8) | |
| currency | CHAR(3) | |
| created_at | TIMESTAMPTZ | |
| updated_at | TIMESTAMPTZ | |

> Note: No `current_price` column. Current price is looked up from `AssetPrice` at query time.

#### Notification
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| user_id | UUID FK → User | |
| channel | VARCHAR | in_app, email, push |
| title | VARCHAR | |
| body | TEXT | |
| read_at | TIMESTAMPTZ NULL | |
| event_type | VARCHAR | |
| created_at | TIMESTAMPTZ | |

#### AuditLog
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| actor_user_id | UUID FK → User NULL | Null for system-initiated events |
| action | VARCHAR | e.g. `payment.created`, `account.frozen` |
| entity_type | VARCHAR | |
| entity_id | UUID | |
| before_state | JSONB NULL | |
| after_state | JSONB NULL | |
| ip_address | INET | |
| user_agent | VARCHAR | |
| record_hash | CHAR(64) | SHA-256 of `(previous_hash \|\| event_data)` |
| created_at | TIMESTAMPTZ | |

> [FIX #20] `record_hash` creates a hash chain. The table is `INSERT`-only; `UPDATE` and `DELETE` are blocked via PostgreSQL row-level security policy. For additional assurance in Phase 3, ship records to a WORM-enabled append-only store (e.g. AWS CloudTrail, Glacier, or an immutable S3 bucket with Object Lock).

#### OutboxEvent
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| event_type | VARCHAR | |
| payload | JSONB | |
| status | VARCHAR | pending, published, failed |
| retries | SMALLINT | |
| created_at | TIMESTAMPTZ | |
| processed_at | TIMESTAMPTZ NULL | |

> **Transactional Outbox Pattern** [FIX #15]: `OutboxEvent` rows are written in the same database transaction as the domain change they represent. A Celery poller reads `pending` events, publishes them to the message broker, then marks them `published`. This ensures that a domain write and its downstream event publish are atomic — eliminating the dual-write problem where the domain write succeeds but the broker publish fails (or vice versa). Events in `failed` status with `retries >= MAX_RETRIES` are routed to a dead-letter queue for manual inspection.

### 7.7 Indexing Strategy

* Index all foreign keys
* Composite index on `(user_id, created_at DESC)` for transaction feeds
* Composite index on `(account_id, occurred_at DESC)` for account statements
* Composite index on `(asset_id, fetched_at DESC)` for latest price lookups
* Partial index on `status = 'pending'` for payment polling queries
* Partial index on `status = 'pending'` for outbox poller queries
* Unique index on `Payment.idempotency_key`
* Unique index on `Payment.provider_reference` (where not null)
* Unique index on `Asset.symbol`
* Full-text or trigram index (`pg_trgm`) on `Transaction.merchant_name` and `Transaction.description`
* Partition `LedgerEntry` and `Transaction` by `occurred_at` (monthly ranges) when row counts exceed 50 M

### 7.8 Soft Delete and Data Retention

> [FIX #14]

* `User` and `Account` have a `deleted_at` column. Default querysets filter `deleted_at IS NULL`.
* Financial records (`Transaction`, `LedgerEntry`, `AuditLog`, `Payment`) are **never soft-deleted** — they are retained for audit and regulatory purposes.
* Retention policy: financial records retained for 7 years (configurable per jurisdiction); `AuditLog` retained for 10 years.
* GDPR deletion workflow: anonymise the `User` row (nullify PII fields, set email to a hash), retain financial records in anonymised form.

---

## 8. API Design

### 8.1 Error Response Format

> [FIX #16] Standardised across REST and GraphQL.

**REST:** RFC 7807 Problem Details (`Content-Type: application/problem+json`):
```json
{
  "type": "https://finledger.io/errors/insufficient-funds",
  "title": "Insufficient Funds",
  "status": 402,
  "detail": "Account ACC_123 has a balance of 10.00 USD; attempted to transfer 50.00 USD.",
  "instance": "/api/payments/PMT_456",
  "trace_id": "abc123"
}
```

**GraphQL:** Errors follow the GraphQL spec `errors` array, extended with:
```json
{
  "errors": [{
    "message": "Insufficient funds",
    "extensions": {
      "code": "INSUFFICIENT_FUNDS",
      "trace_id": "abc123"
    }
  }]
}
```

### 8.2 Pagination

> [FIX #17]

* Cursor-based pagination on all list endpoints.
* Cursor: base64-encoded `{"id": "<uuid>", "created_at": "<iso8601>"}`.
* Default page size: 25. Maximum page size: 100.
* REST response envelope:
```json
{
  "data": [...],
  "pagination": {
    "next_cursor": "eyJpZ...",
    "has_next": true,
    "total_count": null
  }
}
```
* `total_count` is `null` by default (expensive); can be requested via `?include_count=true` with an explicit performance warning in docs.

### 8.3 API Versioning

> [FIX #18]

* URL path versioning: `/api/v1/`, `/api/v2/`.
* A version is supported for a minimum of 12 months after the next version is released.
* Deprecation is announced via `Deprecation` and `Sunset` response headers (RFC 8594).
* Breaking changes always require a new version. Additive changes (new optional fields, new endpoints) are made within the current version.

### 8.4 Rate Limiting

> [FIX #32] Enforced at the API gateway / Django middleware via Redis.

| Tier | Limit |
|---|---|
| Auth endpoints (login, register) | 10 req / min per IP |
| MFA endpoints | 5 req / min per user |
| Read endpoints (authenticated) | 300 req / min per user |
| Write endpoints (authenticated) | 60 req / min per user |
| Payment creation | 10 req / min per user |
| Admin endpoints | 30 req / min per admin user |
| Webhook inbound | 100 req / min per registered provider IP |

Rate limit responses return `429 Too Many Requests` with `Retry-After` and `X-RateLimit-Reset` headers.

### 8.5 Idempotency

> [FIX #33]

* Header name: `Idempotency-Key`
* Format: UUID v4
* Storage: Redis key `idempotency:{key}`, TTL 24 hours, value = serialised response
* On duplicate detection: return the cached response with `200 OK` and `Idempotency-Replayed: true` header
* Required on: `POST /api/payments`, `POST /api/accounts`, `POST /api/transfers`
* Missing key on required endpoints returns `400 Bad Request`

### 8.6 Webhooks

> [FIX #19] Inbound and outbound now defined separately.

**Inbound (external providers → FinLedger):**
* Endpoint: `POST /api/webhooks/{provider}/events`
* Signature verification: HMAC-SHA256 over raw request body using a per-provider shared secret stored in Vault
* Header: `X-Signature: sha256=<hex_digest>`
* Reject requests where signature is absent or invalid with `401 Unauthorized`
* Process events idempotently using `event_id` from provider payload

**Outbound (FinLedger → B2B clients, Phase 3):**
* Clients register webhook URLs with an allowlisted HTTPS scheme
* FinLedger signs outbound payloads with `X-FinLedger-Signature`
* Delivery: at-least-once with exponential backoff (1s, 5s, 30s, 5m, 30m)
* Dead-letter after 5 failed attempts; manual retry available via admin

### 8.7 REST Endpoints

#### Auth
* `POST /api/v1/auth/register`
* `POST /api/v1/auth/login`
* `POST /api/v1/auth/logout`
* `POST /api/v1/auth/refresh`
* `POST /api/v1/auth/mfa/verify`
* `POST /api/v1/auth/password/reset-request`
* `POST /api/v1/auth/password/reset-confirm`

#### Accounts
* `GET /api/v1/accounts`
* `POST /api/v1/accounts`
* `GET /api/v1/accounts/{id}`
* `PATCH /api/v1/accounts/{id}`
* `DELETE /api/v1/accounts/{id}`

#### Transactions
* `GET /api/v1/transactions`
* `POST /api/v1/transactions/import`
* `GET /api/v1/transactions/{id}`
* `PATCH /api/v1/transactions/{id}`

#### Payments
* `POST /api/v1/payments` (requires `Idempotency-Key`)
* `GET /api/v1/payments`
* `GET /api/v1/payments/{id}`
* `POST /api/v1/payments/{id}/cancel`

#### Budgets & Goals
* `GET /api/v1/budgets`
* `POST /api/v1/budgets`
* `GET /api/v1/goals`
* `POST /api/v1/goals`

#### Notifications
* `GET /api/v1/notifications`
* `PATCH /api/v1/notifications/{id}/read`

#### Exchange Rates
* `GET /api/v1/exchange-rates?base={currency}&quote={currency}`

#### Admin / Ops
* `GET /api/v1/admin/audit-logs`
* `POST /api/v1/admin/users/{id}/freeze`
* `POST /api/v1/admin/users/{id}/unfreeze`

#### Webhooks
* `POST /api/v1/webhooks/{provider}/events`

### 8.8 GraphQL API

#### Query Examples
* `me` — current user profile and preferences
* `dashboardSummary` — net worth, cash balance, goal progress, recent activity
* `transactions(filter, pagination)` — paginated transaction feed
* `portfolioOverview` — holdings with current prices from `AssetPrice`
* `budgetsSummary` — budget limits with derived spending
* `goalsProgress` — goals with derived current amounts
* `notificationsUnreadCount`
* `exchangeRate(base, quote)` — latest rate

#### Mutation Examples
* `createPayment` — forwards to REST with idempotency key
* `schedulePayment`
* `importTransactions`
* `updateBudget`
* `createGoal`
* `categorizeTransaction`
* `freezeAccount`

#### Subscription Examples
* `paymentStatusUpdated(paymentId)`
* `transactionImported`
* `notificationReceived`
* `riskAlertRaised`

### 8.9 API Design Principles

* Idempotency for all payment and write-heavy operations
* Cursor-based pagination with 25-item default page size
* URL path versioning (`/api/v1/`) with 12-month deprecation guarantee
* Field-level authorization in GraphQL resolvers
* Strict input validation and typed schemas (Pydantic for FastAPI, DRF serializers for Django)
* RFC 7807 error format for REST; extensions-based errors for GraphQL
* Webhook signature verification for all inbound external callbacks

---

## 9. Security & Compliance

### Authentication & Authorization

* OAuth2/OpenID Connect for identity federation
* MFA with TOTP
* Role-based access control
* Optional attribute-based checks for sensitive admin actions
* Session/device management and revocation

### Session Strategy

> [FIX #23]

* **Web frontend**: HTTP-only, `Secure`, `SameSite=Strict` session cookies managed by Django. CSRF protection via Django's built-in middleware.
* **Mobile / third-party API clients**: Short-lived JWTs (15-minute access token, 7-day refresh token stored securely on device).
* **Service-to-service**: Internal JWTs (60-second TTL, HS256, mTLS in Phase 3).

### Data Protection

* TLS 1.2+ everywhere; TLS 1.3 preferred
* Encryption at rest for database (`pg_crypto` or cloud-managed KMS) and object storage (SSE-KMS)
* Field-level encryption for highly sensitive values (e.g. external provider credentials)
* Tokenization or masking where full values are unnecessary
* Vault for secret storage; 90-day rotation cadence for database credentials; immediate rotation on compromise; services reload secrets without restart via Vault dynamic secrets or sidecar injection

### Financial-Grade Controls

* Append-only, hash-chained audit trail for all money-movement actions
* Idempotency keys for payment creation
* Optimistic locking on `Payment`, `Account` to prevent concurrent mutation conflicts
* Velocity limits and suspicious activity rules (Phase 2 risk engine)
* Approval workflow for privileged admin actions

### Frontend Security

> [FIX #22]

* `Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self' wss://;`
* `X-Frame-Options: DENY`
* `Referrer-Policy: strict-origin-when-cross-origin`
* `Permissions-Policy: geolocation=(), microphone=(), camera=()`
* Subresource Integrity (`integrity` attribute) for any externally loaded scripts

### SSRF Mitigations

> [FIX #21] Applied to any feature accepting external URLs (webhooks, integration connectors).

* Allowlist HTTPS scheme only; reject `http://`, `file://`, `ftp://`, etc.
* Resolve DNS before making the request; reject responses resolving to RFC 1918 addresses (10.x, 172.16–31.x, 192.168.x), loopback (127.x), and link-local (169.254.x)
* Route all outbound HTTP through an egress proxy with its own IP allowlist
* Set strict timeouts (connect: 3s, read: 10s) on all outbound requests

### Secrets Rotation

> [FIX #34]

| Secret Type | Rotation Cadence | Reload Strategy |
|---|---|---|
| Database credentials | Every 90 days | Vault dynamic secrets; app picks up new credentials on next connection pool cycle |
| Internal JWT signing secret | Every 30 days | Rolling update: accept both old and new secret for a 5-minute overlap window |
| External provider API keys | On expiry or compromise | Manual trigger via admin; immediate |
| HMAC webhook secrets | On compromise or provider request | Rotated per provider independently |

### Compliance Considerations

* **GDPR**: data export, deletion/anonymisation workflows, consent tracking, purpose limitation
* **PCI-DSS awareness**: isolate payment-sensitive flows, avoid storing card data directly, use tokenized providers
* **Retention policies**: financial records 7 years; audit logs 10 years; configurable per jurisdiction
* **Access logging**: record who accessed sensitive records and when
* **Data minimisation**: store only what is needed for business purpose

### Audit Logging Requirements

Log authentication events, balance-changing events, administrative changes, consent changes, data export and deletion actions. Every log entry is part of a SHA-256 hash chain stored in an `INSERT`-only table.

### Security Scanning in CI

> [FIX #38]

* SAST: `bandit` and `semgrep` on every pull request; block merge on high-severity findings
* Dependency scanning: `pip-audit` (Python), `npm audit` (frontend) on every pull request
* DAST: OWASP ZAP automated scan against the staging environment as a post-deploy step before every release

---

## 10. Project Structure & Folder Layout

### 10.1 Django Core Service

```
backend/
  django_service/
    manage.py
    pyproject.toml
    config/
      settings/
        base.py
        dev.py
        prod.py
        test.py
      urls.py
      asgi.py
      wsgi.py
    apps/
      users/
      accounts/
      ledger/          ← LedgerEntry, JournalEntry (Phase 2)
      transactions/
      payments/
      budgets/
      goals/
      notifications/
      audit/
      permissions/
      exchange_rates/
      common/
    infrastructure/
      cache/
      messaging/
      storage/
      security/
    tests/
      unit/
      integration/
      factories/
      contract/        ← Pact consumer contracts
    templates/
    static/
```

### 10.2 FastAPI Services

```
services/
  analytics_service/
    app/
      main.py
      api/
      core/
      domain/
      infrastructure/
      schemas/
      workers/
    tests/
  risk_service/
    app/
      main.py
      api/
      domain/
      engine/
      infrastructure/
      schemas/
    tests/
  integration_service/
    app/
      main.py
      api/
      connectors/
      domain/
      infrastructure/
      schemas/
    tests/
```

### 10.3 GraphQL Layer

```
graphql_gateway/
  app/
    schema/
    resolvers/
    loaders/
    auth/
    client/
    subscriptions/
  tests/
    contract/          ← Pact provider verification
```

### 10.4 Rust Component

> [FIX #6, #42] Integration method and WASM pipeline now specified.

```
rust_engine/
  src/
    lib.rs             ← PyO3 module entry point
    calculator/
    risk/
    portfolio/
    wasm/              ← wasm-pack build target (optional)
  Cargo.toml
  pyproject.toml       ← maturin build config for PyO3
```

**Integration:**
* **Primary (in-process):** Compiled via `maturin` as a Python extension (`finledger_engine.so`). Django and FastAPI import it directly: `from finledger_engine import calculate_risk`. Zero network overhead.
* **WASM (Phase 3 browser previews):** Built with `wasm-pack --target bundler`. Output loaded by Next.js via dynamic import. Tested with Jest in a `jsdom` environment. Served as a static asset; falls back to a server-side calculation if WASM fails to load.
* **Fallback:** If the Rust extension is unavailable at startup, services log a warning and use a pure-Python fallback implementation with reduced performance.

### 10.5 Documentation

```
docs/
  adr/                 ← Architecture Decision Records
    001-polyglot-backend.md
    002-money-representation.md
    003-auth-strategy.md
    004-ledger-model.md
    005-rust-integration.md
  api/
  runbooks/
```

> [FIX #40] ADR directory is now part of the repo structure. Every significant architectural decision gets an ADR.

---

## 11. Development Roadmap

> [FIX #5] Roadmap phases now clearly separate from feature phases in Section 3.

### Phase 0 — Foundation
* Define domain boundaries, core entities, and initial ADRs
* Set up repo structure, tooling (ruff, mypy, pre-commit hooks), and CI
* Establish local Docker environment with `make seed` for demo data
* Implement auth foundation and database migrations
* Set up PgBouncer and Redis

### Phase 1 — MVP Core
* User auth and profiles (including timezone and display currency)
* Accounts and ledger (single-entry; derived balances)
* Transactions, budgets, and goals
* Payment lifecycle with idempotency and state machine enforcement
* Audit logging with hash chain
* In-app and email notifications
* Exchange rate fetcher job
* First version of dashboard UI (WCAG 2.1 AA compliant)

### Phase 2 — Intelligence & Real-Time
* GraphQL gateway
* Django Channels WebSocket live updates
* Analytics service (reads from PostgreSQL read replica)
* Transaction categorization pipeline
* Reporting and exports
* Caching strategy and background jobs
* Contract tests between gateway and backend services
* Double-entry ledger migration (expand/contract pattern)

### Phase 3 — Investment & Risk
* Portfolio module and `AssetPrice` refresh jobs
* Rust engine via PyO3 (risk calculations, scenario simulation)
* Optional WASM simulation previews in the frontend
* Alerts and anomaly detection
* Improved admin and compliance tooling
* Outbound webhooks for B2B clients

### Phase 4 — Scale & Hardening
* Load testing and bottleneck removal (target SLOs from Section 4)
* Read model optimisation for dashboard
* RabbitMQ migration for stronger messaging semantics
* Service resilience, retry policies, and dead-letter queues
* Security review: SAST/DAST full pass, penetration test
* Zero-downtime migration rehearsal

### Phase 5 — Production Readiness Showcase
* Kubernetes deployment manifests with health/readiness/liveness probes
* Prometheus dashboards and SLO alerting rules
* DR runbook and backup restoration test
* Comprehensive API documentation
* Demo data seeded via `make seed`
* Polished frontend flows

---

## 12. Testing Strategy & Deployment Guidelines

### Testing Strategy

#### Unit Tests
* Domain services and value objects
* Validation logic
* Ledger calculations (especially derived balance correctness)
* Risk scoring rules
* GraphQL resolver behaviour
* State machine transition enforcement

#### Integration Tests
* Database persistence and derived balance accuracy
* Celery task execution and outbox poller
* External service mocks
* API endpoint contracts (request/response shape)
* Webhook signature verification
* Idempotency key deduplication

#### Contract Tests

> [FIX #37]

* **Pact** for consumer-driven contract testing at service boundaries
* GraphQL gateway is the consumer; Django and FastAPI services are providers
* Contract tests run in CI before any deployment; a failed contract blocks the deploy

#### End-to-End Tests
* Auth flows (register, login, MFA)
* Payment initiation, status transitions, and completion
* Dashboard rendering with live data
* Notification delivery (WebSocket and email)

#### Property-Based / Edge Testing
* Monetary rounding rules (`ROUND_HALF_EVEN`)
* Idempotency behaviour under duplicate requests
* Duplicate event handling (outbox replays)
* Timezone-sensitive reporting boundary conditions

#### Non-Functional Testing
* Load testing for list and dashboard endpoints (target: SLOs from Section 4)
* Queue throughput testing
* OWASP ZAP DAST against staging
* Observability validation (confirm traces are emitted correctly)

### Test Coverage Thresholds

| Path | Minimum Coverage |
|---|---|
| `apps/payments/` | 90% |
| `apps/ledger/` | 90% |
| `apps/users/` (auth) | 85% |
| All other app code | 75% |

### Tooling

* `pytest` for test execution
* `factory_boy` for test data
* `pytest-cov` for coverage reporting
* `mypy` for static typing
* `ruff` for linting
* `pact-python` for contract tests

### Deployment Guidelines

* Use Docker images for every service
* Separate dev, staging, and production environments
* Store all secrets in Vault or cloud secrets manager; never in source control or environment variable files
* Deploy stateless services horizontally behind a load balancer
* Use PgBouncer in front of PostgreSQL
* **Zero-downtime migrations**: follow the expand/contract pattern — (1) deploy additive migration, (2) deploy dual-write code, (3) backfill, (4) deploy read-from-new-column code, (5) drop old column
* Build smoke tests into CI/CD; smoke test runs against staging before production deploy
* Use health checks, readiness probes, and liveness probes in Kubernetes
* Roll out with blue/green or canary strategy

### Release Controls

* Versioned API contracts (`/api/v1/`)
* Database migration compatibility checked by CI (forward-only, no destructive changes without prior deprecation cycle)
* Backward-compatible event schema changes (use field addition, never field removal or type change)
* Feature flags for high-risk capabilities

### Disaster Recovery

> [FIX #28]

| Target | Value |
|---|---|
| RPO (Recovery Point Objective) | < 1 hour |
| RTO (Recovery Time Objective) | < 4 hours |
| Backup type | Daily full backup + continuous WAL archiving (PITR) |
| Backup retention | 30 days |
| Backup location | Geographically separate region from primary |
| Restore test | Monthly; documented in DR runbook |

### Local Development

> [FIX #41]

`make seed` runs a Django management command that uses `factory_boy` to create:
* 3 demo users (individual, power user, admin)
* 5 accounts per user with varied currencies
* 200 transactions per account spanning 6 months
* Sample budgets, goals, and portfolios
* A set of notifications and audit log entries

This serves as both the developer onboarding data and the demo dataset for the portfolio showcase.

---

## 13. Internationalisation & Accessibility

> [FIX #36, #35] New section.

### Internationalisation (i18n)

* **MVP scope**: English-only UI. This is documented; no i18n framework is required in Phase 1.
* **Phase 2**: Add `next-intl` to the Next.js frontend. All user-visible strings are extracted to locale files. Locale detection: user preference stored on profile → `Accept-Language` header → default `en`.
* Number formatting (e.g. `1,234.56` vs `1.234,56`) and date formatting use the user's locale, rendered client-side.
* The API always returns raw numbers and ISO 8601 timestamps; formatting is a frontend responsibility.

### Accessibility

* WCAG 2.1 Level AA is the minimum standard across all frontend screens.
* Full keyboard navigation (no mouse-only interactions).
* All interactive components have ARIA labels and roles.
* Minimum colour contrast ratio: 4.5:1 for body text, 3:1 for large text and UI components.
* Accessibility is verified in CI using `axe-core` (via `@axe-core/react`) in development and Cypress-Axe in E2E tests.

---

## 14. Recommended Quality Bar for the Portfolio

To make this project stand out as a portfolio piece, the final implementation should demonstrate:

* Clean domain boundaries and explicit architecture decisions (backed by ADRs)
* A real ledger mindset — derived balances, state machines, idempotency — not just CRUD screens
* Meaningful async and event-driven processing via the transactional outbox pattern
* Secure auth (HTTP-only cookies for web, JWTs for API) and hash-chained auditability
* Practical use of both REST (auth, writes, webhooks) and GraphQL (reads, dashboard, subscriptions)
* One genuinely performance-focused Rust component exposed via PyO3 with a WASM fallback
* Strong observability (traces, metrics, structured logs) and deployment readiness
* Polished frontend UX with real-time WebSocket behaviour and WCAG 2.1 AA accessibility
* A money representation story that demonstrates financial engineering discipline

---

## 15. Final Scope Recommendation

The best portfolio version of this project is not a giant feature dump. It should feel like a real fintech product with a narrow but deep core:

* Money movement built on a correct ledger model
* Financial visibility with derived, always-accurate numbers
* Risk and compliance awareness (audit trails, state machines, idempotency)
* Real-time user feedback via WebSockets
* Advanced backend architecture with a clear story for every design choice

That combination will showcase senior-level backend thinking far more effectively than a broad but shallow feature list. Every decision in this document should have a traceable reason — document that reason in an ADR, and you have a project that speaks for itself.
