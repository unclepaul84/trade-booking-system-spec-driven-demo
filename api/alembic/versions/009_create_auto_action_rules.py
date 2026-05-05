"""create auto_action_rules table

Revision ID: 009
Revises: 008
Create Date: 2026-05-05

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision: str = "009"
down_revision: Union[str, None] = "008"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "auto_action_rules",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("expression", sa.Text, nullable=False),
        sa.Column("action", sa.String(10), nullable=False),
        sa.Column("rejection_reason", sa.String(500), nullable=True),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("priority", sa.Integer, nullable=False, server_default="0"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("name", name="uq_auto_action_rules_name"),
        sa.CheckConstraint("action IN ('book', 'reject')", name="ck_auto_action_rules_action"),
    )
    op.create_index(
        "ix_auto_action_rules_eval_order",
        "auto_action_rules",
        ["is_active", "priority", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_auto_action_rules_eval_order", table_name="auto_action_rules")
    op.drop_table("auto_action_rules")
