"""Reproducible synthetic surveillance dataset with strict disjoint train/val/test splits."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import numpy as np

SYMBOLS = ("AAPL", "MSFT", "NVDA", "JPM", "GS", "BTC-USD", "ETH-USD", "EUR-USD")
ASSET_CLASSES = {
    "AAPL": "EQUITY",
    "MSFT": "EQUITY",
    "NVDA": "EQUITY",
    "JPM": "EQUITY",
    "GS": "EQUITY",
    "BTC-USD": "CRYPTO",
    "ETH-USD": "CRYPTO",
    "EUR-USD": "FX",
}
BASE_PRICES = {
    "AAPL": 225.0,
    "MSFT": 430.0,
    "NVDA": 140.0,
    "JPM": 240.0,
    "GS": 560.0,
    "BTC-USD": 95000.0,
    "ETH-USD": 3400.0,
    "EUR-USD": 1.08,
}


@dataclass(frozen=True)
class DatasetSplits:
    """Disjoint train, validation, and held-out test records + labels."""

    train: list[dict[str, Any]]
    val: list[dict[str, Any]]
    test: list[dict[str, Any]]


def _generate_normal_trade(rng: np.random.Generator, idx: int, base_dt: datetime) -> dict[str, Any]:
    symbol = str(rng.choice(SYMBOLS))
    ref_price = BASE_PRICES[symbol] * float(rng.uniform(0.95, 1.05))
    asset_vol = 0.025 if ASSET_CLASSES[symbol] == "CRYPTO" else 0.012
    dev_frac = float(rng.normal(0.0, asset_vol * 0.65))
    price = max(0.01, ref_price * (1.0 + dev_frac))
    # Heavy-tailed notional with occasional legitimate institutional blocks
    notional_target = float(np.exp(rng.normal(9.6, 1.15)))
    if rng.random() < 0.04:
        notional_target = float(rng.uniform(250_000.0, 550_000.0))
    quantity = max(0.01, notional_target / price)
    # Crypto/FX legitimately trade around the clock occasionally
    if ASSET_CLASSES[symbol] in {"CRYPTO", "FX"} and rng.random() < 0.20:
        hour = int(rng.integers(0, 24))
    else:
        hour = int(rng.integers(8, 21))
    minute = int(rng.integers(0, 60))
    ts = base_dt + timedelta(days=int(idx % 30), hours=hour, minutes=minute)
    jurisdiction = str(rng.choice(["US", "UK", "EU", "SG"], p=[0.58, 0.16, 0.16, 0.10]))

    return {
        "external_trade_id": f"SYN-{idx:06d}",
        "account_id": f"ACC-{int(rng.integers(1000, 1250))}",
        "symbol": symbol,
        "asset_class": ASSET_CLASSES[symbol],
        "side": str(rng.choice(["BUY", "SELL"])),
        "quantity": round(quantity, 4),
        "price": round(price, 4),
        "reference_price": round(ref_price, 4),
        "asset_volatility": asset_vol,
        "counterparty": f"CP-{int(rng.integers(1, 35)):02d}",
        "jurisdiction": jurisdiction,
        "trade_timestamp": ts.isoformat(),
        "velocity_1h": int(rng.poisson(2.8) + 1),
        "order_to_trade_ratio": round(float(rng.uniform(1.0, 5.5)), 2),
        "counterparty_risk": round(float(rng.uniform(0.05, 0.38)), 3),
        "self_trade_ratio": round(float(rng.uniform(0.0, 0.12)), 3),
        "label": 0,
        "scenario": "normal",
    }


def _generate_anomalous_trade(
    rng: np.random.Generator, idx: int, base_dt: datetime
) -> dict[str, Any]:
    base = _generate_normal_trade(rng, idx, base_dt)
    scenario = str(
        rng.choice(
            ["wash_trade", "spoofing_burst", "fat_finger_block", "offshore_offhours"],
            p=[0.25, 0.25, 0.25, 0.25],
        )
    )
    ref_price = base["reference_price"]

    if scenario == "wash_trade":
        base["self_trade_ratio"] = round(float(rng.uniform(0.42, 0.90)), 3)
        base["velocity_1h"] = int(rng.integers(8, 28))
        base["quantity"] = round(base["quantity"] * float(rng.uniform(2.0, 6.0)), 4)
        base["counterparty_risk"] = round(float(rng.uniform(0.35, 0.78)), 3)
    elif scenario == "spoofing_burst":
        base["order_to_trade_ratio"] = round(float(rng.uniform(10.0, 35.0)), 2)
        base["velocity_1h"] = int(rng.integers(13, 45))
        base["price"] = round(
            ref_price * (1.0 + float(rng.choice([-1, 1])) * float(rng.uniform(0.03, 0.08))), 4
        )
    elif scenario == "fat_finger_block":
        target_notional = float(rng.uniform(450_000.0, 3_500_000.0))
        sign = 1.0 if rng.random() > 0.5 else -1.0
        base["price"] = round(
            max(0.01, ref_price * (1.0 + sign * float(rng.uniform(0.045, 0.16)))), 4
        )
        base["quantity"] = round(target_notional / base["price"], 4)
    else:  # offshore_offhours
        hour = int(rng.choice([1, 2, 3, 23]))
        ts = base_dt + timedelta(days=int(idx % 30), hours=hour, minutes=int(rng.integers(0, 60)))
        base["trade_timestamp"] = ts.isoformat()
        base["jurisdiction"] = str(rng.choice(["CAY", "BVI", "PAN"]))
        base["counterparty_risk"] = round(float(rng.uniform(0.65, 0.96)), 3)
        target_notional = float(rng.uniform(140_000.0, 1_200_000.0))
        base["quantity"] = round(target_notional / base["price"], 4)

    base["label"] = 1
    base["scenario"] = scenario
    return base


def build_disjoint_dataset(
    total_samples: int = 3000,
    anomaly_rate: float = 0.06,
    seed: int = 42,
) -> DatasetSplits:
    """Create stratified, non-overlapping train (60%), val (20%), and test (20%) splits."""
    rng = np.random.default_rng(seed)
    base_dt = datetime(2026, 1, 1, 0, 0, tzinfo=UTC)

    n_anom = max(30, int(round(total_samples * anomaly_rate)))
    n_norm = total_samples - n_anom

    normals = [_generate_normal_trade(rng, i, base_dt) for i in range(n_norm)]
    anomalies = [_generate_anomalous_trade(rng, n_norm + i, base_dt) for i in range(n_anom)]

    rng.shuffle(normals)
    rng.shuffle(anomalies)

    def _split(
        items: list[dict[str, Any]],
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
        n = len(items)
        t_end = int(0.6 * n)
        v_end = int(0.8 * n)
        return items[:t_end], items[t_end:v_end], items[v_end:]

    n_tr, n_va, n_te = _split(normals)
    a_tr, a_va, a_te = _split(anomalies)

    train = n_tr + a_tr
    val = n_va + a_va
    test = n_te + a_te

    rng.shuffle(train)
    rng.shuffle(val)
    rng.shuffle(test)

    return DatasetSplits(train=train, val=val, test=test)
