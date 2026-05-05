"""add contra side fields to trades

Revision ID: 008
Revises: 007
Create Date: 2026-05-05

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision: str = "008"
down_revision: Union[str, None] = "007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("trades", sa.Column("contra_side", sa.String(20), nullable=True))
    op.add_column("trades", sa.Column("contra_account_ref", sa.String(50), nullable=True))
    op.add_column(
        "trades",
        sa.Column(
            "contra_account_id",
            UUID(as_uuid=True),
            sa.ForeignKey("accounts.id"),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("trades", "contra_account_id")
    op.drop_column("trades", "contra_account_ref")
    op.drop_column("trades", "contra_side")
