"""Add rule_trigger_counts summary table and covering index for analytics overview.

Revision ID: 0002_analytics_summary
Revises: 0001_initial_schema
Create Date: 2026-12-06 16:30:00
"""

from __future__ import annotations

import json
from collections import Counter

import sqlalchemy as sa

from alembic import op

revision = "0002_analytics_summary"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "rule_trigger_counts",
        sa.Column("rule_code", sa.String(length=64), nullable=False),
        sa.Column("trigger_count", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("rule_code"),
    )
    op.create_index(
        "ix_transactions_analytics_cover",
        "transactions",
        ["risk_level", "is_anomaly", "hybrid_score"],
        unique=False,
    )

    # Backfill global rule counts from existing transactions cleanly
    conn = op.get_bind()
    counts: Counter[str] = Counter()
    rows = conn.execute(
        sa.text("SELECT explanations_json FROM transactions WHERE rule_score > 0")
    )
    for (raw_exp,) in rows:
        exp = json.loads(raw_exp) if isinstance(raw_exp, str) else (raw_exp or {})
        for rule in exp.get("triggered_rules", []):
            code = rule.get("code")
            if code:
                counts[str(code)] += 1

    if counts:
        conn.execute(
            sa.text(
                "INSERT INTO rule_trigger_counts (rule_code, trigger_count) "
                "VALUES (:code, :cnt)"
            ),
            [{"code": code, "cnt": int(cnt)} for code, cnt in counts.items()],
        )


def downgrade() -> None:
    op.drop_index("ix_transactions_analytics_cover", table_name="transactions")
    op.drop_table("rule_trigger_counts")
