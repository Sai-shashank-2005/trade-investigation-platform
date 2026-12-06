"""Adversarial, malformed, and boundary CSV upload tests."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from app.core.config import get_settings
from tests.conftest import login_token

VALID_HEADER = (
    "external_trade_id,account_id,symbol,asset_class,side,quantity,price,"
    "reference_price,jurisdiction,trade_timestamp,velocity_1h,"
    "order_to_trade_ratio,counterparty_risk,self_trade_ratio\n"
)


def _upload(client: TestClient, token: str, filename: str, content: bytes):
    return client.post(
        "/api/v1/transactions/upload",
        files={"file": (filename, content, "text/csv")},
        headers={"Authorization": f"Bearer {token}"},
    )


def test_csv_invalid_structures_and_encodings(test_client: TestClient) -> None:
    settings = get_settings()
    tok = login_token(test_client, "analyst", settings.bootstrap_analyst_password)

    # Empty file
    assert _upload(test_client, tok, "empty.csv", b"").status_code == 400
    assert _upload(test_client, tok, "spaces.csv", b"   \n\t\n").status_code == 400

    # Invalid UTF-8
    assert _upload(test_client, tok, "bad_utf8.csv", b"\xff\xfe\x00\x01").status_code == 400

    # Header only
    r_hdr_only = _upload(test_client, tok, "hdr.csv", VALID_HEADER.encode("utf-8"))
    assert r_hdr_only.status_code == 201
    assert r_hdr_only.json()["total_rows"] == 0

    # Whitespace-padded header columns must align cleanly with row values
    padded_hdr = (
        b" external_trade_id , account_id , symbol , side , quantity , price , trade_timestamp \n"
        b"PAD-1,ACC-1,AAPL,BUY,10,225,2026-06-01T15:00:00Z\n"
    )
    r_padded = _upload(test_client, tok, "padded.csv", padded_hdr)
    assert r_padded.status_code == 201
    assert r_padded.json()["inserted_count"] == 1

    # Duplicate header column name
    dup_hdr = (
        b"external_trade_id,external_trade_id,account_id,symbol,side,quantity,price,trade_timestamp\n"
        b"T1,T2,ACC-1,AAPL,BUY,10,225,2026-06-01T15:00:00Z\n"
    )
    r_dup_hdr = _upload(test_client, tok, "dup_hdr.csv", dup_hdr)
    assert r_dup_hdr.status_code == 400

    # Wrong delimiter (semicolon)
    semi = (
        b"external_trade_id;account_id;symbol;side;quantity;price;trade_timestamp\n"
        b"T1;ACC-1;AAPL;BUY;10;225;2026-06-01T15:00:00Z\n"
    )
    assert _upload(test_client, tok, "semi.csv", semi).status_code == 400

    # Null bytes in CSV payload must return clean 400, never 500
    null_csv = (
        VALID_HEADER
        + "T-NULL,ACC-1,AAPL,EQUITY,BUY,10,225,225,US,2026-06-01T15:00:00Z,1,1,0.1,0\x00\n"
    ).encode("utf-8")
    r_null = _upload(test_client, tok, "null.csv", null_csv)
    assert r_null.status_code == 400

    # Oversized single header / field (> 128 KB csv field limit) must return clean 400, never 500
    huge_field = (
        VALID_HEADER
        + f"T-HUGE,{'A' * 150_000},AAPL,EQUITY,BUY,10,225,225,US,2026-06-01T15:00:00Z,1,1,0.1,0\n"
    ).encode("utf-8")
    r_huge = _upload(test_client, tok, "huge_field.csv", huge_field)
    assert r_huge.status_code == 400


def test_csv_row_level_invalid_and_adversarial_payloads(test_client: TestClient) -> None:
    settings = get_settings()
    tok = login_token(test_client, "analyst", settings.bootstrap_analyst_password)

    # UTF-8 BOM + valid unicode + blank lines + invalid rows + formula/SQLi/XSS-like strings
    csv_text = (
        "\ufeff"
        + VALID_HEADER
        + "\n"
        + "ADV-UNI-1,ACC-αβγ,AAPL,EQUITY,BUY,10,225,225,US,2026-06-01T15:00:00Z,1,1.2,0.1,0\n"
        + "\"\n=CMD|'/C calc'!A0\",ACC-1,MSFT,EQUITY,BUY,"
        + "10,430,430,US,2026-06-01T15:00:00Z,1,1.2,0.1,0\n"
        + '"<script>alert(1)</script>",ACC-2,"AAPL\'; DROP TABLE t;--",'
        + "EQUITY,BUY,10,225,225,US,2026-06-01T15:00:00Z,1,1.2,0.1,0\n"
        + "BAD-NAN,ACC-3,AAPL,EQUITY,BUY,NaN,225,225,US,2026-06-01T15:00:00Z,1,1.2,0.1,0\n"
        + "BAD-INF,ACC-4,AAPL,EQUITY,BUY,Infinity,225,225,US,2026-06-01T15:00:00Z,1,1.2,0.1,0\n"
        + "BAD-NINF,ACC-5,AAPL,EQUITY,BUY,-Infinity,225,225,US,2026-06-01T15:00:00Z,1,1.2,0.1,0\n"
        + "BAD-ZERO,ACC-6,AAPL,EQUITY,BUY,0,225,225,US,2026-06-01T15:00:00Z,1,1.2,0.1,0\n"
        + "BAD-TS,ACC-7,AAPL,EQUITY,BUY,10,225,225,US,not-a-timestamp,1,1.2,0.1,0\n"
        + "   ,   ,   ,   ,   ,   ,   ,   ,   ,   ,   ,   ,   ,   \n"
    )
    resp = _upload(test_client, tok, "../../etc/passwd.csv", csv_text.encode("utf-8"))
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["inserted_count"] == 3
    assert body["failed_count"] >= 5

    # Verify export neutralizes formula injection payloads
    exp = test_client.get("/api/v1/transactions/export", headers={"Authorization": f"Bearer {tok}"})
    assert exp.status_code == 200
    assert "'=CMD|'/C calc'!A0" in exp.text

    # Verify SQLi string stored literally and table still intact
    lst = test_client.get("/api/v1/transactions", headers={"Authorization": f"Bearer {tok}"})
    assert lst.status_code == 200
    assert lst.json()["total"] == 3


def test_concurrent_csv_uploads(test_client: TestClient) -> None:
    settings = get_settings()
    tok = login_token(test_client, "analyst", settings.bootstrap_analyst_password)

    def upload_batch(batch_idx: int) -> int:
        rows = [
            f"CONC-CSV-{batch_idx}-{i},ACC-{i},AAPL,EQUITY,BUY,15,225,225,US,2026-06-01T15:00:00Z,2,1.2,0.1,0"
            for i in range(10)
        ]
        payload = (VALID_HEADER + "\n".join(rows) + "\n").encode("utf-8")
        r = _upload(test_client, tok, f"batch_{batch_idx}.csv", payload)
        return r.status_code

    with ThreadPoolExecutor(max_workers=6) as pool:
        codes = list(pool.map(upload_batch, range(6)))

    assert all(c == 201 for c in codes), codes
    lst = test_client.get("/api/v1/transactions", headers={"Authorization": f"Bearer {tok}"})
    assert lst.status_code == 200
    assert lst.json()["total"] == 60


def test_csv_over_5000_rows_rejected_413(test_client: TestClient) -> None:
    """Uploads exceeding MAX_CSV_ROWS (5000) under 5MB byte limit must return HTTP 413."""
    settings = get_settings()
    tok = login_token(test_client, "analyst", settings.bootstrap_analyst_password)

    header = "external_trade_id,account_id,symbol,side,quantity,price,trade_timestamp\n"
    rows = [
        f"R{i},A1,AAPL,BUY,1,225,2026-06-01T15:00:00Z"
        for i in range(settings.max_csv_rows + 1)
    ]
    payload = (header + "\n".join(rows) + "\n").encode("utf-8")
    assert len(payload) < settings.max_csv_upload_bytes

    resp = _upload(test_client, tok, "over_5000.csv", payload)
    assert resp.status_code == 413
    assert "5000" in resp.json()["detail"]
