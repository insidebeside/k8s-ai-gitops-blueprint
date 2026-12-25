# Cabinet API

Minimal hardened FastAPI service for the AI Platform GitOps blueprint.

## Structure

- `app/main.py`: FastAPI application (`/`, `/healthz`, `/livez`, `/readyz`, `/version`)
- `tests/test_main.py`: Unit tests covering liveness, readiness, `REQUIRE_DB` semantics, DSN resolution, and error sanitization
- `requirements.txt`: Pinned Python runtime dependencies
- `Containerfile`: Non-root (`10001:10001`) container definition

## Database Configuration Contract

`cabinet-api` accepts either:

1. `DATABASE_URL` (full PostgreSQL connection URI), or
2. Discrete PostgreSQL variables (`PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`), matching the `database`, `username`, and `password` keys in `ai-platform-postgres-app-credentials`.

Set `REQUIRE_DB=true` (the default) in production so `/readyz` fails closed (`503 Service Unavailable`) whenever database credentials are missing or PostgreSQL is unreachable. Set `REQUIRE_DB=false` only for local/stateless development without a database.
