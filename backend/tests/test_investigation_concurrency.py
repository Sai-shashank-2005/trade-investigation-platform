"""Concurrent investigation creation, updates, and mixed trade ingestion under SQLite WAL."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from app.core.config import get_settings
from tests.conftest import login_token


def test_concurrent_investigation_create_update_and_trade_writes(test_client: TestClient) -> None:
    settings = get_settings()
    tok = login_token(test_client, "analyst", settings.bootstrap_analyst_password)
    hdr = {"Authorization": f"Bearer {tok}"}

    # Seed 8 transactions cleanly first
    txn_ids: list[int] = []
    for i in range(8):
        r = test_client.post(
            "/api/v1/live-trades",
            json={
                "external_trade_id": f"INV-CONC-TXN-{i}",
                "account_id": f"ACC-{i}",
                "symbol": "AAPL",
                "asset_class": "EQUITY",
                "side": "SELL",
                "quantity": 4500.0,
                "price": 265.0,
                "reference_price": 225.0,
                "jurisdiction": "CAY",
                "trade_timestamp": "2026-06-10T02:15:00Z",
                "velocity_1h": 24,
                "order_to_trade_ratio": 20.0,
                "counterparty_risk": 0.85,
                "self_trade_ratio": 0.60,
            },
            headers=hdr,
        )
        assert r.status_code == 201, r.text
        txn_ids.append(r.json()["id"])

    # Create 24 investigations concurrently while simultaneously ingesting 16 live trades
    def create_inv(idx: int) -> tuple[int, int | None]:
        resp = test_client.post(
            "/api/v1/investigations",
            json={
                "transaction_id": txn_ids[idx % len(txn_ids)],
                "priority": "high",
                "title": f"Concurrent alert case #{idx}",
                "notes": "Initial automated escalation check",
            },
            headers=hdr,
        )
        inv_id = resp.json()["id"] if resp.status_code == 201 else None
        return resp.status_code, inv_id

    def write_trade(idx: int) -> int:
        resp = test_client.post(
            "/api/v1/live-trades",
            json={
                "external_trade_id": f"INV-MIX-TXN-{idx}",
                "account_id": f"ACC-M{idx}",
                "symbol": "MSFT",
                "asset_class": "EQUITY",
                "side": "BUY",
                "quantity": 25.0,
                "price": 430.0,
                "reference_price": 429.5,
                "jurisdiction": "US",
                "trade_timestamp": "2026-06-10T15:00:00Z",
                "velocity_1h": 2,
                "order_to_trade_ratio": 1.3,
                "counterparty_risk": 0.12,
                "self_trade_ratio": 0.0,
            },
            headers=hdr,
        )
        return resp.status_code

    with ThreadPoolExecutor(max_workers=20) as pool:
        inv_futs = [pool.submit(create_inv, i) for i in range(24)]
        trd_futs = [pool.submit(write_trade, i) for i in range(16)]
        inv_results = [f.result() for f in inv_futs]
        trd_codes = [f.result() for f in trd_futs]

    assert all(code == 201 for code, _ in inv_results), inv_results
    assert all(code == 201 for code in trd_codes), trd_codes
    created_ids = [inv_id for _, inv_id in inv_results if inv_id is not None]
    assert len(created_ids) == 24

    # Concurrently update all 24 investigations to in_review / escalated
    def update_inv(inv_id: int) -> int:
        resp = test_client.patch(
            f"/api/v1/investigations/{inv_id}",
            json={
                "status": "in_review" if inv_id % 2 == 0 else "escalated",
                "notes": f"Concurrent review update for case {inv_id}",
            },
            headers=hdr,
        )
        return resp.status_code

    with ThreadPoolExecutor(max_workers=16) as pool:
        upd_codes = list(pool.map(update_inv, created_ids))

    assert all(code == 200 for code in upd_codes), upd_codes

    # Verify DB consistency
    list_inv = test_client.get("/api/v1/investigations?limit=100", headers=hdr)
    assert list_inv.status_code == 200
    assert len(list_inv.json()) == 24
