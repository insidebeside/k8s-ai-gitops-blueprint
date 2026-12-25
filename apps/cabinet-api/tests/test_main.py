import pytest
from app.main import create_app
from fastapi.testclient import TestClient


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


def test_readyz_unconfigured_db(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    client = TestClient(create_app())
    response = client.get("/readyz")
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "db": "unconfigured"}


def test_readyz_healthy_db(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@localhost:5432/app")
    called_with: list[str] = []

    def fake_probe(url: str) -> None:
        called_with.append(url)

    client = TestClient(create_app(db_probe=fake_probe))
    response = client.get("/readyz")
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "db": "ok"}
    assert called_with == ["postgresql://user:pass@localhost:5432/app"]


def test_readyz_failing_db(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@localhost:5432/app")

    def failing_probe(_url: str) -> None:
        raise RuntimeError("connection refused")

    client = TestClient(create_app(db_probe=failing_probe))
    response = client.get("/readyz")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "not_ready"
    assert body["db"] == "error"
    assert "connection refused" in body["detail"]
