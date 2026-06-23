# rust_engine

Performance-critical calculation engine (Req §5, §10.4).

* **Primary integration:** compiled via `maturin` into a Python extension
  (`finledger_engine`) and imported in-process by Django/FastAPI (PyO3, zero
  network hop).
* **WASM (Phase 3):** `wasm-pack --target bundler` build for in-browser
  simulation previews loaded by Next.js, with a server-side fallback.
* **Fallback:** if the extension is unavailable at startup, services log a
  warning and use a pure-Python implementation.

The crate structure and build config are scaffolded here in Phase 0; the actual
risk/portfolio/scenario implementations land in Phase 3 (Checkpoint 3.2).

```
src/
  lib.rs        # PyO3 module entry point
  calculator/   # fast fee/interest computation
  risk/         # portfolio risk calculations
  portfolio/    # allocation / scenario simulation
  wasm/         # wasm-pack build target (optional)
```
