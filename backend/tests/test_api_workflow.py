"""End-to-end backend API workflow, unified ingestion, validation, and investigation tests."""

from fastapi.testclient import TestClient

from app.core.config import get_settings
from tests.conftest import login_token


def test_live_and_csv_unified_ingestion_consistency_and_investigations(
    test_client: TestClient,
) -> None:
    settings = get_settings()
    tok = login_token(test_client, "analyst", settings.bootstrap_analyst_password)
    hdr = {"Authorization": f"Bearer {tok}"}

    # 1. Live trade ingestion (normal)
    live_normal = {
        "external_trade_id": "LIVE-NORM-001",
        "account_id": "ACC-101",
        "symbol": "AAPL",
        "asset_class": "EQUITY",
        "side": "BUY",
        "quantity": 40.0,
        "price": 225.0,
        "reference_price": 224.9,
        "jurisdiction": "US",
        "trade_timestamp": "2026-05-01T15:00:00Z",
        "velocity_1h": 2,
        "order_to_trade_ratio": 1.3,
        "counterparty_risk": 0.12,
        "self_trade_ratio": 0.0,
    }
    r1 = test_client.post("/api/v1/live-trades", json=live_normal, headers=hdr)
    assert r1.status_code == 201, r1.text
    t1 = r1.json()
    assert t1["source"] == "live"
    assert t1["is_anomaly"] is False
    initial_ml_score = t1["ml_score"]
    initial_hybrid_score = t1["hybrid_score"]

    # Duplicate live trade rejected cleanly with 409
    r_dup = test_client.post("/api/v1/live-trades", json=live_normal, headers=hdr)
    assert r_dup.status_code == 409

    # 2. CSV batch: matching normal row, anomalous row, duplicate ID, and malformed row
    csv_body = (
        "external_trade_id,account_id,symbol,asset_class,side,quantity,price,reference_price,"
        "jurisdiction,trade_timestamp,velocity_1h,order_to_trade_ratio,"
        "counterparty_risk,self_trade_ratio\n"
        "CSV-NORM-001,ACC-101,AAPL,EQUITY,BUY,40.0,225.0,224.9,US,"
        "2026-05-01T15:00:00Z,2,1.3,0.12,0.0\n"
        "CSV-ANOM-002,ACC-777,NVDA,EQUITY,SELL,9500.0,162.0,140.0,CAY,"
        "2026-05-01T02:10:00Z,32,26.0,0.91,0.72\n"
        "LIVE-NORM-001,ACC-101,AAPL,EQUITY,BUY,40.0,225.0,224.9,US,"
        "2026-05-01T15:00:00Z,2,1.3,0.12,0.0\n"
        "CSV-BAD-003,ACC-999,MSFT,EQUITY,BUY,-5.0,420.0,420.0,US,"
        "2026-05-01T15:00:00Z,1,1.0,0.1,0.0\n"
    )
    r_csv = test_client.post(
        "/api/v1/transactions/upload",
        files={"file": ("batch.csv", csv_body.encode("utf-8"), "text/csv")},
        headers=hdr,
    )
    assert r_csv.status_code == 201, r_csv.text
    csv_data = r_csv.json()
    assert csv_data["total_rows"] == 4
    assert csv_data["inserted_count"] == 2
    assert csv_data["skipped_duplicates"] == 1
    assert csv_data["failed_count"] == 1
    assert csv_data["anomaly_count"] == 1

    # Identical trade scored via CSV matches live score identically
    csv_norm = next(x for x in csv_data["results"] if x["external_trade_id"] == "CSV-NORM-001")
    assert csv_norm["ml_score"] == initial_ml_score
    assert csv_norm["hybrid_score"] == initial_hybrid_score

    # Verify original transaction was NOT rescored when new batch arrived
    r1_again = test_client.get(f"/api/v1/transactions/{t1['id']}", headers=hdr)
    assert r1_again.status_code == 200
    assert r1_again.json()["hybrid_score"] == initial_hybrid_score

    # 3. Create & update investigation on anomalous trade
    csv_anom = next(x for x in csv_data["results"] if x["external_trade_id"] == "CSV-ANOM-002")
    assert csv_anom["is_anomaly"] is True
    assert csv_anom["risk_level"] in {"HIGH", "CRITICAL"}

    inv_resp = test_client.post(
        "/api/v1/investigations",
        json={
            "transaction_id": csv_anom["id"],
            "priority": "critical",
            "title": "Suspected wash + spoofing burst on NVDA",
            "notes": "Escalated from automated surveillance",
        },
        headers=hdr,
    )
    assert inv_resp.status_code == 201, inv_resp.text
    inv = inv_resp.json()
    assert inv["status"] == "open"

    upd_resp = test_client.patch(
        f"/api/v1/investigations/{inv['id']}",
        json={"status": "in_review", "notes": "Reviewing counterparty CAY links"},
        headers=hdr,
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["status"] == "in_review"

    # 4. Overview analytics & audit trail
    ov_resp = test_client.get("/api/v1/analytics/overview", headers=hdr)
    assert ov_resp.status_code == 200
    ov = ov_resp.json()
    assert ov["total_transactions"] == 3
    assert ov["anomaly_count"] == 1
    assert ov["open_investigations"] == 1

    logs_resp = test_client.get("/api/v1/audit-logs", headers=hdr)
    assert logs_resp.status_code == 200
    actions = {item["action"] for item in logs_resp.json()}
    assert {
        "USER_LOGIN",
        "LIVE_TRADE_INGESTED",
        "CSV_BATCH_UPLOADED",
        "INVESTIGATION_CREATED",
        "INVESTIGATION_UPDATED",
    }.issubset(actions)


def test_validation_rejects_bad_csv_and_non_finite_values(test_client: TestClient) -> None:
    settings = get_settings()
    tok = login_token(test_client, "analyst", settings.bootstrap_analyst_password)
    hdr = {"Authorization": f"Bearer {tok}"}

    bad_live = test_client.post(
        "/api/v1/live-trades",
        json={
            "external_trade_id": "BAD-1",
            "account_id": "ACC-1",
            "symbol": "AAPL",
            "side": "BUY",
            "quantity": -10,
            "price": 200,
            "trade_timestamp": "2026-05-01T15:00:00Z",
        },
        headers=hdr,
    )
    assert bad_live.status_code == 422

    bad_ext = test_client.post(
        "/api/v1/transactions/upload",
        files={"file": ("payload.txt", b"hello", "text/plain")},
        headers=hdr,
    )
    assert bad_ext.status_code == 400

    missing_cols = test_client.post(
        "/api/v1/transactions/upload",
        files={"file": ("bad.csv", b"external_trade_id,symbol\nT1,AAPL\n", "text/csv")},
        headers=hdr,
    )
    assert missing_cols.status_code == 400

    unknown_header_csv = (
        "external_trade_id,account_id,symbol,side,quantity,price,trade_timestamp,extra_col\n"
        "CSV-UNK-1,ACC-1,AAPL,BUY,10,225,2026-05-01T15:00:00Z,\n"
    )
    unknown_hdr_resp = test_client.post(
        "/api/v1/transactions/upload",
        files={"file": ("unknown_col.csv", unknown_header_csv.encode("utf-8"), "text/csv")},
        headers=hdr,
    )
    assert unknown_hdr_resp.status_code == 400
    assert "unsupported columns" in unknown_hdr_resp.json()["detail"].lower()

    # Extra unmapped CSV columns must be rejected as row errors, not silently dropped
    extra_cols_csv = (
        "external_trade_id,account_id,symbol,side,quantity,price,trade_timestamp\n"
        "CSV-EXTRA-1,ACC-1,AAPL,BUY,10,225,2026-05-01T15:00:00Z,EXTRA_UNEXPECTED\n"
    )
    extra_resp = test_client.post(
        "/api/v1/transactions/upload",
        files={"file": ("extra.csv", extra_cols_csv.encode("utf-8"), "text/csv")},
        headers=hdr,
    )
    assert extra_resp.status_code == 201
    assert extra_resp.json()["inserted_count"] == 0
    assert extra_resp.json()["failed_count"] == 1
    assert "extra unexpected columns" in extra_resp.json()["errors"][0]["reason"].lower()

    # Non-finite or absurd notional rejected
    bad_notional = test_client.post(
        "/api/v1/live-trades",
        json={
            "external_trade_id": "BAD-NOTIONAL",
            "account_id": "ACC-1",
            "symbol": "AAPL",
            "side": "BUY",
            "quantity": 1e10,
            "price": 1e8,
            "trade_timestamp": "2026-05-01T15:00:00Z",
        },
        headers=hdr,
    )
    assert bad_notional.status_code == 422
