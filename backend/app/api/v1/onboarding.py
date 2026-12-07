"""Per-user onboarding status and checklist API routes."""

from __future__ import annotations

from typing import Literal, cast

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.user import User
from app.schemas.onboarding import (
    OnboardingStateResponse,
    OnboardingStatus,
    OnboardingUpdateRequest,
)
from app.services.onboarding_service import (
    get_checklist_items_for_role,
    get_or_init_onboarding,
    update_onboarding_state,
)

router = APIRouter(prefix="/onboarding", tags=["onboarding"])


@router.get("/status", response_model=OnboardingStateResponse)
def get_onboarding_status(
    current_user: User = Depends(require_roles("viewer", "analyst", "admin")),
    db: Session = Depends(get_db),
) -> OnboardingStateResponse:
    """Return authoritative role-scoped onboarding status for the signed-in user."""
    state, role_changed = get_or_init_onboarding(db, current_user)
    role_val = cast(Literal["viewer", "analyst", "admin"], current_user.role)
    return OnboardingStateResponse(
        user_id=current_user.id,
        username=current_user.username,
        role=role_val,
        onboarding_version=state.onboarding_version,
        status=cast(OnboardingStatus, state.status),
        current_step=state.current_step,
        role_changed=role_changed,
        checklist={str(k): bool(v) for k, v in (state.checklist_json or {}).items()},
        checklist_items=get_checklist_items_for_role(current_user.role),
        updated_at=state.updated_at,
    )


@router.patch("/status", response_model=OnboardingStateResponse)
def patch_onboarding_status(
    payload: OnboardingUpdateRequest,
    current_user: User = Depends(require_roles("viewer", "analyst", "admin")),
    db: Session = Depends(get_db),
) -> OnboardingStateResponse:
    """Persist onboarding state, step cursor, skip/complete action, or checklist items."""
    state = update_onboarding_state(db, current_user, payload)
    role_val = cast(Literal["viewer", "analyst", "admin"], current_user.role)
    return OnboardingStateResponse(
        user_id=current_user.id,
        username=current_user.username,
        role=role_val,
        onboarding_version=state.onboarding_version,
        status=cast(OnboardingStatus, state.status),
        current_step=state.current_step,
        role_changed=False,
        checklist={str(k): bool(v) for k, v in (state.checklist_json or {}).items()},
        checklist_items=get_checklist_items_for_role(current_user.role),
        updated_at=state.updated_at,
    )
