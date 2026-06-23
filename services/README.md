# FastAPI Services

High-throughput / specialized services (Req §5, §10.2). Each is an independent
FastAPI app authenticated via short-lived internal JWTs (HS256, 60s TTL).

| Service | Phase | Responsibility |
|---|---|---|
| `analytics_service/` | 2 | Spending breakdown, forecasting, anomaly detection (reads from PostgreSQL read replica) |
| `risk_service/` | 3 | Behavioral risk scoring, fraud heuristics, internal WS streaming |
| `integration_service/` | 3 | Open banking connectors, normalized ingestion, consent lifecycle |

Scaffolded in their respective phases; this directory is a placeholder for the
Phase 0 monorepo layout.
