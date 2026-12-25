import os
from collections.abc import Callable

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel


class StatusResponse(BaseModel):
    service: str
    status: str


class VersionResponse(BaseModel):
    version: str
    stage: str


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
    app = FastAPI(title="Platform Cabinet API", version="0.1.0")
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
        database_url = os.getenv("DATABASE_URL", "").strip()
        if not database_url:
            return JSONResponse(
                status_code=200,
                content={"status": "ready", "db": "unconfigured"},
            )

        probe: Callable[[str], None] = request.app.state.db_probe
        try:
            probe(database_url)
        except Exception as exc:  # noqa: BLE001
            return JSONResponse(
                status_code=503,
                content={"status": "not_ready", "db": "error", "detail": str(exc)},
            )

        return JSONResponse(
            status_code=200,
            content={"status": "ready", "db": "ok"},
        )

    return app


app = create_app()
