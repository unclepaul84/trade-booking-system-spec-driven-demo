"""create option_series

Revision ID: 003
Revises: 002
Create Date: 2026-05-04

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "option_series",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("occ_symbol", sa.String(21), nullable=False, unique=True),
        sa.Column("underlying_id", UUID(as_uuid=True), sa.ForeignKey("underlyings.id"), nullable=False),
        sa.Column("put_call", sa.String(1), nullable=False),
        sa.Column("strike_price", sa.Numeric(12, 4), nullable=False),
        sa.Column("expiration_date", sa.Date, nullable=False),
        sa.Column("lot_size", sa.Integer, nullable=False, server_default=sa.text("100")),
        sa.Column("listed_exchange_id", UUID(as_uuid=True), sa.ForeignKey("exchanges.id"), nullable=False),
        sa.Column("active", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )


def downgrade() -> None:
    op.drop_table("option_series")
