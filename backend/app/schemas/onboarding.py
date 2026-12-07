"""Schemas for per-user role-based onboarding state and checklist tracking."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

OnboardingStatus = Literal["NOT_STARTED", "IN_PROGRESS", "COMPLETED", "SKIPPED"]


class OnboardingChecklistItemDef(BaseModel):
    id: str
    title: str
    description: str
    target_tab: str
    tour_id: str | None = None


class OnboardingStateResponse(BaseModel):
    user_id: int
    username: str
    role: Literal["viewer", "analyst", "admin"]
    onboarding_version: str
    status: OnboardingStatus
    current_step: int
    role_changed: bool = False
    checklist: dict[str, bool]
    checklist_items: list[OnboardingChecklistItemDef]
    updated_at: datetime


class OnboardingUpdateRequest(BaseModel):
    status: OnboardingStatus | None = None
    current_step: int | None = Field(default=None, ge=0, le=50)
    complete_checklist_item: str | None = Field(default=None, max_length=64)
    checklist_dismissed: bool | None = None
    reset: bool = False
