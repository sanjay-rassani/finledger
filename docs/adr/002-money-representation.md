# ADR 002 — Money Representation

* Status: Accepted
* Date: 2026-06-23
* Deciders: Platform engineering

## Context

Financial correctness is a core product principle (Req §1, §15). Binary
floating point (`float`/`double`) cannot represent decimal fractions like
`0.10` exactly, leading to rounding drift that is unacceptable in a ledger and
payments system. We need a single, enforced representation across the database,
application, and API layers (Req §7.1).

## Decision

* Store all monetary amounts as **`NUMERIC(19, 4)`** in PostgreSQL — enough for
  fiat (2dp) and most crypto (4dp). Use `NUMERIC(30, 8)` for high-precision
  assets (e.g. BTC) and document the exception.
* Use Python's `decimal.Decimal` everywhere in the application layer.
  **`float` is never used for money.**
* All financial arithmetic uses `ROUND_HALF_EVEN` (banker's rounding).
* A `Money` value object (amount `Decimal` + ISO 4217 currency code) is the
  domain currency type (implemented in Phase 1, Checkpoint 1.2).
* Settings expose `MONEY_MAX_DIGITS=19` / `MONEY_DECIMAL_PLACES=4` as the
  defaults for model fields.

## Consequences

* **Positive:** exact, auditable arithmetic; consistent rounding; no float drift;
  a clear financial-engineering story.
* **Negative:** `Decimal` arithmetic is slower than float and more verbose;
  developers must avoid accidental float coercion.
* **Enforcement:** money columns use `DecimalField`; lint/review forbids `float`
  in money paths; property-based tests assert rounding behaviour (Req §12).
