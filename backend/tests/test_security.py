"""Security, RBAC, password hashing, CSV injection, and header tests."""

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.security import hash_password, sanitize_csv_cell, verify_password
from tests.conftest import login_token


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
