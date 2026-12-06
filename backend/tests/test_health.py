"""Health endpoint and settings smoke tests."""

from fastapi.testclient import TestClient

from app.core.config import Settings


def test_health_returns_ok(test_client: TestClient) -> None:
    resp = test_client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert body["model_loaded"] is True
    assert body["model_version"] == "iforest-v1.0.0"


def test_cors_origins_parsing() -> None:
    s1 = Settings(cors_origins="http://localhost:6680, http://127.0.0.1:6680")
    assert s1.cors_origin_list == ["http://localhost:6680", "http://127.0.0.1:6680"]
    s2 = Settings(cors_origins='["http://localhost:6680"]')
    assert s2.cors_origin_list == ["http://localhost:6680"]
