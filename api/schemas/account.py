from uuid import UUID
from datetime import datetime
from pydantic import BaseModel


class AccountBase(BaseModel):
    account_id: str
    account_name: str | None = None
    account_type: str
    clearing_firm: str | None = None
    active: bool = True


class AccountCreate(AccountBase):
    pass


class AccountUpdate(BaseModel):
    account_id: str | None = None
    account_name: str | None = None
    account_type: str | None = None
    clearing_firm: str | None = None
    active: bool | None = None


class AccountResponse(AccountBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
