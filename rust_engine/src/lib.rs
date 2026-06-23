//! FinLedger Rust engine — PyO3 module entry point (Req §5, §10.4).
//!
//! Phase 0 scaffolds the crate layout only. The PyO3 bindings, risk/portfolio
//! calculations, scenario simulation, and the WASM build target are implemented
//! in Phase 3 (Checkpoint 3.2 / 3.4). A pure-Python fallback is used by the
//! services until this extension is built and available.

/// Placeholder so the crate compiles cleanly before Phase 3 wires up PyO3.
pub fn engine_version() -> &'static str {
    env!("CARGO_PKG_VERSION")
}
