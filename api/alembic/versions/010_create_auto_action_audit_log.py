"""create auto_action_audit_log table

Revision ID: 010
Revises: 009
Create Date: 2026-05-05

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision: str = "010"
down_revision: Union[str, None] = "009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "auto_action_audit_log",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "rule_id",
            UUID(as_uuid=True),
            sa.ForeignKey("auto_action_rules.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("rule_name", sa.String(100), nullable=False),
        sa.Column(
            "trade_id",
            UUID(as_uuid=True),
            sa.ForeignKey("trades.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("action_taken", sa.String(10), nullable=False),
        sa.Column("evaluated_context", JSONB, nullable=False),
        sa.Column("rejection_reason", sa.String(500), nullable=True),
        sa.Column(
            "fired_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_auto_action_audit_log_trade_id",
        "auto_action_audit_log",
        ["trade_id"],
    )
    op.create_index(
        "ix_auto_action_audit_log_rule_id",
        "auto_action_audit_log",
        ["rule_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_auto_action_audit_log_rule_id", table_name="auto_action_audit_log")
    op.drop_index("ix_auto_action_audit_log_trade_id", table_name="auto_action_audit_log")
    op.drop_table("auto_action_audit_log")
