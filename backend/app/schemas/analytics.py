"""Analytics overview and audit log schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class RiskBucketCount(BaseModel):
    risk_level: str
    count: int


class RuleFrequency(BaseModel):
    code: str
    count: int


class AnalyticsOverviewResponse(BaseModel):
    total_transactions: int
    anomaly_count: int
    anomaly_rate: float
    avg_hybrid_score: float
    open_investigations: int
    risk_distribution: list[RiskBucketCount]
    top_triggered_rules: list[RuleFrequency]
    model_metadata: dict[str, Any]
    evaluation_summary: dict[str, Any]


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor_id: int | None
    actor_username: str
    action: str
    resource_type: str
    resource_id: str
    details_json: dict[str, Any]
    created_at: datetime
