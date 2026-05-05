"""Exchanges router — full CRUD with pagination headers."""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models.exchange import Exchange
from schemas.exchange import ExchangeCreate, ExchangeResponse, ExchangeUpdate

from dependencies import ListParams, parse_list_params

router = APIRouter(prefix="/api/exchanges", tags=["exchanges"])


@router.get("", response_model=list[ExchangeResponse])
async def list_exchanges(
    response: Response,
    params: ListParams = Depends(parse_list_params),
    db: AsyncSession = Depends(get_db),
):
    f = params.filters
    active = f.get("active")

    stmt = select(Exchange)
    if active is not None:
        stmt = stmt.where(Exchange.active == active)

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar_one()
    response.headers["X-Total-Count"] = str(total)
    response.headers["Access-Control-Expose-Headers"] = "X-Total-Count"

    col = getattr(Exchange, params.sort_field, Exchange.mic)
    stmt = stmt.order_by(col.desc() if params.sort_dir == "DESC" else col.asc())
    stmt = stmt.offset(params.offset).limit(params.limit)
    rows = (await db.execute(stmt)).scalars().all()
    return rows


@router.get("/{exchange_id}", response_model=ExchangeResponse)
async def get_exchange(exchange_id: UUID, db: AsyncSession = Depends(get_db)):
    row = await db.get(Exchange, exchange_id)
    if not row:
        raise HTTPException(status_code=404, detail="Exchange not found")
    return row


@router.post("", response_model=ExchangeResponse, status_code=201)
async def create_exchange(body: ExchangeCreate, db: AsyncSession = Depends(get_db)):
    existing = (
        await db.execute(select(Exchange).where(Exchange.mic == body.mic))
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail=f"Exchange with MIC '{body.mic}' already exists")
    obj = Exchange(**body.model_dump())
    db.add(obj)
    await db.commit()
    await db.refresh(obj)
    return obj


@router.put("/{exchange_id}", response_model=ExchangeResponse)
async def update_exchange(
    exchange_id: UUID, body: ExchangeUpdate, db: AsyncSession = Depends(get_db)
):
    obj = await db.get(Exchange, exchange_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Exchange not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    await db.commit()
    await db.refresh(obj)
    return obj


@router.delete("/{exchange_id}")
async def delete_exchange(exchange_id: UUID, db: AsyncSession = Depends(get_db)):
    obj = await db.get(Exchange, exchange_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Exchange not found")
    # FK guard: check underlyings and option_series
    from models.underlying import Underlying
    from models.option_series import OptionSeries
    refs = (
        await db.execute(select(Underlying).where(Underlying.primary_exchange_id == exchange_id).limit(1))
    ).scalar_one_or_none()
    if refs:
        raise HTTPException(status_code=409, detail="Exchange is referenced by underlyings")
    refs2 = (
        await db.execute(select(OptionSeries).where(OptionSeries.listed_exchange_id == exchange_id).limit(1))
    ).scalar_one_or_none()
    if refs2:
        raise HTTPException(status_code=409, detail="Exchange is referenced by option series")
    await db.delete(obj)
    await db.commit()
    return {"id": str(exchange_id)}
