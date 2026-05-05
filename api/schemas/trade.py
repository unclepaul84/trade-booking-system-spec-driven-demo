from uuid import UUID
from datetime import date, datetime
from decimal import Decimal
from pydantic import BaseModel


class TradeCreate(BaseModel):
    occ_symbol: str | None = None
    side: str | None = None
    contra_side: str | None = None
    contra_account_ref: str | None = None
    quantity: int | None = None
    price: Decimal | None = None
    trade_date: date | None = None
    account_ref: str | None = None
    exchange_mic: str | None = None


class TradeUpdate(BaseModel):
    occ_symbol: str | None = None
    side: str | None = None
    contra_side: str | None = None
    contra_account_ref: str | None = None
    quantity: int | None = None
    price: Decimal | None = None
    trade_date: date | None = None
    account_ref: str | None = None
    exchange_mic: str | None = None


class TradeReject(BaseModel):
    rejection_reason: str


class TradeListItem(BaseModel):
    id: UUID
    raw_message_id: UUID | None
    source: str
    status: str
    report_id: str | None
    exec_id: str | None
    cl_ord_id: str | None
    occ_symbol: str | None
    option_series_id: UUID | None
    side: str | None
    contra_side: str | None
    contra_account_ref: str | None
    contra_account_id: UUID | None
    quantity: int | None
    price: Decimal | None
    trade_date: date | None
    account_ref: str | None
    account_id: UUID | None
    exchange_mic: str | None
    rejection_reason: str | None
    duplicate_of_id: UUID | None
    booked_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TradeResponse(TradeListItem):
    validation_errors: list[str] | None = None


class TradeCounts(BaseModel):
    PARSE_ERROR: int = 0
    VALIDATION_FAILED: int = 0
    PENDING_BOOKING: int = 0
    BOOKED: int = 0
    REJECTED: int = 0
    DUPLICATE: int = 0
