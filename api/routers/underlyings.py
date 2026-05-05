"""Underlyings router — full CRUD with pagination headers."""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models.underlying import Underlying
from schemas.underlying import UnderlyingCreate, UnderlyingResponse, UnderlyingUpdate

from dependencies import ListParams, parse_list_params

router = APIRouter(prefix="/api/underlyings", tags=["underlyings"])


@router.get("", response_model=list[UnderlyingResponse])
async def list_underlyings(
    response: Response,
    params: ListParams = Depends(parse_list_params),
    db: AsyncSession = Depends(get_db),
):
    f = params.filters
    active = f.get("active")

    stmt = select(Underlying)
    if active is not None:
        stmt = stmt.where(Underlying.active == active)

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar_one()
    response.headers["X-Total-Count"] = str(total)
    response.headers["Access-Control-Expose-Headers"] = "X-Total-Count"

    col = getattr(Underlying, params.sort_field, Underlying.symbol)
    stmt = stmt.order_by(col.desc() if params.sort_dir == "DESC" else col.asc())
    stmt = stmt.offset(params.offset).limit(params.limit)
    rows = (await db.execute(stmt)).scalars().all()
    return rows


@router.get("/{underlying_id}", response_model=UnderlyingResponse)
async def get_underlying(underlying_id: UUID, db: AsyncSession = Depends(get_db)):
    row = await db.get(Underlying, underlying_id)
    if not row:
        raise HTTPException(status_code=404, detail="Underlying not found")
    return row


@router.post("", response_model=UnderlyingResponse, status_code=201)
async def create_underlying(body: UnderlyingCreate, db: AsyncSession = Depends(get_db)):
    existing = (
        await db.execute(select(Underlying).where(Underlying.symbol == body.symbol))
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail=f"Underlying '{body.symbol}' already exists")
    obj = Underlying(**body.model_dump())
    db.add(obj)
    await db.commit()
    await db.refresh(obj)
    return obj


@router.put("/{underlying_id}", response_model=UnderlyingResponse)
async def update_underlying(
    underlying_id: UUID, body: UnderlyingUpdate, db: AsyncSession = Depends(get_db)
):
    obj = await db.get(Underlying, underlying_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Underlying not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    await db.commit()
    await db.refresh(obj)
    return obj


@router.delete("/{underlying_id}")
async def delete_underlying(underlying_id: UUID, db: AsyncSession = Depends(get_db)):
    obj = await db.get(Underlying, underlying_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Underlying not found")
    from models.option_series import OptionSeries
    ref = (
        await db.execute(
            select(OptionSeries).where(OptionSeries.underlying_id == underlying_id).limit(1)
        )
    ).scalar_one_or_none()
    if ref:
        raise HTTPException(status_code=409, detail="Underlying is referenced by option series")
    await db.delete(obj)
    await db.commit()
    return {"id": str(underlying_id)}
