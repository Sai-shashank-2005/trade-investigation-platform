"""Security, RBAC, password hashing, CSV injection, and header tests."""

import time as time_mod

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.rate_limit import login_rate_limiter
from app.core.security import hash_password, sanitize_csv_cell, verify_password
from tests.conftest import login_token


def test_production_mode_rejects_default_secrets() -> None:
    with pytest.raises(ValueError, match="JWT_SECRET_KEY"):
        Settings(app_env="production", seed_default_users=False)

    with pytest.raises(ValueError, match="default bootstrap passwords"):
        Settings(
            app_env="production",
            jwt_secret_key="a-very-strong-random-production-key-at-least-32-chars",
            seed_default_users=True,
        )

    ok_prod = Settings(
        app_env="production",
        jwt_secret_key="a-very-strong-random-production-key-at-least-32-chars",
        seed_default_users=False,
    )
    assert ok_prod.app_env == "production"


def test_oversized_csv_upload_rejected_413(
    test_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "max_csv_upload_bytes", 128)
    tok = login_token(test_client, "analyst", settings.bootstrap_analyst_password)
    hdr = {"Authorization": f"Bearer {tok}"}

    big_payload = b"external_trade_id,account_id,symbol,side,quantity,price,trade_timestamp\n" + (
        b"A,B,C,BUY,1,1,2026-01-01T00:00:00Z\n" * 10
    )
    resp = test_client.post(
        "/api/v1/transactions/upload",
        files={"file": ("big.csv", big_payload, "text/csv")},
        headers=hdr,
    )
    assert resp.status_code == 413


def test_password_hashing_and_verification() -> None:
    hashed = hash_password("StrongPass!2026")
    assert hashed.startswith("pbkdf2_sha256$")
    assert verify_password("StrongPass!2026", hashed) is True
    assert verify_password("WrongPass!2026", hashed) is False


def test_csv_formula_injection_neutralization() -> None:
    assert sanitize_csv_cell("=CMD|'/C calc'!A0") == "'=CMD|'/C calc'!A0"
    assert sanitize_csv_cell("+SUM(A1:A2)") == "'+SUM(A1:A2)"
    assert sanitize_csv_cell("-2+3") == "'-2+3"
    assert sanitize_csv_cell("@SUM(1,2)") == "'@SUM(1,2)"
    assert sanitize_csv_cell("\n=CMD|'/C calc'!A0") == "'\n=CMD|'/C calc'!A0"
    assert sanitize_csv_cell(" \n=1+1") == "' \n=1+1"
    assert sanitize_csv_cell("AAPL") == "AAPL"


def test_rbac_enforcement_and_auth_failures(test_client: TestClient) -> None:
    settings = get_settings()

    # Unauthenticated blocked
    assert test_client.get("/api/v1/transactions").status_code == 401
    assert test_client.post("/api/v1/live-trades", json={}).status_code == 401

    # Invalid token blocked
    bad_headers = {"Authorization": "Bearer invalid.jwt.token"}
    assert test_client.get("/api/v1/auth/me", headers=bad_headers).status_code == 401

    # Viewer role is read-only
    viewer_tok = login_token(test_client, "viewer", settings.bootstrap_viewer_password)
    viewer_hdr = {"Authorization": f"Bearer {viewer_tok}"}
    assert test_client.get("/api/v1/transactions", headers=viewer_hdr).status_code == 200
    assert test_client.get("/api/v1/audit-logs", headers=viewer_hdr).status_code == 403
    assert test_client.post("/api/v1/auth/users", json={}, headers=viewer_hdr).status_code == 403
    assert (
        test_client.post(
            "/api/v1/live-trades",
            json={
                "external_trade_id": "RBAC-1",
                "account_id": "ACC-1",
                "symbol": "AAPL",
                "side": "BUY",
                "quantity": 10,
                "price": 225,
                "trade_timestamp": "2026-04-01T14:00:00Z",
            },
            headers=viewer_hdr,
        ).status_code
        == 403
    )

    # Analyst cannot create users, Admin can
    analyst_tok = login_token(test_client, "analyst", settings.bootstrap_analyst_password)
    analyst_hdr = {"Authorization": f"Bearer {analyst_tok}"}
    assert test_client.get("/api/v1/audit-logs", headers=analyst_hdr).status_code == 200
    assert (
        test_client.post(
            "/api/v1/auth/users",
            json={
                "username": "new_user",
                "email": "new@sentinel.local",
                "password": "Password!123",
                "role": "viewer",
            },
            headers=analyst_hdr,
        ).status_code
        == 403
    )

    admin_tok = login_token(test_client, "admin", settings.bootstrap_admin_password)
    admin_hdr = {"Authorization": f"Bearer {admin_tok}"}
    created = test_client.post(
        "/api/v1/auth/users",
        json={
            "username": "new_viewer",
            "email": "newviewer@sentinel.local",
            "password": "Password!123",
            "role": "viewer",
        },
        headers=admin_hdr,
    )
    assert created.status_code == 201
    assert created.json()["role"] == "viewer"


def test_security_headers_and_export_sanitization(test_client: TestClient) -> None:
    settings = get_settings()
    analyst_tok = login_token(test_client, "analyst", settings.bootstrap_analyst_password)
    hdr = {"Authorization": f"Bearer {analyst_tok}"}

    resp = test_client.post(
        "/api/v1/live-trades",
        json={
            "external_trade_id": "=EVIL_PAYLOAD",
            "account_id": "ACC-99",
            "symbol": "AAPL",
            "side": "BUY",
            "quantity": 10,
            "price": 225.0,
            "trade_timestamp": "2026-04-01T15:00:00Z",
        },
        headers=hdr,
    )
    assert resp.status_code == 201
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"

    export_resp = test_client.get("/api/v1/transactions/export", headers=hdr)
    assert export_resp.status_code == 200
    assert "'=EVIL_PAYLOAD" in export_resp.text


def test_login_rate_limiting_per_ip_and_username_with_recovery(
    test_client: TestClient, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "login_rate_limit_enabled", True)
    monkeypatch.setattr(settings, "login_rate_limit_window_seconds", 60)
    monkeypatch.setattr(settings, "login_rate_limit_username_max_attempts", 3)
    monkeypatch.setattr(settings, "login_rate_limit_ip_max_attempts", 5)
    monkeypatch.setattr(settings, "trust_proxy_headers", True)

    secret_probe = "SecretProbePassword!999"

    # 1. Per-username throttling applies identically to known and unknown usernames (no enumeration)
    for target_user in ("analyst", "nonexistent_probe_user"):
        ip = "198.51.100.10" if target_user == "analyst" else "198.51.100.11"
        statuses = []
        for _ in range(3):
            r = test_client.post(
                "/api/v1/auth/login",
                json={"username": target_user, "password": secret_probe},
                headers={"X-Forwarded-For": ip},
            )
            statuses.append(r.status_code)
        assert statuses == [401, 401, 401]

        throttled = test_client.post(
            "/api/v1/auth/login",
            json={"username": target_user, "password": secret_probe},
            headers={"X-Forwarded-For": "203.0.113.55"},  # different IP, same username!
        )
        assert throttled.status_code == 429
        assert int(throttled.headers["Retry-After"]) >= 1
        assert throttled.json()["detail"] == "Too many authentication attempts. Please retry later."

    # 2. Per-IP throttling blocks spraying across distinct usernames
    spray_ip = "198.51.100.99"
    for i in range(5):
        resp = test_client.post(
            "/api/v1/auth/login",
            json={"username": f"spray_user_{i}", "password": secret_probe},
            headers={"X-Forwarded-For": spray_ip},
        )
        assert resp.status_code == 401

    ip_throttled = test_client.post(
        "/api/v1/auth/login",
        json={"username": "viewer", "password": settings.bootstrap_viewer_password},
        headers={"X-Forwarded-For": spray_ip},
    )
    assert ip_throttled.status_code == 429
    assert int(ip_throttled.headers["Retry-After"]) >= 1

    # 3. Spoofed X-Forwarded-For must be ignored when trust_proxy_headers is False
    monkeypatch.setattr(settings, "trust_proxy_headers", False)
    r_direct = test_client.post(
        "/api/v1/auth/login",
        json={"username": "viewer", "password": settings.bootstrap_viewer_password},
        headers={"X-Forwarded-For": spray_ip},
    )
    assert r_direct.status_code == 200

    # 4. Recovery after rate-limit window elapses
    base_now = time_mod.monotonic()
    monkeypatch.setattr(settings, "login_rate_limit_window_seconds", 2)
    login_rate_limiter.reset()
    monkeypatch.setattr("app.core.rate_limit.time.monotonic", lambda: base_now)
    for _ in range(3):
        assert (
            test_client.post(
                "/api/v1/auth/login",
                json={"username": "admin", "password": secret_probe},
            ).status_code
            == 401
        )
    assert (
        test_client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": settings.bootstrap_admin_password},
        ).status_code
        == 429
    )
    monkeypatch.setattr("app.core.rate_limit.time.monotonic", lambda: base_now + 3.0)
    recovered = test_client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": settings.bootstrap_admin_password},
    )
    assert recovered.status_code == 200
    token = recovered.json()["access_token"]

    # 5. Neither plaintext password nor JWT token is emitted in application logs
    assert secret_probe not in caplog.text
    assert settings.bootstrap_admin_password not in caplog.text
    assert token not in caplog.text
