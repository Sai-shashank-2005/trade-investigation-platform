"""Incremental surveillance rule trigger counter ORM model."""

from __future__ import annotations

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class RuleTriggerCount(Base):
    """Materialized global hit counts per deterministic surveillance rule code."""

    __tablename__ = "rule_trigger_counts"

    rule_code: Mapped[str] = mapped_column(String(64), primary_key=True)
    trigger_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
