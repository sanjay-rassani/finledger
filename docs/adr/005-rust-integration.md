# ADR 005 — Rust Integration (PyO3 + WASM)

* Status: Accepted
* Date: 2026-06-23
* Deciders: Platform engineering

## Context

Portfolio risk calculations and scenario simulations are latency-sensitive
(target: Rust risk calc p99 < 50ms, Req §4). Doing them in Python is slow;
exposing them as a separate network service adds a hop and serialization
overhead on a hot path. We also want optional in-browser simulation previews
without round-trips (Req §5, §10.4).

## Decision

* **Primary (in-process):** implement the engine in Rust and compile it with
  `maturin` into a Python extension (`finledger_engine`) using **PyO3**.
  Django/FastAPI import it directly (`from finledger_engine import ...`) — zero
  network hop, zero-copy FFI.
* **Browser previews (Phase 3):** build a **WASM** target with
  `wasm-pack --target bundler`, loaded by Next.js via dynamic import and served
  as a static asset.
* **Fallback:** if the extension is unavailable at startup, services log a
  warning and use a pure-Python implementation (reduced performance). The WASM
  path falls back to server-side calculation if it fails to load.

## Consequences

* **Positive:** deterministic low-latency math; single source of truth (one Rust
  codebase → both PyO3 and WASM); graceful degradation via fallbacks.
* **Negative:** adds Rust + maturin + wasm-pack to the build/CI toolchain;
  cross-compilation and ABI concerns; contributors need Rust familiarity for the
  engine.
* **Scope:** Phase 0 scaffolds the `rust_engine/` crate layout and build config
  only; implementations land in Phase 3 (Checkpoints 3.2 and 3.4).
