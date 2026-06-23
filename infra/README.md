# Infrastructure

Deployment and platform configuration (Req §6, §11 Phase 5).

* Kubernetes manifests (health/readiness/liveness probes, blue-green/canary)
* PgBouncer + load balancer config
* Observability stack: Prometheus, Grafana, Loki/ELK, OpenTelemetry, Sentry

Phase 0 ships the local Docker Compose environment at the repo root
(`docker-compose.yml`). Production K8s manifests land in Phase 5.
