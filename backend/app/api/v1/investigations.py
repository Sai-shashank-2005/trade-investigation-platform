"""Investigation case management routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.user import User
from app.schemas.investigation import (
    InvestigationCreateRequest,
    InvestigationResponse,
    InvestigationUpdateRequest,
)
from app.services.investigation_service import (
    NotFoundError,
    create_investigation,
    list_investigations,
    update_investigation,
)

router = APIRouter(prefix="/investigations", tags=["investigations"])


@router.get("", response_model=list[InvestigationResponse])
def get_investigations(
    status_filter: str | None = Query(default=None, alias="status"),
    priority: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _user: User = Depends(require_roles("viewer", "analyst", "admin")),
    db: Session = Depends(get_db),
) -> list[InvestigationResponse]:
    """List investigation cases."""
    items = list_investigations(
        db,
        status=status_filter,
        priority=priority,
        limit=limit,
        offset=offset,
    )
    return [InvestigationResponse.model_validate(item) for item in items]


@router.post("", response_model=InvestigationResponse, status_code=status.HTTP_201_CREATED)
def post_investigation(
    payload: InvestigationCreateRequest,
    actor: User = Depends(require_roles("analyst", "admin")),
    db: Session = Depends(get_db),
) -> InvestigationResponse:
    """Create a new investigation case linked to a transaction."""
    try:
        inv = create_investigation(db, payload, actor=actor)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return InvestigationResponse.model_validate(inv)


@router.patch("/{investigation_id}", response_model=InvestigationResponse)
def patch_investigation(
    investigation_id: int,
    payload: InvestigationUpdateRequest,
    actor: User = Depends(require_roles("analyst", "admin")),
    db: Session = Depends(get_db),
) -> InvestigationResponse:
    """Update investigation status, priority, notes, or assignee."""
    try:
        inv = update_investigation(db, investigation_id, payload, actor=actor)
    except NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return InvestigationResponse.model_validate(inv)
