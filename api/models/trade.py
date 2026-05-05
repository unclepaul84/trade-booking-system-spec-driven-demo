import uuid
from sqlalchemy import Column, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from base import Base


class Trade(Base):
    __tablename__ = "trades"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    raw_message_id = Column(UUID(as_uuid=True), ForeignKey("raw_messages.id"), nullable=True)
    source = Column(String(10), nullable=False)
    status = Column(String(20), nullable=False)
    report_id = Column(String(64), nullable=True)
    exec_id = Column(String(64), nullable=True)
    cl_ord_id = Column(String(64), nullable=True)
    occ_symbol = Column(String(21), nullable=True)
    option_series_id = Column(UUID(as_uuid=True), ForeignKey("option_series.id"), nullable=True)
    side = Column(String(20), nullable=True)
    contra_side = Column(String(20), nullable=True)
    contra_account_ref = Column(String(50), nullable=True)
    contra_account_id = Column(UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=True)
    quantity = Column(Integer, nullable=True)
    price = Column(Numeric(12, 4), nullable=True)
    trade_date = Column(Date, nullable=True)
    account_ref = Column(String(50), nullable=True)
    account_id = Column(UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=True)
    exchange_mic = Column(String(4), nullable=True)
    validation_errors = Column(JSONB, nullable=True)
    rejection_reason = Column(Text, nullable=True)
    duplicate_of_id = Column(UUID(as_uuid=True), ForeignKey("trades.id"), nullable=True)
    booked_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
