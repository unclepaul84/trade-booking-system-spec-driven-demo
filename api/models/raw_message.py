import uuid
from sqlalchemy import BigInteger, Column, DateTime, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from base import Base


class RawMessage(Base):
    __tablename__ = "raw_messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    received_at = Column(DateTime(timezone=True), nullable=False)
    kafka_topic = Column(String(255), nullable=False)
    kafka_partition = Column(Integer, nullable=False)
    kafka_offset = Column(BigInteger, nullable=False)
    raw_xml = Column(Text, nullable=False)
    parse_status = Column(String(20), nullable=False)
    parse_error_detail = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("kafka_topic", "kafka_partition", "kafka_offset", name="uq_raw_messages_offset"),
    )
