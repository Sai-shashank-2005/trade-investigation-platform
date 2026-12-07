"""Role-based onboarding persistence and checklist definitions."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.user_onboarding import UserOnboardingState
from app.schemas.onboarding import OnboardingChecklistItemDef, OnboardingUpdateRequest
from app.services.audit_service import record_audit_event

ONBOARDING_VERSION = "1.0"

ROLE_CHECKLISTS: dict[str, list[OnboardingChecklistItemDef]] = {
    "viewer": [
        OnboardingChecklistItemDef(
            id="viewer_overview",
            title="Understand surveillance KPIs",
            description="Inspect analyzed trade counts, anomaly rate, and risk buckets.",
            target_tab="overview",
            tour_id="viewer_overview",
        ),
        OnboardingChecklistItemDef(
            id="viewer_transactions",
            title="Filter transaction history",
            description="Filter trades by risk level, anomaly flag, or symbol search.",
            target_tab="transactions",
            tour_id="viewer_transactions",
        ),
        OnboardingChecklistItemDef(
            id="viewer_explanation",
            title="Inspect a risk explanation",
            description="Open a trade detail modal to inspect ML vs. rule attribution.",
            target_tab="transactions",
            tour_id="viewer_explanation",
        ),
        OnboardingChecklistItemDef(
            id="viewer_investigations",
            title="Review investigation cases",
            description="Check open and escalated compliance cases (read-only).",
            target_tab="investigations",
            tour_id="viewer_investigations",
        ),
        OnboardingChecklistItemDef(
            id="viewer_test_lab_schema",
            title="Inspect Test Lab CSV schema",
            description="Review required CSV columns and download a synthetic sample.",
            target_tab="test_lab",
            tour_id="viewer_test_lab",
        ),
    ],
    "analyst": [
        OnboardingChecklistItemDef(
            id="analyst_overview",
            title="Review surveillance dashboard",
            description="Check production anomaly KPIs, rule frequencies, and model baseline.",
            target_tab="overview",
            tour_id="analyst_overview",
        ),
        OnboardingChecklistItemDef(
            id="analyst_test_lab",
            title="Upload a Test Lab CSV dataset",
            description="Download a synthetic CSV sample and validate it through the pipeline.",
            target_tab="test_lab",
            tour_id="analyst_test_lab",
        ),
        OnboardingChecklistItemDef(
            id="analyst_simulator",
            title="Run a live trade simulation",
            description="Stream isolated synthetic trades through real AI scoring.",
            target_tab="simulator",
            tour_id="analyst_simulator",
        ),
        OnboardingChecklistItemDef(
            id="analyst_inspect_escalate",
            title="Inspect & escalate an anomaly",
            description="Review feature outliers and open an investigation case.",
            target_tab="transactions",
            tour_id="analyst_transactions",
        ),
        OnboardingChecklistItemDef(
            id="analyst_case_lifecycle",
            title="Update investigation & check audit trail",
            description="Transition case status and confirm audit log recording.",
            target_tab="investigations",
            tour_id="analyst_investigations",
        ),
    ],
    "admin": [
        OnboardingChecklistItemDef(
            id="admin_overview",
            title="Inspect system & model overview",
            description="Verify model version, production KPIs, and security posture.",
            target_tab="overview",
            tour_id="admin_overview",
        ),
        OnboardingChecklistItemDef(
            id="admin_users_roles",
            title="Review user roster & RBAC roles",
            description="Inspect active viewer, analyst, and admin accounts.",
            target_tab="admin",
            tour_id="admin_console",
        ),
        OnboardingChecklistItemDef(
            id="admin_config_security",
            title="Review runtime & rate-limit posture",
            description="Check login rate-limit and simulation isolation safeguards.",
            target_tab="admin",
            tour_id="admin_console",
        ),
        OnboardingChecklistItemDef(
            id="admin_audit_logs",
            title="Audit operator activity logs",
            description="Inspect recent authentication, upload, and case events.",
            target_tab="investigations",
            tour_id="admin_audit",
        ),
    ],
}


def get_checklist_items_for_role(role: str) -> list[OnboardingChecklistItemDef]:
    return ROLE_CHECKLISTS.get(role, ROLE_CHECKLISTS["viewer"])


def get_or_init_onboarding(db: Session, user: User) -> tuple[UserOnboardingState, bool]:
    """Fetch user onboarding state, initializing or detecting authoritative role changes."""
    row = db.scalar(select(UserOnboardingState).where(UserOnboardingState.user_id == user.id))
    role_changed = False
    if row is None:
        row = UserOnboardingState(
            user_id=user.id,
            role_snapshot=user.role,
            onboarding_version=ONBOARDING_VERSION,
            status="NOT_STARTED",
            current_step=0,
            checklist_json={},
            updated_at=datetime.now(UTC),
        )
        db.add(row)
        try:
            db.commit()
            db.refresh(row)
        except IntegrityError:
            db.rollback()
            row = db.scalar(
                select(UserOnboardingState).where(UserOnboardingState.user_id == user.id)
            )
            if row is None:
                raise
    elif row.role_snapshot != user.role:
        role_changed = True
        row.role_snapshot = user.role
        row.status = "NOT_STARTED"
        row.current_step = 0
        row.checklist_json = {}
        row.updated_at = datetime.now(UTC)
        db.commit()
        db.refresh(row)
    return row, role_changed


def update_onboarding_state(
    db: Session, user: User, payload: OnboardingUpdateRequest
) -> UserOnboardingState:
    """Update onboarding lifecycle, step cursor, or checklist progress for the current user."""
    row, _ = get_or_init_onboarding(db, user)
    valid_item_ids = {item.id for item in get_checklist_items_for_role(user.role)}
    checklist = dict(row.checklist_json or {})

    if payload.reset:
        row.status = "NOT_STARTED"
        row.current_step = 0
        row.role_snapshot = user.role
        row.onboarding_version = ONBOARDING_VERSION
        checklist.pop("__dismissed__", None)
    else:
        if payload.status is not None:
            row.status = payload.status
        if payload.current_step is not None:
            row.current_step = payload.current_step
        if payload.complete_checklist_item and payload.complete_checklist_item in valid_item_ids:
            checklist[payload.complete_checklist_item] = True
        if payload.checklist_dismissed is not None:
            checklist["__dismissed__"] = payload.checklist_dismissed

    row.checklist_json = checklist
    row.updated_at = datetime.now(UTC)

    if payload.status in {"COMPLETED", "SKIPPED"}:
        record_audit_event(
            db,
            user,
            f"ONBOARDING_{payload.status}",
            "onboarding",
            str(user.id),
            {"role": user.role, "version": ONBOARDING_VERSION},
        )

    db.commit()
    db.refresh(row)
    return row
