"""Concurrent live trade ingestion tests verifying SQLite WAL safety."""

from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from app.core.config import get_settings
from tests.conftest import login_token


def test_concurrent_live_trade_ingestion(test_client: TestClient) -> None:
    settings = get_settings()
    tok = login_token(test_client, "analyst", settings.bootstrap_analyst_password)
    hdr = {"Authorization": f"Bearer {tok}"}

    def submit(idx: int) -> int:
        resp = test_client.post(
            "/api/v1/live-trades",
            json={
                "external_trade_id": f"CONC-{idx:03d}",
                "account_id": f"ACC-{100 + idx}",
                "symbol": "MSFT",
                "asset_class": "EQUITY",
                "side": "BUY" if idx % 2 == 0 else "SELL",
                "quantity": 25.0 + idx,
                "price": 430.0,
                "reference_price": 429.5,
                "jurisdiction": "US",
                "trade_timestamp": "2026-05-02T14:30:00Z",
                "velocity_1h": 3,
                "order_to_trade_ratio": 1.5,
                "counterparty_risk": 0.15,
                "self_trade_ratio": 0.0,
            },
            headers=hdr,
        )
        return resp.status_code

    with ThreadPoolExecutor(max_workers=16) as pool:
        statuses = list(pool.map(submit, range(32)))

    assert all(code == 201 for code in statuses), statuses

    list_resp = test_client.get("/api/v1/transactions", headers=hdr)
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 32
