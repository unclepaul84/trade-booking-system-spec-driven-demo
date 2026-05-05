import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID

from base import Base


class AutoActionRule(Base):
    __tablename__ = "auto_action_rules"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    expression = Column(Text, nullable=False)
    action = Column(String(10), nullable=False)  # "book" or "reject"
    rejection_reason = Column(String(500), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    priority = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), nullable=True)


class AutoActionAuditLog(Base):
    __tablename__ = "auto_action_audit_log"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    rule_id = Column(
        UUID(as_uuid=True),
        ForeignKey("auto_action_rules.id", ondelete="SET NULL"),
        nullable=True,
    )
    rule_name = Column(String(100), nullable=False)
    trade_id = Column(
        UUID(as_uuid=True),
        ForeignKey("trades.id", ondelete="CASCADE"),
        nullable=False,
    )
    action_taken = Column(String(10), nullable=False)
    evaluated_context = Column(JSONB, nullable=False)
    rejection_reason = Column(String(500), nullable=True)
    fired_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
