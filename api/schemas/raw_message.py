from uuid import UUID
from datetime import datetime
from pydantic import BaseModel


class RawMessageListItem(BaseModel):
    """Shape returned in list responses — excludes raw_xml for performance."""
    id: UUID
    received_at: datetime
    kafka_topic: str | None
    kafka_partition: int | None
    kafka_offset: int | None
    parse_status: str
    parse_error_detail: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class RawMessageDetail(RawMessageListItem):
    """Full shape returned in detail/show responses — includes raw_xml."""
    raw_xml: str
