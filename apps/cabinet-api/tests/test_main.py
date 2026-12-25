import pytest
from app.main import create_app
from fastapi.testclient import TestClient


def _clear_db_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in ("DATABASE_URL", "PGHOST", "PGPORT", "PGDATABASE", "PGUSER", "PGPASSWORD", "REQUIRE_DB"):
        monkeypatch.delenv(var, raising=False)


def test_root_endpoint() -> None:
    client = TestClient(create_app())
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"service": "cabinet-api", "status": "ok"}


def test_healthz_endpoint() -> None:
    client = TestClient(create_app())
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_livez_endpoint() -> None:
    client = TestClient(create_app())
    response = client.get("/livez")
    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


def test_version_endpoint() -> None:
    client = TestClient(create_app())
    response = client.get("/version")
    assert response.status_code == 200
    body = response.json()
    assert body["version"] == "0.1.0"
    assert "stage" in body


def test_readyz_require_db_true_without_config_returns_503(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_db_env(monkeypatch)
    monkeypatch.setenv("REQUIRE_DB", "true")
    client = TestClient(create_app())
    response = client.get("/readyz")
    assert response.status_code == 503
    assert response.json() == {"status": "not_ready", "db": "unconfigured"}


def test_readyz_default_fail_closed_without_config_returns_503(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_db_env(monkeypatch)
    client = TestClient(create_app())
    response = client.get("/readyz")
    assert response.status_code == 503
    assert response.json() == {"status": "not_ready", "db": "unconfigured"}


def test_readyz_require_db_false_without_config_returns_200(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_db_env(monkeypatch)
    monkeypatch.setenv("REQUIRE_DB", "false")
    client = TestClient(create_app())
    response = client.get("/readyz")
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "db": "unconfigured"}


def test_readyz_healthy_db_via_database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_db_env(monkeypatch)
    monkeypatch.setenv("REQUIRE_DB", "true")
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@localhost:5432/app")
    called_with: list[str] = []

    def fake_probe(url: str) -> None:
        called_with.append(url)

    client = TestClient(create_app(db_probe=fake_probe))
    response = client.get("/readyz")
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "db": "ok"}
    assert called_with == ["postgresql://user:pass@localhost:5432/app"]


def test_readyz_healthy_db_via_discrete_pg_env(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_db_env(monkeypatch)
    monkeypatch.setenv("REQUIRE_DB", "true")
    monkeypatch.setenv("PGHOST", "ai-platform-postgres-rw.ai-platform.svc.cluster.local")
    monkeypatch.setenv("PGPORT", "5432")
    monkeypatch.setenv("PGDATABASE", "ai_platform")
    monkeypatch.setenv("PGUSER", "ai_platform")
    monkeypatch.setenv("PGPASSWORD", "s3cr3t/p@ss")
    called_with: list[str] = []

    def fake_probe(url: str) -> None:
        called_with.append(url)

    client = TestClient(create_app(db_probe=fake_probe))
    response = client.get("/readyz")
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "db": "ok"}
    assert called_with == [
        "postgresql://ai_platform:s3cr3t%2Fp%40ss@ai-platform-postgres-rw.ai-platform.svc.cluster.local:5432/ai_platform"
    ]


def test_readyz_failing_db_sanitizes_response(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_db_env(monkeypatch)
    monkeypatch.setenv("REQUIRE_DB", "true")
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:secretpw@db-internal.local:5432/app")

    def failing_probe(_url: str) -> None:
        raise RuntimeError(
            "psycopg.OperationalError: connection to server at db-internal.local (10.0.0.5), "
            "port 5432 failed: password authentication failed for user secretpw"
        )

    client = TestClient(create_app(db_probe=failing_probe))
    response = client.get("/readyz")
    assert response.status_code == 503
    assert response.json() == {"status": "not_ready", "db": "unavailable"}
    raw_body = response.text
    for sensitive in ("psycopg", "db-internal.local", "10.0.0.5", "secretpw", "detail"):
        assert sensitive not in raw_body
