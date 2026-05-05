import uuid
from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.dialects.postgresql import UUID
from base import Base


class OptionSeries(Base):
    __tablename__ = "option_series"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    occ_symbol = Column(String(21), unique=True, nullable=False)
    underlying_id = Column(UUID(as_uuid=True), ForeignKey("underlyings.id"), nullable=False)
    put_call = Column(String(1), nullable=False)
    strike_price = Column(Numeric(12, 4), nullable=False)
    expiration_date = Column(Date, nullable=False)
    lot_size = Column(Integer, nullable=False, default=100)
    listed_exchange_id = Column(UUID(as_uuid=True), ForeignKey("exchanges.id"), nullable=False)
    active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
