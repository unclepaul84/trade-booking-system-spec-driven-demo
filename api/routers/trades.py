"""Trades router — list, detail, create (manual), edit, book, reject, revalidate."""
from __future__ import annotations

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models.trade import Trade
from schemas.trade import (
    TradeCreate,
    TradeListItem,
    TradeReject,
    TradeResponse,
    TradeUpdate,
)

from dependencies import ListParams, parse_list_params

router = APIRouter(prefix="/api/trades", tags=["trades"])


# ── Helpers ────────────────────────────────────────────────────────────────────

async def _get_or_404(trade_id: UUID, db: AsyncSession) -> Trade:
    obj = await db.get(Trade, trade_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Trade not found")
    return obj


# ── Endpoints ──────────────────────────────────────────────────────────────────

@router.get("", response_model=list[TradeListItem])
async def list_trades(
    response: Response,
    params: ListParams = Depends(parse_list_params),
    db: AsyncSession = Depends(get_db),
):
    f = params.filters
    status = f.get("status")
    occ_symbol = f.get("occ_symbol")
    account_ref = f.get("account_ref")
    source = f.get("source")
    trade_date_from = f.get("trade_date_from")
    trade_date_to = f.get("trade_date_to")

    stmt = select(Trade)
    if status:
        stmt = stmt.where(Trade.status == status)
    if occ_symbol:
        stmt = stmt.where(Trade.occ_symbol.ilike(f"%{occ_symbol}%"))
    if account_ref:
        stmt = stmt.where(
            or_(
                Trade.account_ref.ilike(f"%{account_ref}%"),
                Trade.contra_account_ref.ilike(f"%{account_ref}%"),
            )
        )
    if source:
        stmt = stmt.where(Trade.source == source)
    if trade_date_from:
        stmt = stmt.where(Trade.trade_date >= trade_date_from)
    if trade_date_to:
        stmt = stmt.where(Trade.trade_date <= trade_date_to)

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar_one()
    response.headers["X-Total-Count"] = str(total)
    response.headers["Access-Control-Expose-Headers"] = "X-Total-Count"

    col = getattr(Trade, params.sort_field, Trade.created_at)
    stmt = stmt.order_by(col.desc() if params.sort_dir == "DESC" else col.asc())
    stmt = stmt.offset(params.offset).limit(params.limit)
    rows = (await db.execute(stmt)).scalars().all()
    return rows


@router.get("/{trade_id}", response_model=TradeResponse)
async def get_trade(trade_id: UUID, db: AsyncSession = Depends(get_db)):
    return await _get_or_404(trade_id, db)


@router.post("", response_model=TradeResponse, status_code=201)
async def create_trade(body: TradeCreate, db: AsyncSession = Depends(get_db)):
    """Manual trade entry."""
    from services.trade_service import _run_validation_sync
    errors = await _run_validation_sync(body.model_dump(), db)
    status = "PENDING_BOOKING" if not errors else "VALIDATION_FAILED"

    # Resolve FKs
    option_series_id = None
    account_db_id = None
    contra_account_db_id = None
    from sqlalchemy import text
    if body.occ_symbol:
        row = (await db.execute(
            text("SELECT id FROM option_series WHERE occ_symbol = :s LIMIT 1"),
            {"s": body.occ_symbol},
        )).fetchone()
        if row:
            option_series_id = row[0]
    if body.account_ref:
        row = (await db.execute(
            text("SELECT id FROM accounts WHERE account_id = :a LIMIT 1"),
            {"a": body.account_ref},
        )).fetchone()
        if row:
            account_db_id = row[0]
    if body.contra_account_ref:
        row = (await db.execute(
            text("SELECT id FROM accounts WHERE account_id = :a LIMIT 1"),
            {"a": body.contra_account_ref},
        )).fetchone()
        if row:
            contra_account_db_id = row[0]

    trade = Trade(
        source="manual",
        status=status,
        occ_symbol=body.occ_symbol,
        option_series_id=option_series_id,
        side=body.side,
        contra_side=body.contra_side,
        contra_account_ref=body.contra_account_ref,
        contra_account_id=contra_account_db_id,
        quantity=body.quantity,
        price=body.price,
        trade_date=body.trade_date,
        account_ref=body.account_ref,
        account_id=account_db_id,
        exchange_mic=body.exchange_mic,
        validation_errors=errors if errors else None,
    )
    db.add(trade)
    await db.commit()
    await db.refresh(trade)
    return trade


@router.put("/{trade_id}", response_model=TradeResponse)
async def update_trade(
    trade_id: UUID, body: TradeUpdate, db: AsyncSession = Depends(get_db)
):
    obj = await _get_or_404(trade_id, db)
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    await db.commit()
    await db.refresh(obj)
    return obj


@router.post("/{trade_id}/book", response_model=TradeResponse)
async def book_trade(trade_id: UUID, db: AsyncSession = Depends(get_db)):
    from services.trade_service import book_trade as svc_book
    return await svc_book(trade_id, db)


@router.post("/{trade_id}/reject", response_model=TradeResponse)
async def reject_trade(
    trade_id: UUID, body: TradeReject, db: AsyncSession = Depends(get_db)
):
    from services.trade_service import reject_trade as svc_reject
    return await svc_reject(trade_id, body.rejection_reason, db)


@router.post("/{trade_id}/revalidate", response_model=TradeResponse)
async def revalidate_trade(trade_id: UUID, db: AsyncSession = Depends(get_db)):
    from services.trade_service import revalidate_trade as svc_revalidate
    return await svc_revalidate(trade_id, db)
