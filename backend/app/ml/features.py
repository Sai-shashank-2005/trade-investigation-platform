"""Stateless per-trade feature engineering for Trade Sentinel AI."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

FEATURE_NAMES: tuple[str, ...] = (
    "log_notional",
    "log_quantity",
    "price_deviation_pct",
    "off_hours_score",
    "velocity_1h",
    "order_to_trade_ratio",
    "counterparty_risk",
    "cross_border_flag",
    "self_trade_ratio",
    "volatility_zscore",
)

HIGH_RISK_JURISDICTIONS: frozenset[str] = frozenset(
    {"CAY", "BVI", "PAN", "CYM", "VGB", "SEY", "OFFSHORE", "UNKNOWN"}
)

DOMESTIC_JURISDICTIONS: frozenset[str] = frozenset({"US", "USA", "UK", "EU", "DE", "SG", "JP"})


@dataclass(frozen=True)
class TradeFeatures:
    """Extracted feature values and auxiliary metadata for a single trade."""

    vector: tuple[float, ...]
    by_name: dict[str, float]
    notional_value: float
    jurisdiction: str
    asset_class: str
    side: str
    is_off_hours: bool


def parse_timestamp_utc(value: datetime | str) -> datetime:
    """Parse an ISO timestamp or datetime into timezone-aware UTC datetime."""
    if isinstance(value, datetime):
        dt = value
    else:
        raw = str(value).strip()
        if raw.endswith("Z"):
            raw = raw[:-1] + "+00:00"
        dt = datetime.fromisoformat(raw)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def compute_off_hours_score(ts: datetime) -> tuple[float, bool]:
    """Compute continuous off-hours score in [0.0, 1.0] based on UTC market window."""
    hour = ts.hour + ts.minute / 60.0
    # Core liquidity window: 13:30 - 20:00 UTC (US equity hours) or 08:00 - 16:30 UTC
    if 8.0 <= hour <= 20.5:
        return 0.0, False
    dist = min(abs(hour - 8.0), abs(hour - 20.5), abs(hour + 24.0 - 20.5), abs(24.0 - hour + 8.0))
    score = min(1.0, round(dist / 4.0, 4))
    return score, True


def extract_trade_features(trade: dict[str, Any]) -> TradeFeatures:
    """Extract deterministic, independent ML features for one trade record."""
    quantity = float(trade["quantity"])
    price = float(trade["price"])
    raw_notional = trade.get("notional_value")
    notional = float(raw_notional if raw_notional is not None else (quantity * price))
    if not (math.isfinite(quantity) and math.isfinite(price) and math.isfinite(notional)):
        raise ValueError("Trade quantity, price, and notional_value must be finite")
    ref_price = float(trade.get("reference_price") or price)
    asset_vol = max(float(trade.get("asset_volatility") or 0.015), 0.002)

    price_dev_pct = min(abs(price - ref_price) / max(ref_price, 1e-6) * 100.0, 10_000.0)
    volatility_z = min((abs(price - ref_price) / max(ref_price, 1e-6)) / asset_vol, 50.0)

    ts = parse_timestamp_utc(trade["trade_timestamp"])
    off_hours_score, is_off_hours = compute_off_hours_score(ts)

    velocity_1h = float(trade.get("velocity_1h", 1.0))
    ott_ratio = float(trade.get("order_to_trade_ratio", 1.2))
    cp_risk = float(trade.get("counterparty_risk", 0.15))
    self_trade_ratio = float(trade.get("self_trade_ratio", 0.0))

    jurisdiction = str(trade.get("jurisdiction") or "US").strip().upper()
    cross_border = 1.0 if jurisdiction not in DOMESTIC_JURISDICTIONS else 0.0
    if jurisdiction in HIGH_RISK_JURISDICTIONS:
        cp_risk = max(cp_risk, 0.75)

    values: dict[str, float] = {
        "log_notional": round(math.log1p(max(notional, 0.0)), 6),
        "log_quantity": round(math.log1p(max(quantity, 0.0)), 6),
        "price_deviation_pct": round(price_dev_pct, 6),
        "off_hours_score": round(off_hours_score, 6),
        "velocity_1h": round(max(velocity_1h, 0.0), 6),
        "order_to_trade_ratio": round(max(ott_ratio, 1.0), 6),
        "counterparty_risk": round(min(max(cp_risk, 0.0), 1.0), 6),
        "cross_border_flag": cross_border,
        "self_trade_ratio": round(min(max(self_trade_ratio, 0.0), 1.0), 6),
        "volatility_zscore": round(min(volatility_z, 50.0), 6),
    }
    vector = tuple(values[name] for name in FEATURE_NAMES)
    if not all(math.isfinite(v) for v in vector):
        raise ValueError("Computed feature vector contains non-finite values")
    return TradeFeatures(
        vector=vector,
        by_name=values,
        notional_value=round(notional, 4),
        jurisdiction=jurisdiction,
        asset_class=str(trade.get("asset_class") or "EQUITY").strip().upper(),
        side=str(trade.get("side") or "BUY").strip().upper(),
        is_off_hours=is_off_hours,
    )
