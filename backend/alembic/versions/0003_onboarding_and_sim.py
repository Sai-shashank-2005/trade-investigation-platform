"""Add user onboarding persistence and transaction simulation isolation fields.

Revision ID: 0003_onboarding_and_sim
Revises: 0002_analytics_summary
Create Date: 2026-12-07 02:00:00
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "0003_onboarding_and_sim"
down_revision = "0002_analytics_summary"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "user_onboarding_states",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("role_snapshot", sa.String(length=16), nullable=False),
        sa.Column("onboarding_version", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("current_step", sa.Integer(), nullable=False),
        sa.Column("checklist_json", sa.JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id"),
    )
    op.create_index(
        "ix_user_onboarding_states_user_id",
        "user_onboarding_states",
        ["user_id"],
        unique=True,
    )

    op.add_column(
        "transactions",
        sa.Column("is_simulated", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column(
        "transactions",
        sa.Column("simulation_session_id", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "transactions",
        sa.Column("simulation_scenario", sa.String(length=32), nullable=True),
    )
    op.create_index("ix_transactions_is_simulated", "transactions", ["is_simulated"], unique=False)
    op.create_index(
        "ix_transactions_simulation_session_id",
        "transactions",
        ["simulation_session_id"],
        unique=False,
    )
    op.create_index(
        "ix_transactions_analytics_prod_cover",
        "transactions",
        ["is_simulated", "risk_level", "is_anomaly", "hybrid_score"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_transactions_analytics_prod_cover", table_name="transactions")
    op.drop_index("ix_transactions_simulation_session_id", table_name="transactions")
    op.drop_index("ix_transactions_is_simulated", table_name="transactions")
    with op.batch_alter_table("transactions") as batch_op:
        batch_op.drop_column("simulation_scenario")
        batch_op.drop_column("simulation_session_id")
        batch_op.drop_column("is_simulated")

    op.drop_index("ix_user_onboarding_states_user_id", table_name="user_onboarding_states")
    op.drop_table("user_onboarding_states")
