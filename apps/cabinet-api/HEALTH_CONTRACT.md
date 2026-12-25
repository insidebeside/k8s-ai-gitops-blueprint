# Health Contract

This document defines the health and readiness endpoints required for Kubernetes probes.

## Endpoints

### GET `/healthz`
General liveness/health endpoint. Returns `200 OK` when the HTTP server process is responsive.

```json
{
  "status": "healthy"
}
```

### GET `/livez`
Used for Kubernetes `livenessProbe`. Returns `200 OK` when the application event loop is alive.

```json
{
  "status": "alive"
}
```

### GET `/readyz`
Used for Kubernetes `readinessProbe`. Controlled by `REQUIRE_DB` (defaults to `true`, fail-closed).

- Database configuration is resolved from `DATABASE_URL` when set, or assembled from discrete `PGHOST`, `PGPORT` (default `5432`), `PGDATABASE`, `PGUSER`, and `PGPASSWORD` environment variables (matching the CloudNativePG `ai-platform-postgres-app-credentials` Secret keys `database`, `username`, and `password`).
- When `REQUIRE_DB=true` and database configuration is missing: returns `503 Service Unavailable` with `{"status": "not_ready", "db": "unconfigured"}`.
- When `REQUIRE_DB=false` and database configuration is missing: returns `200 OK` with `{"status": "ready", "db": "unconfigured"}`.
- When database configuration is present and `SELECT 1` succeeds: returns `200 OK` with `{"status": "ready", "db": "ok"}`.
- When database configuration is present and `SELECT 1` fails: logs the full exception server-side and returns `503 Service Unavailable` with sanitized payload `{"status": "not_ready", "db": "unavailable"}` (no driver, host, or credential details exposed).
