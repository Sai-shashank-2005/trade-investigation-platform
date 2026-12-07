"""Transaction ORM model."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Transaction(Base):
    """Analyzed trade transaction record with AI & rule risk scores."""

    __tablename__ = "transactions"
    __table_args__ = (
        Index(
            "ix_transactions_analytics_cover",
            "risk_level",
            "is_anomaly",
            "hybrid_score",
        ),
        Index(
            "ix_transactions_analytics_prod_cover",
            "is_simulated",
            "risk_level",
            "is_anomaly",
            "hybrid_score",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    external_trade_id: Mapped[str] = mapped_column(
        String(128), unique=True, index=True, nullable=False
    )
    account_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    symbol: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    asset_class: Mapped[str] = mapped_column(String(24), nullable=False, default="EQUITY")
    side: Mapped[str] = mapped_column(String(8), nullable=False)
    quantity: Mapped[float] = mapped_column(Float, nullable=False)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    reference_price: Mapped[float] = mapped_column(Float, nullable=False)
    notional_value: Mapped[float] = mapped_column(Float, nullable=False)
    counterparty: Mapped[str] = mapped_column(String(64), nullable=False, default="UNKNOWN")
    jurisdiction: Mapped[str] = mapped_column(String(16), nullable=False, default="US")
    trade_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), index=True, nullable=False
    )

    velocity_1h: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    order_to_trade_ratio: Mapped[float] = mapped_column(Float, nullable=False, default=1.2)
    counterparty_risk: Mapped[float] = mapped_column(Float, nullable=False, default=0.15)
    self_trade_ratio: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    ml_score: Mapped[float] = mapped_column(Float, nullable=False)
    rule_score: Mapped[float] = mapped_column(Float, nullable=False)
    hybrid_score: Mapped[float] = mapped_column(Float, index=True, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(16), index=True, nullable=False)
    is_anomaly: Mapped[bool] = mapped_column(Boolean, index=True, nullable=False)
    model_version: Mapped[str] = mapped_column(String(32), nullable=False)
    explanations_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    features_json: Mapped[dict[str, float]] = mapped_column(JSON, nullable=False)

    source: Mapped[str] = mapped_column(String(16), index=True, nullable=False, default="live")
    is_simulated: Mapped[bool] = mapped_column(Boolean, index=True, nullable=False, default=False)
    simulation_session_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    simulation_scenario: Mapped[str | None] = mapped_column(String(32), nullable=True)
    ingested_by_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        index=True,
        nullable=False,
        default=lambda: datetime.now(UTC),
    )
