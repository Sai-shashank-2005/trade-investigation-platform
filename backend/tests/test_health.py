"""Health endpoint and settings smoke tests."""

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import app


def test_health_returns_ok() -> None:
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["service"] == "Trade Sentinel AI"


def test_cors_origins_parsing() -> None:
    s1 = Settings(cors_origins="http://localhost:6666, http://127.0.0.1:6666")
    assert s1.cors_origin_list == ["http://localhost:6666", "http://127.0.0.1:6666"]
    s2 = Settings(cors_origins='["http://localhost:6666"]')
    assert s2.cors_origin_list == ["http://localhost:6666"]
