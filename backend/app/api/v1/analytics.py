"""Analytics overview and audit log routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.user import User
from app.schemas.analytics import AnalyticsOverviewResponse, AuditLogResponse
from app.services.analytics_service import get_analytics_overview
from app.services.audit_service import list_audit_logs

router = APIRouter(tags=["analytics"])


@router.get("/analytics/overview", response_model=AnalyticsOverviewResponse)
def analytics_overview(
    _user: User = Depends(require_roles("viewer", "analyst", "admin")),
    db: Session = Depends(get_db),
) -> AnalyticsOverviewResponse:
    """Return dashboard KPIs, risk distribution, and model evaluation metrics."""
    data = get_analytics_overview(db)
    return AnalyticsOverviewResponse(**data)


@router.get("/audit-logs", response_model=list[AuditLogResponse])
def get_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    _user: User = Depends(require_roles("analyst", "admin")),
    db: Session = Depends(get_db),
) -> list[AuditLogResponse]:
    """Return recent audit trail records (analyst/admin only)."""
    logs = list_audit_logs(db, limit=limit, offset=offset)
    return [AuditLogResponse.model_validate(log) for log in logs]
