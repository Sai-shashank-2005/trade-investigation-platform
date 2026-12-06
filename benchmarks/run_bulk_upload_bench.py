"""Bulk CSV upload benchmark across 1, 10, 100, 1,000, 5,000, and 10,000 (limit) rows."""

from __future__ import annotations

import json
import pathlib
import subprocess
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone

BASE_API = "http://127.0.0.1:9999"
OUT_PATH = pathlib.Path(__file__).resolve().parent / "bulk_upload_results.json"

HEADER = (
    "external_trade_id,account_id,symbol,asset_class,side,quantity,price,"
    "reference_price,jurisdiction,trade_timestamp,velocity_1h,"
    "order_to_trade_ratio,counterparty_risk,self_trade_ratio\n"
)


def _load_env() -> dict[str, str]:
    env = {}
    for line in pathlib.Path(".env").read_text().splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    return env


def _login(username: str, password: str) -> str:
    req = urllib.request.Request(
        f"{BASE_API}/api/v1/auth/login",
        data=json.dumps({"username": username, "password": password}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode())["access_token"]


def _container_mem_mb() -> float:
    out = subprocess.check_output(
        ["docker", "stats", "--no-stream", "--format", "{{.MemUsage}}", "trade-sentinel-backend"],
        text=True,
    ).strip()
    used = out.split("/")[0].strip()
    if used.endswith("GiB"):
        return round(float(used[:-3]) * 1024.0, 2)
    if used.endswith("MiB"):
        return round(float(used[:-3]), 2)
    if used.endswith("KiB"):
        return round(float(used[:-3]) / 1024.0, 2)
    return 0.0


def _build_csv(rows: int, run_tag: str) -> bytes:
    lines = [HEADER]
    for i in range(rows):
        if i % 20 == 0:
            lines.append(
                f"BULK-{run_tag}-{rows}-{i},ACC-{100 + (i % 50)},NVDA,EQUITY,SELL,4500,162,140,CAY,2026-06-11T02:15:00Z,25,22,0.88,0.65\n"
            )
        else:
            lines.append(
                f"BULK-{run_tag}-{rows}-{i},ACC-{100 + (i % 50)},AAPL,EQUITY,BUY,35,225,224.8,US,2026-06-11T15:00:00Z,2,1.3,0.12,0.01\n"
            )
    return "".join(lines).encode("utf-8")


def _upload(token: str, filename: str, csv_bytes: bytes) -> tuple[int, float, dict]:
    boundary = "----BenchBoundary" + uuid.uuid4().hex
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        f"Content-Type: text/csv\r\n\r\n"
    ).encode() + csv_bytes + f"\r\n--{boundary}--\r\n".encode()

    req = urllib.request.Request(
        f"{BASE_API}/api/v1/transactions/upload",
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        method="POST",
    )
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            raw = r.read().decode()
            dt = time.perf_counter() - t0
            return r.status, dt, json.loads(raw)
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        dt = time.perf_counter() - t0
        return e.code, dt, json.loads(raw) if raw else {}


def main() -> None:
    env = _load_env()
    token = _login("analyst", env["BOOTSTRAP_ANALYST_PASSWORD"])
    run_tag = str(int(time.time()))[-5:]

    rows_plan = [1, 10, 100, 1000, 5000, 10000]
    benchmarks = []

    for n_rows in rows_plan:
        csv_bytes = _build_csv(n_rows, run_tag)
        mem_before = _container_mem_mb()
        status, total_s, resp = _upload(token, f"bench_{n_rows}.csv", csv_bytes)
        mem_after = _container_mem_mb()
        accepted = int(resp.get("inserted_count", 0)) if status == 201 else 0
        rejected = int(resp.get("failed_count", 0)) + int(resp.get("skipped_duplicates", 0))
        if status != 201:
            rejected = n_rows
        benchmarks.append({
            "rows_requested": n_rows,
            "file_size_bytes": len(csv_bytes),
            "file_size_kb": round(len(csv_bytes) / 1024.0, 2),
            "http_status": status,
            "total_time_s": round(total_s, 4),
            "accepted": accepted,
            "rejected": rejected,
            "throughput_rows_per_s": round(accepted / max(total_s, 1e-6), 2) if status == 201 else 0.0,
            "container_mem_before_mb": mem_before,
            "container_mem_after_mb": mem_after,
            "detail": resp.get("detail") if status != 201 else None,
        })
        print(json.dumps(benchmarks[-1]))

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "target_url": f"{BASE_API}/api/v1/transactions/upload",
        "configured_limits": {"max_csv_upload_bytes": 5242880, "max_csv_rows": 5000},
        "results": benchmarks,
    }
    OUT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
