from uuid import UUID
from datetime import datetime
from pydantic import BaseModel


class ExchangeBase(BaseModel):
    mic: str
    short_name: str
    full_name: str
    active: bool = True


class ExchangeCreate(ExchangeBase):
    pass


class ExchangeUpdate(BaseModel):
    mic: str | None = None
    short_name: str | None = None
    full_name: str | None = None
    active: bool | None = None


class ExchangeResponse(ExchangeBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
