"""Raw messages router — list (no raw_xml) and detail (with raw_xml)."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models.raw_message import RawMessage
from schemas.raw_message import RawMessageDetail, RawMessageListItem

from dependencies import ListParams, parse_list_params

router = APIRouter(prefix="/api/raw-messages", tags=["raw-messages"])


class RawMessageListItemWithTrade(RawMessageListItem):
    trade_id: UUID | None = None


@router.get("", response_model=list[RawMessageListItemWithTrade])
async def list_raw_messages(
    response: Response,
    params: ListParams = Depends(parse_list_params),
    db: AsyncSession = Depends(get_db),
):
    f = params.filters
    parse_status = f.get("parse_status")
    received_at_from = f.get("received_at_from")
    received_at_to = f.get("received_at_to")

    stmt = select(RawMessage)
    if parse_status:
        stmt = stmt.where(RawMessage.parse_status == parse_status)
    if received_at_from:
        stmt = stmt.where(RawMessage.received_at >= received_at_from)
    if received_at_to:
        stmt = stmt.where(RawMessage.received_at <= received_at_to)

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar_one()
    response.headers["X-Total-Count"] = str(total)
    response.headers["Access-Control-Expose-Headers"] = "X-Total-Count"

    col = getattr(RawMessage, params.sort_field, RawMessage.received_at)
    stmt = stmt.order_by(col.desc() if params.sort_dir == "DESC" else col.asc())
    stmt = stmt.offset(params.offset).limit(params.limit)
    rows = (await db.execute(stmt)).scalars().all()

    # Compute trade_id for each raw message
    result = []
    for row in rows:
        trade_row = (await db.execute(
            text("SELECT id FROM trades WHERE raw_message_id = :rid LIMIT 1"),
            {"rid": row.id},
        )).fetchone()
        item = RawMessageListItemWithTrade.model_validate(row)
        item.trade_id = trade_row[0] if trade_row else None
        result.append(item)
    return result


class RawMessageDetailWithTrade(RawMessageDetail):
    trade_id: UUID | None = None


@router.get("/{message_id}", response_model=RawMessageDetailWithTrade)
async def get_raw_message(message_id: UUID, db: AsyncSession = Depends(get_db)):
    row = await db.get(RawMessage, message_id)
    if not row:
        raise HTTPException(status_code=404, detail="Raw message not found")
    trade_row = (await db.execute(
        text("SELECT id FROM trades WHERE raw_message_id = :rid LIMIT 1"),
        {"rid": row.id},
    )).fetchone()
    item = RawMessageDetailWithTrade.model_validate(row)
    item.trade_id = trade_row[0] if trade_row else None
    return item
