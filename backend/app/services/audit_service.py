"""Audit trail recording and query service."""

from __future__ import annotations

from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.models.user import User


def record_audit_event(
    db: Session,
    actor: User | None,
    action: str,
    resource_type: str,
    resource_id: str,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    """Append an audit log entry to the current session."""
    entry = AuditLog(
        actor_id=actor.id if actor else None,
        actor_username=actor.username if actor else "system",
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        details_json=details or {},
    )
    db.add(entry)
    return entry


def list_audit_logs(db: Session, limit: int = 100, offset: int = 0) -> list[AuditLog]:
    """Return most recent audit log records."""
    stmt = (
        select(AuditLog)
        .order_by(desc(AuditLog.created_at), desc(AuditLog.id))
        .offset(offset)
        .limit(limit)
    )
    return list(db.scalars(stmt).all())
