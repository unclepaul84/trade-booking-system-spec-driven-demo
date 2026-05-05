"""Trade business logic — book, reject, revalidate, update fields."""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from models.trade import Trade


async def _run_validation_sync(trade_fields: dict, db: AsyncSession) -> list[str]:
    """Run synchronous validation inside a threadpool to avoid blocking the event loop."""
    import asyncio
    from asyncio import get_event_loop
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    import os

    # Use sync engine for validation (validation.py expects sync session)
    sync_url = os.environ["DATABASE_URL"].replace("+asyncpg", "+psycopg2")

    def _run():
        from sqlalchemy import create_engine
        from sqlalchemy.orm import Session
        from validation import validate_trade
        engine = create_engine(sync_url)
        with Session(engine) as session:
            return validate_trade(trade_fields, session)

    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _run)


async def book_trade(trade_id: UUID, db: AsyncSession) -> Trade:
    obj = await db.get(Trade, trade_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Trade not found")
    if obj.status != "PENDING_BOOKING":
        raise HTTPException(
            status_code=409,
            detail=f"Cannot book trade with status '{obj.status}' — must be PENDING_BOOKING",
        )
    obj.status = "BOOKED"
    obj.booked_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(obj)
    return obj


async def reject_trade(trade_id: UUID, rejection_reason: str, db: AsyncSession) -> Trade:
    obj = await db.get(Trade, trade_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Trade not found")
    if obj.status == "DUPLICATE":
        raise HTTPException(status_code=409, detail="Cannot reject a DUPLICATE trade")
    obj.status = "REJECTED"
    obj.rejection_reason = rejection_reason
    await db.commit()
    await db.refresh(obj)
    return obj


async def revalidate_trade(trade_id: UUID, db: AsyncSession) -> Trade:
    obj = await db.get(Trade, trade_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Trade not found")

    trade_fields = {
        "occ_symbol": obj.occ_symbol,
        "account_ref": obj.account_ref,
        "contra_account_ref": obj.contra_account_ref,
        "exchange_mic": obj.exchange_mic,
        "side": obj.side,
        "quantity": obj.quantity,
        "price": float(obj.price) if obj.price is not None else None,
        "trade_date": obj.trade_date,
    }
    errors = await _run_validation_sync(trade_fields, db)
    obj.validation_errors = errors if errors else None
    obj.status = "PENDING_BOOKING" if not errors else "VALIDATION_FAILED"

    # Trigger auto-action evaluation when trade becomes PENDING_BOOKING
    if obj.status == "PENDING_BOOKING":
        from services.auto_action_service import maybe_auto_action
        await maybe_auto_action(obj, db)

    await db.commit()
    await db.refresh(obj)
    return obj
