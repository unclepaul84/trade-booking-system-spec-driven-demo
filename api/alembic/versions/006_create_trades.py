"""create trades

Revision ID: 006
Revises: 005
Create Date: 2026-05-04

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision: str = "006"
down_revision: Union[str, None] = "005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "trades",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("raw_message_id", UUID(as_uuid=True), sa.ForeignKey("raw_messages.id"), nullable=True),
        sa.Column("source", sa.String(10), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("report_id", sa.String(64), nullable=True),
        sa.Column("exec_id", sa.String(64), nullable=True),
        sa.Column("cl_ord_id", sa.String(64), nullable=True),
        sa.Column("occ_symbol", sa.String(21), nullable=True),
        sa.Column("option_series_id", UUID(as_uuid=True), sa.ForeignKey("option_series.id"), nullable=True),
        sa.Column("side", sa.String(20), nullable=True),
        sa.Column("quantity", sa.Integer, nullable=True),
        sa.Column("price", sa.Numeric(12, 4), nullable=True),
        sa.Column("trade_date", sa.Date, nullable=True),
        sa.Column("account_ref", sa.String(50), nullable=True),
        sa.Column("account_id", UUID(as_uuid=True), sa.ForeignKey("accounts.id"), nullable=True),
        sa.Column("exchange_mic", sa.String(4), nullable=True),
        sa.Column("validation_errors", JSONB, nullable=True),
        sa.Column("rejection_reason", sa.Text, nullable=True),
        sa.Column("duplicate_of_id", UUID(as_uuid=True), sa.ForeignKey("trades.id"), nullable=True),
        sa.Column("booked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )


def downgrade() -> None:
    op.drop_table("trades")
