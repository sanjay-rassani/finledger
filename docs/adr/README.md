# Architecture Decision Records

Every significant architectural decision is recorded here as an ADR
(Req §4 Maintainability, §10.5). ADRs are immutable once accepted; a decision
that changes is captured in a new ADR that supersedes the old one.

Format: [MADR](https://adr.github.io/madr/)-style — Status, Context, Decision,
Consequences.

| ADR | Title | Status |
|---|---|---|
| [001](001-polyglot-backend.md) | Polyglot backend (Django + FastAPI + Rust) | Accepted |
| [002](002-money-representation.md) | Money representation (`NUMERIC(19,4)`, `Decimal`, `ROUND_HALF_EVEN`) | Accepted |
| [003](003-auth-strategy.md) | Auth strategy (cookies for web, JWT for API/service) | Accepted |
| [004](004-ledger-model.md) | Ledger model (single-entry MVP → double-entry Phase 2) | Accepted |
| [005](005-rust-integration.md) | Rust integration (PyO3 + WASM) | Accepted |
