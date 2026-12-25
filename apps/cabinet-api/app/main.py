import logging
import os
from collections.abc import Callable
from urllib.parse import quote_plus

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

logger = logging.getLogger(__name__)

_FALSE_VALUES = {"0", "false", "no", "off"}


class StatusResponse(BaseModel):
    service: str
    status: str


class VersionResponse(BaseModel):
    version: str
    stage: str


def is_db_required() -> bool:
    """Return True unless REQUIRE_DB is explicitly disabled (fail-closed default)."""
    raw = os.getenv("REQUIRE_DB", "true").strip().lower()
    return raw not in _FALSE_VALUES


def resolve_database_url() -> str | None:
    """Resolve PostgreSQL connection URI from DATABASE_URL or discrete PG* env vars."""
    direct_url = os.getenv("DATABASE_URL", "").strip()
    if direct_url:
        return direct_url

    host = os.getenv("PGHOST", "").strip()
    database = os.getenv("PGDATABASE", "").strip()
    user = os.getenv("PGUSER", "").strip()
    password = os.getenv("PGPASSWORD", "").strip()
    port = os.getenv("PGPORT", "5432").strip() or "5432"

    if host and database and user and password:
        return (
            f"postgresql://{quote_plus(user)}:{quote_plus(password)}"
            f"@{host}:{port}/{quote_plus(database)}"
        )

    return None


def default_postgres_probe(database_url: str) -> None:
    """Execute a lightweight SELECT 1 probe against PostgreSQL."""
    try:
        import psycopg  # type: ignore[import-not-found]

        with psycopg.connect(database_url, connect_timeout=3) as conn, conn.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()
        return
    except ImportError:
        pass

    import psycopg2  # type: ignore[import-not-found]

    conn = psycopg2.connect(database_url, connect_timeout=3)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()
    finally:
        conn.close()


def create_app(
    db_probe: Callable[[str], None] | None = None,
) -> FastAPI:
    app = FastAPI(title="AI Platform Cabinet API", version="0.1.0")
    app.state.db_probe = db_probe or default_postgres_probe

    @app.get("/", response_model=StatusResponse)
    async def get_root() -> dict[str, str]:
        return {"service": "cabinet-api", "status": "ok"}

    @app.get("/healthz")
    async def get_healthz() -> dict[str, str]:
        return {"status": "healthy"}

    @app.get("/livez")
    async def get_livez() -> dict[str, str]:
        return {"status": "alive"}

    @app.get("/version", response_model=VersionResponse)
    async def get_version() -> dict[str, str]:
        return {"version": "0.1.0", "stage": "v0.1.0-gitops-blueprint"}

    @app.get("/readyz")
    async def get_readyz(request: Request) -> JSONResponse:
        database_url = resolve_database_url()
        if not database_url:
            if is_db_required():
                logger.warning("Readiness check failed: database configuration is missing while REQUIRE_DB=true")
                return JSONResponse(
                    status_code=503,
                    content={"status": "not_ready", "db": "unconfigured"},
                )
            return JSONResponse(
                status_code=200,
                content={"status": "ready", "db": "unconfigured"},
            )

        probe: Callable[[str], None] = request.app.state.db_probe
        try:
            probe(database_url)
        except Exception:
            logger.exception("PostgreSQL readiness probe failed")
            return JSONResponse(
                status_code=503,
                content={"status": "not_ready", "db": "unavailable"},
            )

        return JSONResponse(
            status_code=200,
            content={"status": "ready", "db": "ok"},
        )

    return app


app = create_app()
