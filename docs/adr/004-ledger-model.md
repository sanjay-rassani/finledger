# ADR 004 — Ledger Model

* Status: Accepted
* Date: 2026-06-23
* Deciders: Platform engineering

## Context

A stored, mutable `balance` column is a classic fintech anti-pattern: it drifts
from reality under concurrency, partial failures, or bugs, and it is not
auditable. We need always-correct balances and a clear path to proper
double-entry accounting (Req §7.2, §15).

## Decision

**MVP — single-entry, append-only transaction log:**

* `Account` has **no stored balance**. Balance is derived by summing
  `LedgerEntry` rows for the account.
* A `LedgerEntry` (insert-only; positive amount; `credit`/`debit`) is written
  for every balance-changing event.
* Derived balances are cached in Redis with a short TTL (~30s) to avoid full
  scans on dashboard loads.
* A background reconciliation job validates cached balances against the computed
  sum and alerts on mismatch.
* Similarly, `Budget.spent_amount` and `FinancialGoal.current_amount` are
  derived, never stored.

**Phase 2 — double-entry bookkeeping:**

* Every event creates two `JournalEntry` rows (one debit, one credit) summing to
  zero; add a `LedgerAccount` chart of accounts.
* Migrate via expand/contract (additive → dual-write → backfill → read-new →
  drop old) for zero downtime.

## Consequences

* **Positive:** balances are always correct and auditable; natural fit for the
  hash-chained audit trail; clean evolution to double-entry.
* **Negative:** reads require aggregation (mitigated by Redis cache + later read
  models); high-volume tables need partitioning by `occurred_at` beyond ~50M
  rows (Req §7.7).
* **Coverage:** ledger derivation is held to ≥90% test coverage (Req §12).
