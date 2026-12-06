"""Locust workload classes for Trade Sentinel AI API benchmarking."""

from __future__ import annotations

import os
import pathlib
import random
import time
import uuid

import requests
from locust import HttpUser, between, events, task


def _load_analyst_password() -> str:
    pw = os.environ.get("LOCUST_ANALYST_PASSWORD", "")
    if pw:
        return pw
    env_path = pathlib.Path(__file__).resolve().parents[1] / ".env"
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            if line.startswith("BOOTSTRAP_ANALYST_PASSWORD="):
                return line.split("=", 1)[1].strip()
    raise RuntimeError("BOOTSTRAP_ANALYST_PASSWORD not found")


ANALYST_PW = _load_analyst_password()
SHARED_TOKEN = ""


@events.test_start.add_listener
def _fetch_token(environment, **_kwargs) -> None:
    global SHARED_TOKEN
    host = (environment.host or "http://127.0.0.1:9999").rstrip("/")
    resp = requests.post(
        f"{host}/api/v1/auth/login",
        json={"username": "analyst", "password": ANALYST_PW},
        timeout=10,
    )
    resp.raise_for_status()
    SHARED_TOKEN = resp.json()["access_token"]


class _BaseSentinelUser(HttpUser):
    abstract = True
    wait_time = between(0.01, 0.05)

    def _hdr(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {SHARED_TOKEN}"}

    def _do_read_txns(self) -> None:
        self.client.get(
            "/api/v1/transactions?limit=25",
            headers=self._hdr(),
            name="GET /api/v1/transactions",
        )

    def _do_read_overview(self) -> None:
        self.client.get(
            "/api/v1/analytics/overview",
            headers=self._hdr(),
            name="GET /api/v1/analytics/overview",
        )

    def _do_read_investigations(self) -> None:
        self.client.get(
            "/api/v1/investigations",
            headers=self._hdr(),
            name="GET /api/v1/investigations",
        )

    def _do_write_live(self) -> None:
        tid = f"LOCUST-{int(time.time() * 1000)}-{uuid.uuid4().hex[:8]}"
        is_anom = random.random() < 0.1
        payload = {
            "external_trade_id": tid,
            "account_id": f"ACC-{random.randint(100, 199)}",
            "symbol": random.choice(["AAPL", "MSFT", "NVDA"]),
            "asset_class": "EQUITY",
            "side": random.choice(["BUY", "SELL"]),
            "quantity": 4500.0 if is_anom else 30.0,
            "price": 260.0 if is_anom else 225.0,
            "reference_price": 225.0,
            "jurisdiction": "CAY" if is_anom else "US",
            "trade_timestamp": "2026-06-12T15:00:00Z",
            "velocity_1h": 26 if is_anom else 2,
            "order_to_trade_ratio": 22.0 if is_anom else 1.3,
            "counterparty_risk": 0.88 if is_anom else 0.12,
            "self_trade_ratio": 0.65 if is_anom else 0.01,
        }
        self.client.post(
            "/api/v1/live-trades",
            json=payload,
            headers=self._hdr(),
            name="POST /api/v1/live-trades",
        )


class ReadUser(_BaseSentinelUser):
    @task(7)
    def t_txns(self) -> None:
        self._do_read_txns()

    @task(2)
    def t_overview(self) -> None:
        self._do_read_overview()

    @task(1)
    def t_inv(self) -> None:
        self._do_read_investigations()


class WriteUser(_BaseSentinelUser):
    @task(1)
    def t_write(self) -> None:
        self._do_write_live()


class MixedUser(_BaseSentinelUser):
    @task(5)
    def t_txns(self) -> None:
        self._do_read_txns()

    @task(2)
    def t_overview(self) -> None:
        self._do_read_overview()

    @task(3)
    def t_write(self) -> None:
        self._do_write_live()


class AuthUser(HttpUser):
    wait_time = between(0.01, 0.05)

    @task(1)
    def t_login(self) -> None:
        self.client.post(
            "/api/v1/auth/login",
            json={"username": "analyst", "password": ANALYST_PW},
            name="POST /api/v1/auth/login",
        )


class BulkUser(_BaseSentinelUser):
    @task(1)
    def t_bulk(self) -> None:
        tag = uuid.uuid4().hex[:8]
        hdr_line = (
            "external_trade_id,account_id,symbol,asset_class,side,quantity,price,"
            "reference_price,jurisdiction,trade_timestamp,velocity_1h,"
            "order_to_trade_ratio,counterparty_risk,self_trade_ratio\n"
        )
        rows = [
            f"LBULK-{tag}-{i},ACC-10,AAPL,EQUITY,BUY,25,225,224.9,US,2026-06-12T15:00:00Z,2,1.2,0.1,0"
            for i in range(50)
        ]
        csv_bytes = (hdr_line + "\n".join(rows) + "\n").encode("utf-8")
        self.client.post(
            "/api/v1/transactions/upload",
            files={"file": (f"locust_{tag}.csv", csv_bytes, "text/csv")},
            headers=self._hdr(),
            name="POST /api/v1/transactions/upload [50r]",
        )
