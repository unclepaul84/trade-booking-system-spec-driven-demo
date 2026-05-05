from uuid import UUID
from datetime import datetime
from pydantic import BaseModel


class UnderlyingBase(BaseModel):
    symbol: str
    description: str | None = None
    primary_exchange_id: UUID | None = None
    active: bool = True


class UnderlyingCreate(UnderlyingBase):
    pass


class UnderlyingUpdate(BaseModel):
    symbol: str | None = None
    description: str | None = None
    primary_exchange_id: UUID | None = None
    active: bool | None = None


class UnderlyingResponse(UnderlyingBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
