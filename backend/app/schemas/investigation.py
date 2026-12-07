"""Investigation schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class InvestigationCreateRequest(BaseModel):
    transaction_id: int = Field(gt=0)
    priority: Literal["low", "medium", "high", "critical"] = "high"
    title: str = Field(min_length=3, max_length=200)
    notes: str = Field(default="", max_length=4000)
    assigned_to_id: int | None = Field(default=None, gt=0)


class InvestigationUpdateRequest(BaseModel):
    status: (
        Literal[
            "open",
            "in_review",
            "escalated",
            "resolved_confirmed",
            "resolved_false_positive",
        ]
        | None
    ) = None
    priority: Literal["low", "medium", "high", "critical"] | None = None
    notes: str | None = Field(default=None, max_length=4000)
    assigned_to_id: int | None = Field(default=None, gt=0)


class InvestigationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    transaction_id: int
    status: str
    priority: str
    title: str
    notes: str
    assigned_to_id: int | None
    created_by_id: int | None
    is_simulated: bool = False
    created_at: datetime
    updated_at: datetime
