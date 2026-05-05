"""Option Series router — full CRUD with pagination headers."""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models.option_series import OptionSeries
from schemas.option_series import (
    OptionSeriesCreate,
    OptionSeriesResponse,
    OptionSeriesUpdate,
)

from dependencies import ListParams, parse_list_params

router = APIRouter(prefix="/api/option-series", tags=["option-series"])


@router.get("", response_model=list[OptionSeriesResponse])
async def list_option_series(
    response: Response,
    params: ListParams = Depends(parse_list_params),
    db: AsyncSession = Depends(get_db),
):
    f = params.filters
    active = f.get("active")
    underlying_id = f.get("underlying_id")
    if underlying_id:
        try:
            underlying_id = UUID(underlying_id)
        except ValueError:
            underlying_id = None
    put_call = f.get("put_call")

    stmt = select(OptionSeries)
    if active is not None:
        stmt = stmt.where(OptionSeries.active == active)
    if underlying_id is not None:
        stmt = stmt.where(OptionSeries.underlying_id == underlying_id)
    if put_call is not None:
        stmt = stmt.where(OptionSeries.put_call == put_call)

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar_one()
    response.headers["X-Total-Count"] = str(total)
    response.headers["Access-Control-Expose-Headers"] = "X-Total-Count"

    col = getattr(OptionSeries, params.sort_field, OptionSeries.occ_symbol)
    stmt = stmt.order_by(col.desc() if params.sort_dir == "DESC" else col.asc())
    stmt = stmt.offset(params.offset).limit(params.limit)
    rows = (await db.execute(stmt)).scalars().all()
    return rows


@router.get("/{series_id}", response_model=OptionSeriesResponse)
async def get_option_series(series_id: UUID, db: AsyncSession = Depends(get_db)):
    row = await db.get(OptionSeries, series_id)
    if not row:
        raise HTTPException(status_code=404, detail="Option series not found")
    return row


@router.post("", response_model=OptionSeriesResponse, status_code=201)
async def create_option_series(body: OptionSeriesCreate, db: AsyncSession = Depends(get_db)):
    existing = (
        await db.execute(
            select(OptionSeries).where(OptionSeries.occ_symbol == body.occ_symbol)
        )
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail=f"OCC symbol '{body.occ_symbol}' already exists")
    obj = OptionSeries(**body.model_dump())
    db.add(obj)
    await db.commit()
    await db.refresh(obj)
    return obj


@router.put("/{series_id}", response_model=OptionSeriesResponse)
async def update_option_series(
    series_id: UUID, body: OptionSeriesUpdate, db: AsyncSession = Depends(get_db)
):
    obj = await db.get(OptionSeries, series_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Option series not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    await db.commit()
    await db.refresh(obj)
    return obj


@router.delete("/{series_id}")
async def delete_option_series(series_id: UUID, db: AsyncSession = Depends(get_db)):
    obj = await db.get(OptionSeries, series_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Option series not found")
    await db.delete(obj)
    await db.commit()
    return {"id": str(series_id)}
