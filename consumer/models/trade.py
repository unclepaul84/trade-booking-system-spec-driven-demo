# Kept in sync with api/models/ — update both when schema changes
import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import BigInteger, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import JSONB, UUID

from database import Base


class Trade(Base):
    __tablename__ = "trades"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    raw_message_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("raw_messages.id"), nullable=True)
    source: Mapped[str] = mapped_column(String(10), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    report_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    exec_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    cl_ord_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    occ_symbol: Mapped[str | None] = mapped_column(String(21), nullable=True)
    option_series_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("option_series.id"), nullable=True)
    side: Mapped[str | None] = mapped_column(String(20), nullable=True)
    contra_side: Mapped[str | None] = mapped_column(String(20), nullable=True)
    contra_account_ref: Mapped[str | None] = mapped_column(String(50), nullable=True)
    contra_account_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=True)
    quantity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    price: Mapped[Decimal | None] = mapped_column(Numeric(12, 4), nullable=True)
    trade_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    account_ref: Mapped[str | None] = mapped_column(String(50), nullable=True)
    account_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=True)
    exchange_mic: Mapped[str | None] = mapped_column(String(4), nullable=True)
    validation_errors: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    duplicate_of_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("trades.id"), nullable=True)
    booked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
