import re
from uuid import UUID
from datetime import date, datetime
from decimal import Decimal
from pydantic import BaseModel, field_validator

OCC_SYMBOL_RE = re.compile(r"^[A-Z]{1,6}\s*\d{6}[CP]\d{8}$")


class OptionSeriesBase(BaseModel):
    occ_symbol: str
    underlying_id: UUID
    put_call: str
    strike_price: Decimal
    expiration_date: date
    lot_size: int = 100
    listed_exchange_id: UUID
    active: bool = True

    @field_validator("occ_symbol")
    @classmethod
    def validate_occ_symbol(cls, v: str) -> str:
        if not OCC_SYMBOL_RE.match(v):
            raise ValueError(
                "occ_symbol must match OCC format: 1–6 uppercase letters, "
                "6-digit date, P/C, 8-digit strike (e.g. AAPL  240119C00150000)"
            )
        return v

    @field_validator("put_call")
    @classmethod
    def validate_put_call(cls, v: str) -> str:
        if v not in ("P", "C"):
            raise ValueError("put_call must be 'P' or 'C'")
        return v


class OptionSeriesCreate(OptionSeriesBase):
    pass


class OptionSeriesUpdate(BaseModel):
    occ_symbol: str | None = None
    underlying_id: UUID | None = None
    put_call: str | None = None
    strike_price: Decimal | None = None
    expiration_date: date | None = None
    lot_size: int | None = None
    listed_exchange_id: UUID | None = None
    active: bool | None = None

    @field_validator("occ_symbol")
    @classmethod
    def validate_occ_symbol(cls, v: str | None) -> str | None:
        if v is not None and not OCC_SYMBOL_RE.match(v):
            raise ValueError(
                "occ_symbol must match OCC format: 1–6 uppercase letters, "
                "6-digit date, P/C, 8-digit strike"
            )
        return v


class OptionSeriesResponse(OptionSeriesBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
