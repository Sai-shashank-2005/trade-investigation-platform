"""Exhaustive API edge-case, auth expiry, error handling, and failure-mode tests."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from tests.conftest import login_token


def test_expired_token_and_http_method_edge_cases(test_client: TestClient) -> None:
    settings = get_settings()
    expired_payload = {
        "sub": "1",
        "username": "admin",
        "role": "admin",
        "iat": int((datetime.now(UTC) - timedelta(hours=2)).timestamp()),
        "exp": int((datetime.now(UTC) - timedelta(hours=1)).timestamp()),
    }
    expired_token = jwt.encode(
        expired_payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm
    )
    assert (
        test_client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {expired_token}"}
        ).status_code
        == 401
    )

    # Unsupported HTTP methods
    assert test_client.delete("/health").status_code == 405
    assert test_client.put("/api/v1/live-trades", json={}).status_code == 405

    # Invalid content type on live-trades
    tok = login_token(test_client, "analyst", settings.bootstrap_analyst_password)
    hdr = {"Authorization": f"Bearer {tok}"}
    bad_ct = test_client.post(
        "/api/v1/live-trades",
        content=b"external_trade_id=1",
        headers={**hdr, "Content-Type": "text/plain"},
    )
    assert bad_ct.status_code == 422


def test_failed_live_trade_does_not_partially_persist(test_client: TestClient) -> None:
    settings = get_settings()
    tok = login_token(test_client, "analyst", settings.bootstrap_analyst_password)
    hdr = {"Authorization": f"Bearer {tok}"}

    bad = test_client.post(
        "/api/v1/live-trades",
        json={
            "external_trade_id": "ROLLBACK-1",
            "account_id": "ACC-1",
            "symbol": "AAPL",
            "side": "BUY",
            "quantity": 10,
            "price": 225,
            "trade_timestamp": "2026-06-01T15:00:00Z",
            "counterparty_risk": 1.5,  # out of [0, 1] bounds
        },
        headers=hdr,
    )
    assert bad.status_code == 422

    res = test_client.get("/api/v1/transactions?search=ROLLBACK-1", headers=hdr)
    assert res.status_code == 200
    assert res.json()["total"] == 0


def test_missing_model_artifact_fails_safely_without_stacktrace(
    test_client: TestClient, monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    settings = get_settings()
    tok = login_token(test_client, "analyst", settings.bootstrap_analyst_password)
    hdr = {"Authorization": f"Bearer {tok}"}

    # Simulate missing model artifacts at runtime without re-running startup lifespan
    test_client.app.state.analysis_service = None  # type: ignore[union-attr]
    monkeypatch.setattr(settings, "model_artifacts_dir", str(tmp_path / "missing_artifacts"))

    client_no_raise = TestClient(test_client.app, raise_server_exceptions=False)
    resp = client_no_raise.post(
        "/api/v1/live-trades",
        json={
            "external_trade_id": "NO-MODEL-1",
            "account_id": "ACC-1",
            "symbol": "AAPL",
            "side": "BUY",
            "quantity": 10,
            "price": 225,
            "trade_timestamp": "2026-06-01T15:00:00Z",
        },
        headers=hdr,
    )
    assert resp.status_code == 500
    assert resp.json() == {"detail": "Internal server error"}
    assert "Traceback" not in resp.text
