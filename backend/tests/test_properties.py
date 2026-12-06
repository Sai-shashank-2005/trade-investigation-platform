"""Property-based tests using Hypothesis for feature extraction, scoring, and sanitization."""

from __future__ import annotations

import math
from datetime import UTC, datetime
from pathlib import Path

from hypothesis import given, settings
from hypothesis import strategies as st

from app.core.security import sanitize_csv_cell
from app.ml.features import FEATURE_NAMES, extract_trade_features
from app.ml.predictor import ModelPredictor
from app.services.risk_engine import RiskEngine

ARTIFACTS_DIR = Path(__file__).resolve().parents[1] / "artifacts"
PREDICTOR = ModelPredictor(ARTIFACTS_DIR)
ENGINE = RiskEngine()


@given(
    quantity=st.floats(min_value=1e-4, max_value=1e8, allow_nan=False, allow_infinity=False),
    price=st.floats(min_value=1e-4, max_value=1e6, allow_nan=False, allow_infinity=False),
    ref_price=st.floats(min_value=1e-6, max_value=1e6, allow_nan=False, allow_infinity=False),
    velocity=st.floats(min_value=0.0, max_value=500.0, allow_nan=False, allow_infinity=False),
    ott=st.floats(min_value=1.0, max_value=500.0, allow_nan=False, allow_infinity=False),
    cp_risk=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
    wash_ratio=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
    jurisdiction=st.sampled_from(["US", "UK", "EU", "SG", "CAY", "BVI", "PAN"]),
    asset_class=st.sampled_from(["EQUITY", "CRYPTO", "FX", "DERIVATIVE", "FIXED_INCOME"]),
    side=st.sampled_from(["BUY", "SELL"]),
)
@settings(max_examples=80, deadline=None)
def test_feature_and_risk_invariants(
    quantity: float,
    price: float,
    ref_price: float,
    velocity: float,
    ott: float,
    cp_risk: float,
    wash_ratio: float,
    jurisdiction: str,
    asset_class: str,
    side: str,
) -> None:
    trade = {
        "quantity": quantity,
        "price": price,
        "reference_price": ref_price,
        "asset_volatility": 0.015,
        "asset_class": asset_class,
        "side": side,
        "jurisdiction": jurisdiction,
        "trade_timestamp": datetime(2026, 6, 1, 14, 30, tzinfo=UTC),
        "velocity_1h": velocity,
        "order_to_trade_ratio": ott,
        "counterparty_risk": cp_risk,
        "self_trade_ratio": wash_ratio,
    }
    feats = extract_trade_features(trade)
    assert len(feats.vector) == len(FEATURE_NAMES)
    assert all(math.isfinite(v) for v in feats.vector)

    ml_pred = PREDICTOR.predict_one(feats)
    assert 0.0 <= ml_pred.ml_score <= 100.0

    risk = ENGINE.evaluate(feats, ml_pred)
    assert 0.0 <= risk.rule_score <= 100.0
    assert 0.0 <= risk.hybrid_score <= 100.0
    assert risk.risk_level in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}


@given(text=st.text(min_size=0, max_size=80))
@settings(max_examples=100, deadline=None)
def test_csv_sanitization_never_leaves_unquoted_formula_prefix(text: str) -> None:
    sanitized = sanitize_csv_cell(text)
    stripped = sanitized.lstrip(" \t\r\n")
    if stripped:
        assert stripped[0] not in ("=", "+", "-", "@")
