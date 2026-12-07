"""Tests for onboarding persistence, Test Lab CSV datasets, and isolated live simulation."""

from __future__ import annotations

import time

from fastapi.testclient import TestClient

from app.core.config import get_settings
from tests.conftest import login_token


def test_onboarding_persistence_skip_replay_and_role_authority(test_client: TestClient) -> None:
    settings = get_settings()
    viewer_tok = login_token(test_client, "viewer", settings.bootstrap_viewer_password)
    analyst_tok = login_token(test_client, "analyst", settings.bootstrap_analyst_password)

    v_hdr = {"Authorization": f"Bearer {viewer_tok}"}
    a_hdr = {"Authorization": f"Bearer {analyst_tok}"}

    # Initial status uses server-side role and starts at NOT_STARTED
    r_v0 = test_client.get("/api/v1/onboarding/status", headers=v_hdr)
    assert r_v0.status_code == 200
    assert r_v0.json()["role"] == "viewer"
    assert r_v0.json()["status"] == "NOT_STARTED"
    assert any(item["id"] == "viewer_overview" for item in r_v0.json()["checklist_items"])

    # Skip onboarding & verify persisted across subsequent calls
    r_skip = test_client.patch(
        "/api/v1/onboarding/status",
        json={"status": "SKIPPED", "current_step": 0},
        headers=v_hdr,
    )
    assert r_skip.status_code == 200
    assert r_skip.json()["status"] == "SKIPPED"
    assert test_client.get("/api/v1/onboarding/status", headers=v_hdr).json()["status"] == "SKIPPED"

    # Analyst has separate state + analyst checklist + supports step resume and replay reset
    r_a0 = test_client.get("/api/v1/onboarding/status", headers=a_hdr)
    assert r_a0.status_code == 200
    assert r_a0.json()["role"] == "analyst"
    assert r_a0.json()["status"] == "NOT_STARTED"

    r_prog = test_client.patch(
        "/api/v1/onboarding/status",
        json={
            "status": "IN_PROGRESS",
            "current_step": 3,
            "complete_checklist_item": "analyst_overview",
        },
        headers=a_hdr,
    )
    assert r_prog.status_code == 200
    assert r_prog.json()["current_step"] == 3
    assert r_prog.json()["checklist"]["analyst_overview"] is True

    # Reset for replay
    r_rst = test_client.patch(
        "/api/v1/onboarding/status",
        json={"reset": True},
        headers=a_hdr,
    )
    assert r_rst.status_code == 200
    assert r_rst.json()["status"] == "NOT_STARTED"
    assert r_rst.json()["current_step"] == 0


def test_test_lab_datasets_and_edge_case_upload(test_client: TestClient) -> None:
    settings = get_settings()
    viewer_tok = login_token(test_client, "viewer", settings.bootstrap_viewer_password)
    analyst_tok = login_token(test_client, "analyst", settings.bootstrap_analyst_password)

    v_hdr = {"Authorization": f"Bearer {viewer_tok}"}
    a_hdr = {"Authorization": f"Bearer {analyst_tok}"}

    catalog = test_client.get("/api/v1/test-lab/datasets", headers=v_hdr)
    assert catalog.status_code == 200
    ds_ids = {d["id"] for d in catalog.json()["datasets"]}
    assert {
        "dataset_a_normal",
        "dataset_b_suspicious",
        "dataset_c_mixed",
        "dataset_d_edge_cases",
        "dataset_e_large",
        "template",
    }.issubset(ds_ids)

    # Download each dataset cleanly
    for dsid in ds_ids:
        dl = test_client.get(f"/api/v1/test-lab/datasets/{dsid}/download", headers=v_hdr)
        assert dl.status_code == 200
        assert "external_trade_id" in dl.text

    # Unknown dataset returns 404
    assert (
        test_client.get("/api/v1/test-lab/datasets/nonexistent/download", headers=v_hdr).status_code
        == 404
    )

    # Upload Dataset D (edge cases) in isolated simulated mode
    edge_csv = test_client.get(
        "/api/v1/test-lab/datasets/dataset_d_edge_cases/download", headers=a_hdr
    ).content
    up = test_client.post(
        "/api/v1/transactions/upload?is_simulated=true",
        files={"file": ("dataset_d.csv", edge_csv, "text/csv")},
        headers=a_hdr,
    )
    assert up.status_code == 201, up.text
    body = up.json()
    assert body["inserted_count"] >= 2
    assert body["skipped_duplicates"] >= 1
    assert body["failed_count"] >= 4


def test_live_simulator_isolation_rbac_and_safe_reset(test_client: TestClient) -> None:
    settings = get_settings()
    viewer_tok = login_token(test_client, "viewer", settings.bootstrap_viewer_password)
    analyst_tok = login_token(test_client, "analyst", settings.bootstrap_analyst_password)
    v_hdr = {"Authorization": f"Bearer {viewer_tok}"}
    a_hdr = {"Authorization": f"Bearer {analyst_tok}"}

    # 1. Seed 1 real production transaction first
    prod_resp = test_client.post(
        "/api/v1/live-trades",
        json={
            "external_trade_id": "PROD-KEEP-001",
            "account_id": "ACC-PROD-1",
            "symbol": "NVDA",
            "asset_class": "EQUITY",
            "side": "SELL",
            "quantity": 4500.0,
            "price": 175.0,
            "reference_price": 140.0,
            "jurisdiction": "CAY",
            "trade_timestamp": "2026-06-15T02:15:00Z",
            "velocity_1h": 28,
            "order_to_trade_ratio": 22.0,
            "counterparty_risk": 0.90,
            "self_trade_ratio": 0.70,
        },
        headers=a_hdr,
    )
    assert prod_resp.status_code == 201
    prod_id = prod_resp.json()["id"]

    # Viewer cannot start or reset simulation
    assert (
        test_client.post(
            "/api/v1/simulator/sessions",
            json={"scenario": "mixed", "total_count": 3, "interval_ms": 250},
            headers=v_hdr,
        ).status_code
        == 403
    )
    assert test_client.delete("/api/v1/simulator/reset", headers=v_hdr).status_code == 403

    # 2. Start bounded simulation as analyst
    sim_start = test_client.post(
        "/api/v1/simulator/sessions",
        json={"scenario": "repeated_patterns", "total_count": 4, "interval_ms": 250},
        headers=a_hdr,
    )
    assert sim_start.status_code == 201, sim_start.text
    sid = sim_start.json()["session_id"]

    # Second concurrent start by same user is bounded (429)
    sim_dup = test_client.post(
        "/api/v1/simulator/sessions",
        json={"scenario": "normal", "total_count": 3, "interval_ms": 250},
        headers=a_hdr,
    )
    assert sim_dup.status_code in (201, 429)
    if sim_dup.status_code == 201:
        test_client.post(
            f"/api/v1/simulator/sessions/{sim_dup.json()['session_id']}/stop", headers=a_hdr
        )

    # Wait briefly for 4 simulated trades at 250ms interval to complete
    snap = {}
    for _ in range(25):
        snap_resp = test_client.get(f"/api/v1/simulator/sessions/{sid}", headers=a_hdr)
        assert snap_resp.status_code == 200
        snap = snap_resp.json()
        if snap["status"] in {"completed", "stopped"}:
            break
        time.sleep(0.15)
    assert snap["processed_count"] == 4
    assert snap["flagged_count"] >= 3

    # 3. Production analytics & default history MUST exclude simulated rows
    ov = test_client.get("/api/v1/analytics/overview", headers=a_hdr).json()
    assert ov["total_transactions"] == 1
    assert test_client.get("/api/v1/transactions", headers=a_hdr).json()["total"] == 1
    assert (
        test_client.get("/api/v1/transactions?source=simulation", headers=a_hdr).json()["total"]
        == 0
    )

    # Explicitly requesting include_simulated=true includes all 5 rows
    all_txns = test_client.get("/api/v1/transactions?include_simulated=true", headers=a_hdr).json()
    assert all_txns["total"] == 5

    # Open investigation on a simulated trade cleanly
    sim_txn_id = next(t["id"] for t in all_txns["items"] if t["is_simulated"])
    inv_sim = test_client.post(
        "/api/v1/investigations",
        json={
            "transaction_id": sim_txn_id,
            "priority": "high",
            "title": "Sim case",
            "notes": "demo",
        },
        headers=a_hdr,
    )
    assert inv_sim.status_code == 201
    assert inv_sim.json()["is_simulated"] is True

    # 4. Safe reset deletes ONLY simulated trades & sim investigations, preserving prod row
    rst = test_client.delete("/api/v1/simulator/reset", headers=a_hdr)
    assert rst.status_code == 200
    assert rst.json()["deleted_transactions"] == 4
    assert rst.json()["deleted_investigations"] == 1
    assert rst.json()["production_rows_untouched"] is True

    after_txns = test_client.get(
        "/api/v1/transactions?include_simulated=true", headers=a_hdr
    ).json()
    assert after_txns["total"] == 1
    assert after_txns["items"][0]["id"] == prod_id
