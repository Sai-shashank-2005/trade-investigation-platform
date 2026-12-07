"""Schemas for bounded, isolated live trade simulation streaming."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

SimulationScenario = Literal[
    "normal",
    "high_frequency",
    "unusual_amounts",
    "repeated_patterns",
    "structuring",
    "mixed",
]

SimulationStatus = Literal["running", "paused", "stopped", "completed"]


class SimulationStartRequest(BaseModel):
    scenario: SimulationScenario = "mixed"
    total_count: int = Field(default=20, ge=1, le=150)
    interval_ms: int = Field(default=650, ge=250, le=3000)
    seed: int = Field(default=2026, ge=1, le=999999)


class SimulationEvent(BaseModel):
    seq: int
    session_id: str
    transaction_id: int | None = None
    external_trade_id: str
    account_id: str
    symbol: str
    asset_class: str
    side: str
    quantity: float
    price: float
    notional_value: float
    stage: Literal["received", "validated", "processing", "analyzed", "flagged", "rejected"]
    hybrid_score: float | None = None
    ml_score: float | None = None
    rule_score: float | None = None
    risk_level: str | None = None
    is_anomaly: bool = False
    explanation_summary: str | None = None
    timestamp: str


class SimulationSessionResponse(BaseModel):
    session_id: str
    owner_id: int
    owner_username: str
    scenario: SimulationScenario
    status: SimulationStatus
    total_count: int
    interval_ms: int
    processed_count: int
    flagged_count: int
    normal_count: int
    rejected_count: int
    throughput_tps: float
    score_histogram: dict[str, int]
    recent_events: list[SimulationEvent]
    started_at: datetime
    updated_at: datetime


class SimulationResetResponse(BaseModel):
    stopped_sessions: int
    deleted_transactions: int
    deleted_investigations: int
    production_rows_untouched: bool = True
    details: dict[str, Any] = Field(default_factory=dict)
