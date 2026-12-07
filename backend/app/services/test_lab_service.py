"""Deterministic synthetic CSV dataset & template generator for Test Lab."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import numpy as np

from app.core.security import sanitize_csv_cell

CSV_COLUMNS: list[str] = [
    "external_trade_id",
    "account_id",
    "symbol",
    "asset_class",
    "side",
    "quantity",
    "price",
    "reference_price",
    "counterparty",
    "jurisdiction",
    "trade_timestamp",
    "velocity_1h",
    "order_to_trade_ratio",
    "counterparty_risk",
    "self_trade_ratio",
]

DATA_DICTIONARY: list[dict[str, Any]] = [
    {
        "column": "external_trade_id",
        "type": "string (2-128 chars)",
        "required": True,
        "description": "Unique synthetic trade reference ID (duplicates are skipped safely).",
        "example": "SYN-LAB-NORM-0001",
    },
    {
        "column": "account_id",
        "type": "string (2-64 chars)",
        "required": True,
        "description": "Synthetic trading account identifier.",
        "example": "ACC-1042",
    },
    {
        "column": "symbol",
        "type": "string (1-32 chars)",
        "required": True,
        "description": "Instrument ticker (e.g., AAPL, MSFT, BTC-USD, EUR-USD).",
        "example": "AAPL",
    },
    {
        "column": "asset_class",
        "type": "EQUITY | CRYPTO | FX | DERIVATIVE | FIXED_INCOME",
        "required": False,
        "description": "Asset liquidity category (defaults to EQUITY).",
        "example": "EQUITY",
    },
    {
        "column": "side",
        "type": "BUY | SELL",
        "required": True,
        "description": "Order execution side.",
        "example": "BUY",
    },
    {
        "column": "quantity",
        "type": "float (> 0)",
        "required": True,
        "description": "Number of units/shares traded.",
        "example": "75.0",
    },
    {
        "column": "price",
        "type": "float (> 0)",
        "required": True,
        "description": "Execution unit price.",
        "example": "225.4",
    },
    {
        "column": "reference_price",
        "type": "float (> 0)",
        "required": False,
        "description": "Benchmark market price at execution time.",
        "example": "225.0",
    },
    {
        "column": "counterparty",
        "type": "string (1-64 chars)",
        "required": False,
        "description": "Synthetic counterparty code.",
        "example": "CP-04",
    },
    {
        "column": "jurisdiction",
        "type": "string (2-16 chars)",
        "required": False,
        "description": "Routing jurisdiction code (e.g., US, EU, SG, UK, CAY, BVI).",
        "example": "US",
    },
    {
        "column": "trade_timestamp",
        "type": "ISO-8601 UTC datetime",
        "required": True,
        "description": "Execution timestamp in UTC.",
        "example": "2026-06-15T14:30:00Z",
    },
    {
        "column": "velocity_1h",
        "type": "float (>= 0)",
        "required": False,
        "description": "1-hour account trade frequency.",
        "example": "3",
    },
    {
        "column": "order_to_trade_ratio",
        "type": "float (>= 1.0)",
        "required": False,
        "description": "Ratio of submitted orders to executed fills.",
        "example": "1.4",
    },
    {
        "column": "counterparty_risk",
        "type": "float (0.0-1.0)",
        "required": False,
        "description": "Normalized counterparty risk indicator.",
        "example": "0.14",
    },
    {
        "column": "self_trade_ratio",
        "type": "float (0.0-1.0)",
        "required": False,
        "description": "Fraction of volume matching the same beneficial account.",
        "example": "0.01",
    },
]


@dataclass(frozen=True)
class DatasetSpec:
    id: str
    name: str
    category: str
    description: str
    row_count: int
    seed: int
    expected_summary: str


DATASET_SPECS: dict[str, DatasetSpec] = {
    "dataset_a_normal": DatasetSpec(
        id="dataset_a_normal",
        name="Dataset A — Normal Transactions",
        category="Baseline Normal",
        description=(
            "25 synthetic routine equity/FX/crypto executions within normal liquidity windows."
        ),
        row_count=25,
        seed=202601,
        expected_summary="25 inserted, 0 errors, LOW/MEDIUM expected risk scores (<60).",
    ),
    "dataset_b_suspicious": DatasetSpec(
        id="dataset_b_suspicious",
        name="Dataset B — Suspicious Test Patterns",
        category="Anomaly Scenarios",
        description=(
            "20 synthetic suspicious rows covering wash trading, spoofing bursts, "
            "fat-finger deviations, offshore off-hours blocks, and sub-threshold structuring."
        ),
        row_count=20,
        seed=202602,
        expected_summary=(
            "20 inserted, HIGH/CRITICAL alerts (>=60) with rule and ML feature explanations."
        ),
    ),
    "dataset_c_mixed": DatasetSpec(
        id="dataset_c_mixed",
        name="Dataset C — Mixed Surveillance Batch",
        category="Realistic Triage Mix",
        description=(
            "40 synthetic rows mixing 32 routine trades with 8 suspicious surveillance patterns."
        ),
        row_count=40,
        seed=202603,
        expected_summary="40 inserted (~20% flagged anomalies for investigation triage demo).",
    ),
    "dataset_d_edge_cases": DatasetSpec(
        id="dataset_d_edge_cases",
        name="Dataset D — Edge & Validation Cases",
        category="Validation Diagnostics",
        description=(
            "10 boundary rows including NaN, zero quantity, bad timestamp, duplicate ID, "
            "missing symbol, plus valid control rows."
        ),
        row_count=10,
        seed=202604,
        expected_summary=(
            "Tests strict backend validation: partial accepts with detailed row diagnostics."
        ),
    ),
    "dataset_e_large": DatasetSpec(
        id="dataset_e_large",
        name="Dataset E — Controlled Throughput Batch (500 Rows)",
        category="Ingestion Benchmark",
        description=(
            "500 synthetic rows safely under the 5,000-row / 5 MB upload ceiling "
            "for testing vectorized batch ingestion."
        ),
        row_count=500,
        seed=202605,
        expected_summary="500 inserted (~25 anomalies), verifies batch ML parity and latency.",
    ),
    "template": DatasetSpec(
        id="template",
        name="CSV Upload Template",
        category="Blank Template",
        description="Clean schema header plus 1 example synthetic row ready for custom edits.",
        row_count=1,
        seed=202600,
        expected_summary="1 valid example row matching exact backend LiveTradeRequest schema.",
    ),
}

_SYMBOLS = [
    ("AAPL", "EQUITY", 225.0),
    ("MSFT", "EQUITY", 430.0),
    ("NVDA", "EQUITY", 140.0),
    ("JPM", "EQUITY", 240.0),
    ("BTC-USD", "CRYPTO", 95000.0),
    ("EUR-USD", "FX", 1.08),
]


def _make_normal_row(
    rng: np.random.Generator, prefix: str, idx: int, base_dt: datetime
) -> list[Any]:
    sym, asset_cls, base_px = _SYMBOLS[int(rng.integers(0, len(_SYMBOLS)))]
    ref_px = round(base_px * float(rng.uniform(0.97, 1.03)), 4)
    px = round(ref_px * (1.0 + float(rng.normal(0.0, 0.006))), 4)
    notional = float(np.exp(rng.normal(9.5, 0.85)))
    qty = max(0.05, round(notional / max(px, 0.01), 4))
    ts = (
        (base_dt + timedelta(days=idx % 10, hours=int(rng.integers(13, 20)), minutes=idx % 59))
        .isoformat()
        .replace("+00:00", "Z")
    )
    return [
        f"SYN-LAB-{prefix}-{idx:04d}",
        f"SYN-ACC-{1000 + (idx % 40)}",
        sym,
        asset_cls,
        "BUY" if idx % 2 == 0 else "SELL",
        qty,
        px,
        ref_px,
        f"SYN-CP-{1 + (idx % 12):02d}",
        str(rng.choice(["US", "UK", "EU", "SG"], p=[0.6, 0.15, 0.15, 0.1])),
        ts,
        int(rng.integers(1, 6)),
        round(float(rng.uniform(1.0, 4.2)), 2),
        round(float(rng.uniform(0.06, 0.28)), 3),
        round(float(rng.uniform(0.0, 0.08)), 3),
    ]


def _make_suspicious_row(
    rng: np.random.Generator, prefix: str, idx: int, base_dt: datetime
) -> list[Any]:
    mode = idx % 5
    ts = (
        (base_dt + timedelta(hours=2 if mode in (2, 3) else 15, minutes=idx % 50))
        .isoformat()
        .replace("+00:00", "Z")
    )
    if mode == 0:  # wash pattern
        return [
            f"SYN-LAB-{prefix}-{idx:04d}",
            f"SYN-ACC-{700 + idx}",
            "NVDA",
            "EQUITY",
            "SELL",
            3200.0,
            152.0,
            140.0,
            "SYN-CP-91",
            "CAY",
            ts,
            24,
            18.5,
            0.84,
            0.72,
        ]
    if mode == 1:  # spoofing burst
        return [
            f"SYN-LAB-{prefix}-{idx:04d}",
            f"SYN-ACC-{700 + idx}",
            "AAPL",
            "EQUITY",
            "BUY",
            2800.0,
            241.0,
            225.0,
            "SYN-CP-44",
            "US",
            ts,
            36,
            28.0,
            0.45,
            0.15,
        ]
    if mode == 2:  # offshore off-hours block
        return [
            f"SYN-LAB-{prefix}-{idx:04d}",
            f"SYN-ACC-{700 + idx}",
            "BTC-USD",
            "CRYPTO",
            "SELL",
            14.0,
            108500.0,
            95000.0,
            "SYN-CP-OFF",
            "BVI",
            ts,
            16,
            14.0,
            0.91,
            0.45,
        ]
    if mode == 3:  # fat finger deviation
        return [
            f"SYN-LAB-{prefix}-{idx:04d}",
            f"SYN-ACC-{700 + idx}",
            "MSFT",
            "EQUITY",
            "BUY",
            4500.0,
            495.0,
            430.0,
            "SYN-CP-19",
            "US",
            ts,
            9,
            4.2,
            0.35,
            0.05,
        ]
    # sub-threshold structuring (Policy D4 preserves ML alert)
    return [
        f"SYN-LAB-{prefix}-{idx:04d}",
        f"SYN-ACC-{700 + idx}",
        "AAPL",
        "EQUITY",
        "BUY",
        100.0 + float(rng.integers(1, 20)),
        225.0,
        224.5,
        "SYN-CP-22",
        "HK",
        ts,
        11,
        9.5,
        0.62,
        0.34,
    ]


def build_dataset_csv(dataset_id: str) -> tuple[str, str]:
    """Generate deterministic CSV text and safe filename for a Test Lab dataset."""
    if dataset_id not in DATASET_SPECS:
        raise KeyError(dataset_id)

    spec = DATASET_SPECS[dataset_id]
    rng = np.random.default_rng(spec.seed)
    base_dt = datetime(2026, 6, 15, 0, 0, tzinfo=UTC)

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(CSV_COLUMNS)

    rows: list[list[Any]] = []
    if dataset_id == "template":
        rows.append(
            [
                "SYN-LAB-EXAMPLE-0001",
                "SYN-ACC-1001",
                "AAPL",
                "EQUITY",
                "BUY",
                50,
                225.0,
                224.8,
                "SYN-CP-01",
                "US",
                "2026-06-15T15:00:00Z",
                2,
                1.3,
                0.12,
                0.01,
            ]
        )
    elif dataset_id == "dataset_a_normal":
        rows = [_make_normal_row(rng, "NORM", i + 1, base_dt) for i in range(spec.row_count)]
    elif dataset_id == "dataset_b_suspicious":
        rows = [_make_suspicious_row(rng, "SUSP", i + 1, base_dt) for i in range(spec.row_count)]
    elif dataset_id == "dataset_c_mixed":
        for i in range(spec.row_count):
            if i % 5 == 0:
                rows.append(_make_suspicious_row(rng, "MIX", i + 1, base_dt))
            else:
                rows.append(_make_normal_row(rng, "MIX", i + 1, base_dt))
    elif dataset_id == "dataset_d_edge_cases":
        rows = [
            [
                "SYN-LAB-EDGE-VALID-1",
                "SYN-ACC-2001",
                "AAPL",
                "EQUITY",
                "BUY",
                25,
                225.0,
                224.9,
                "SYN-CP-01",
                "US",
                "2026-06-15T14:00:00Z",
                2,
                1.2,
                0.1,
                0.0,
            ],
            [
                "SYN-LAB-EDGE-VALID-1",
                "SYN-ACC-2001",
                "AAPL",
                "EQUITY",
                "BUY",
                25,
                225.0,
                224.9,
                "SYN-CP-01",
                "US",
                "2026-06-15T14:00:00Z",
                2,
                1.2,
                0.1,
                0.0,
            ],  # duplicate ID
            [
                "SYN-LAB-EDGE-NAN",
                "SYN-ACC-2002",
                "MSFT",
                "EQUITY",
                "BUY",
                "NaN",
                430.0,
                430.0,
                "SYN-CP-02",
                "US",
                "2026-06-15T14:05:00Z",
                1,
                1.1,
                0.1,
                0.0,
            ],
            [
                "SYN-LAB-EDGE-ZERO",
                "SYN-ACC-2003",
                "NVDA",
                "EQUITY",
                "SELL",
                0,
                140.0,
                140.0,
                "SYN-CP-03",
                "US",
                "2026-06-15T14:10:00Z",
                1,
                1.1,
                0.1,
                0.0,
            ],
            [
                "SYN-LAB-EDGE-TS",
                "SYN-ACC-2004",
                "JPM",
                "EQUITY",
                "BUY",
                15,
                240.0,
                240.0,
                "SYN-CP-04",
                "US",
                "invalid-date",
                1,
                1.1,
                0.1,
                0.0,
            ],
            [
                "SYN-LAB-EDGE-BLANK-SYM",
                "SYN-ACC-2005",
                "",
                "EQUITY",
                "BUY",
                10,
                225.0,
                225.0,
                "SYN-CP-05",
                "US",
                "2026-06-15T14:15:00Z",
                1,
                1.1,
                0.1,
                0.0,
            ],
            [
                "SYN-LAB-EDGE-NEG-PX",
                "SYN-ACC-2006",
                "AAPL",
                "EQUITY",
                "BUY",
                10,
                -50.0,
                225.0,
                "SYN-CP-06",
                "US",
                "2026-06-15T14:20:00Z",
                1,
                1.1,
                0.1,
                0.0,
            ],
            [
                "SYN-LAB-EDGE-HIGH-OTT",
                "SYN-ACC-2007",
                "AAPL",
                "EQUITY",
                "BUY",
                10,
                225.0,
                225.0,
                "SYN-CP-07",
                "US",
                "2026-06-15T14:25:00Z",
                1,
                0.2,
                0.1,
                0.0,
            ],  # OTT < 1.0 invalid
            [
                "SYN-LAB-EDGE-VALID-2",
                "SYN-ACC-2008",
                "EUR-USD",
                "FX",
                "SELL",
                120000.0,
                1.08,
                1.08,
                "SYN-CP-08",
                "EU",
                "2026-06-15T14:30:00Z",
                3,
                1.8,
                0.2,
                0.02,
            ],
            [
                "SYN-LAB-EDGE-ANOM-1",
                "SYN-ACC-2009",
                "NVDA",
                "EQUITY",
                "SELL",
                4200,
                165.0,
                140.0,
                "SYN-CP-09",
                "CAY",
                "2026-06-15T02:15:00Z",
                26,
                21.0,
                0.88,
                0.62,
            ],
        ]
    elif dataset_id == "dataset_e_large":
        for i in range(spec.row_count):
            if i % 20 == 0:
                rows.append(_make_suspicious_row(rng, "LRG", i + 1, base_dt))
            else:
                rows.append(_make_normal_row(rng, "LRG", i + 1, base_dt))

    for row in rows:
        sanitized = [sanitize_csv_cell(v) if isinstance(v, str) else v for v in row]
        writer.writerow(sanitized)

    return buf.getvalue(), f"trade_sentinel_{dataset_id}.csv"
