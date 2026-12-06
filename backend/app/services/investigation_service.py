"""Investigation workflow service."""

from __future__ import annotations

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.investigation import Investigation
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.investigation import InvestigationCreateRequest, InvestigationUpdateRequest
from app.services.audit_service import record_audit_event


class NotFoundError(Exception):
    """Raised when a target record does not exist."""


def list_investigations(
    db: Session,
    status: str | None = None,
    priority: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[Investigation]:
    filters = []
    if status:
        filters.append(Investigation.status == status)
    if priority:
        filters.append(Investigation.priority == priority)

    stmt = (
        select(Investigation)
        .where(*filters)
        .order_by(desc(Investigation.updated_at), desc(Investigation.id))
        .offset(offset)
        .limit(limit)
    )
    return list(db.scalars(stmt).all())


def create_investigation(
    db: Session,
    payload: InvestigationCreateRequest,
    actor: User,
) -> Investigation:
    txn = db.get(Transaction, payload.transaction_id)
    if txn is None:
        raise NotFoundError(f"Transaction {payload.transaction_id} not found")

    if payload.assigned_to_id is not None and db.get(User, payload.assigned_to_id) is None:
        raise NotFoundError(f"Assignee user {payload.assigned_to_id} not found")

    inv = Investigation(
        transaction_id=payload.transaction_id,
        status="open",
        priority=payload.priority,
        title=payload.title.strip(),
        notes=payload.notes.strip(),
        assigned_to_id=payload.assigned_to_id,
        created_by_id=actor.id,
    )
    db.add(inv)
    db.flush()
    record_audit_event(
        db,
        actor,
        "INVESTIGATION_CREATED",
        "investigation",
        str(inv.id),
        {"transaction_id": inv.transaction_id, "priority": inv.priority},
    )
    db.commit()
    db.refresh(inv)
    return inv


def update_investigation(
    db: Session,
    investigation_id: int,
    payload: InvestigationUpdateRequest,
    actor: User,
) -> Investigation:
    inv = db.get(Investigation, investigation_id)
    if inv is None:
        raise NotFoundError(f"Investigation {investigation_id} not found")

    changes: dict[str, object] = {}
    if payload.status is not None:
        inv.status = payload.status
        changes["status"] = payload.status
    if payload.priority is not None:
        inv.priority = payload.priority
        changes["priority"] = payload.priority
    if payload.notes is not None:
        inv.notes = payload.notes.strip()
        changes["notes_updated"] = True
    if payload.assigned_to_id is not None:
        if db.get(User, payload.assigned_to_id) is None:
            raise NotFoundError(f"Assignee user {payload.assigned_to_id} not found")
        inv.assigned_to_id = payload.assigned_to_id
        changes["assigned_to_id"] = payload.assigned_to_id

    record_audit_event(
        db,
        actor,
        "INVESTIGATION_UPDATED",
        "investigation",
        str(inv.id),
        changes,
    )
    db.commit()
    db.refresh(inv)
    return inv
