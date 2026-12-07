"""Trade ingestion and analysis response schemas."""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def _require_finite(value: float) -> float:
    if not math.isfinite(value):
        raise ValueError("Value must be finite")
    return value


class LiveTradeRequest(BaseModel):
    """Single live trade payload."""

    external_trade_id: str = Field(min_length=2, max_length=128)
    account_id: str = Field(min_length=2, max_length=64)
    symbol: str = Field(min_length=1, max_length=32)
    asset_class: Literal["EQUITY", "CRYPTO", "FX", "DERIVATIVE", "FIXED_INCOME"] = "EQUITY"
    side: Literal["BUY", "SELL"]
    quantity: float = Field(gt=0, le=1e11)
    price: float = Field(gt=0, le=1e10)
    notional_value: float | None = Field(default=None, gt=0, le=1e15)
    reference_price: float | None = Field(default=None, gt=0, le=1e10)
    asset_volatility: float = Field(default=0.015, gt=0.0, le=1.0)
    counterparty: str = Field(default="DIRECT_MARKET", min_length=1, max_length=64)
    jurisdiction: str = Field(default="US", min_length=2, max_length=16)
    trade_timestamp: datetime
    velocity_1h: float = Field(default=1.0, ge=0.0, le=100000.0)
    order_to_trade_ratio: float = Field(default=1.2, ge=1.0, le=10000.0)
    counterparty_risk: float = Field(default=0.15, ge=0.0, le=1.0)
    self_trade_ratio: float = Field(default=0.0, ge=0.0, le=1.0)

    @field_validator(
        "quantity",
        "price",
        "asset_volatility",
        "velocity_1h",
        "order_to_trade_ratio",
        "counterparty_risk",
        "self_trade_ratio",
    )
    @classmethod
    def check_finite(cls, v: float) -> float:
        return _require_finite(v)

    @field_validator("reference_price", "notional_value")
    @classmethod
    def check_optional_finite(cls, v: float | None) -> float | None:
        return None if v is None else _require_finite(v)

    @model_validator(mode="after")
    def validate_notional_bounds(self) -> LiveTradeRequest:
        computed = (
            self.notional_value if self.notional_value is not None else self.quantity * self.price
        )
        if not math.isfinite(computed) or computed <= 0 or computed > 1e15:
            raise ValueError("Computed notional_value must be finite and <= 1e15")
        return self

    @field_validator("symbol", "jurisdiction", "external_trade_id", "account_id", "counterparty")
    @classmethod
    def strip_text(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank")
        return cleaned


class TransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    external_trade_id: str
    account_id: str
    symbol: str
    asset_class: str
    side: str
    quantity: float
    price: float
    reference_price: float
    notional_value: float
    counterparty: str
    jurisdiction: str
    trade_timestamp: datetime
    velocity_1h: float
    order_to_trade_ratio: float
    counterparty_risk: float
    self_trade_ratio: float
    ml_score: float
    rule_score: float
    hybrid_score: float
    risk_level: str
    is_anomaly: bool
    model_version: str
    explanations_json: dict[str, Any]
    features_json: dict[str, float]
    source: str
    is_simulated: bool = False
    simulation_session_id: str | None = None
    simulation_scenario: str | None = None
    created_at: datetime


class TransactionListResponse(BaseModel):
    total: int
    items: list[TransactionResponse]


class BatchRowError(BaseModel):
    row_number: int
    external_trade_id: str | None = None
    reason: str


class CsvUploadResponse(BaseModel):
    filename: str
    total_rows: int
    inserted_count: int
    skipped_duplicates: int
    failed_count: int
    anomaly_count: int
    errors: list[BatchRowError]
    results: list[TransactionResponse]
