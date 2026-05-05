from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, field_validator, model_validator


class AutoActionRuleCreate(BaseModel):
    name: str
    description: str | None = None
    expression: str
    action: str  # "book" or "reject"
    rejection_reason: str | None = None
    is_active: bool = True
    priority: int = 0

    @field_validator("action")
    @classmethod
    def validate_action(cls, v: str) -> str:
        if v not in ("book", "reject"):
            raise ValueError("action must be 'book' or 'reject'")
        return v

    @model_validator(mode="after")
    def rejection_reason_required_for_reject(self) -> AutoActionRuleCreate:
        if self.action == "reject" and not self.rejection_reason:
            raise ValueError("rejection_reason is required when action is 'reject'")
        return self


class AutoActionRuleUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    expression: str | None = None
    action: str | None = None
    rejection_reason: str | None = None
    is_active: bool | None = None
    priority: int | None = None

    @field_validator("action")
    @classmethod
    def validate_action(cls, v: str | None) -> str | None:
        if v is not None and v not in ("book", "reject"):
            raise ValueError("action must be 'book' or 'reject'")
        return v

    @model_validator(mode="after")
    def rejection_reason_required_for_reject(self) -> AutoActionRuleUpdate:
        if self.action == "reject" and not self.rejection_reason:
            raise ValueError("rejection_reason is required when action is 'reject'")
        return self


class AutoActionRuleRead(BaseModel):
    id: UUID
    name: str
    description: str | None
    expression: str
    action: str
    rejection_reason: str | None
    is_active: bool
    priority: int
    created_at: datetime
    updated_at: datetime | None

    model_config = {"from_attributes": True}


class ExpressionValidateRequest(BaseModel):
    expression: str


class ExpressionValidateResponse(BaseModel):
    valid: bool
    error: str | None = None
    detected_names: list[str] = []


class WhatIfTradeResult(BaseModel):
    trade_id: UUID
    action: str | None  # "book", "reject", or None (no match)
    matched: bool
    context: dict[str, Any]


class WhatIfTradesResponse(BaseModel):
    rule_id: UUID
    results: list[WhatIfTradeResult]


class WhatIfFIXMLResponse(BaseModel):
    rule_id: UUID
    action: str | None  # "book", "reject", or None (no match)
    matched: bool
    context: dict[str, Any]


class AuditLogEntryRead(BaseModel):
    id: UUID
    rule_id: UUID | None
    rule_name: str
    trade_id: UUID
    action_taken: str
    evaluated_context: dict[str, Any]
    rejection_reason: str | None
    fired_at: datetime

    model_config = {"from_attributes": True}
