"""Accounts router — full CRUD with pagination headers."""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models.account import Account
from schemas.account import AccountCreate, AccountResponse, AccountUpdate

from dependencies import ListParams, parse_list_params

router = APIRouter(prefix="/api/accounts", tags=["accounts"])


@router.get("", response_model=list[AccountResponse])
async def list_accounts(
    response: Response,
    params: ListParams = Depends(parse_list_params),
    db: AsyncSession = Depends(get_db),
):
    f = params.filters
    active = f.get("active")
    account_type = f.get("account_type")

    stmt = select(Account)
    if active is not None:
        stmt = stmt.where(Account.active == active)
    if account_type is not None:
        stmt = stmt.where(Account.account_type == account_type)

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar_one()
    response.headers["X-Total-Count"] = str(total)
    response.headers["Access-Control-Expose-Headers"] = "X-Total-Count"

    col = getattr(Account, params.sort_field, Account.account_id)
    stmt = stmt.order_by(col.desc() if params.sort_dir == "DESC" else col.asc())
    stmt = stmt.offset(params.offset).limit(params.limit)
    rows = (await db.execute(stmt)).scalars().all()
    return rows


@router.get("/{account_pk}", response_model=AccountResponse)
async def get_account(account_pk: UUID, db: AsyncSession = Depends(get_db)):
    row = await db.get(Account, account_pk)
    if not row:
        raise HTTPException(status_code=404, detail="Account not found")
    return row


@router.post("", response_model=AccountResponse, status_code=201)
async def create_account(body: AccountCreate, db: AsyncSession = Depends(get_db)):
    existing = (
        await db.execute(select(Account).where(Account.account_id == body.account_id))
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=422, detail=f"Account ID '{body.account_id}' already exists")
    obj = Account(**body.model_dump())
    db.add(obj)
    await db.commit()
    await db.refresh(obj)
    return obj


@router.put("/{account_pk}", response_model=AccountResponse)
async def update_account(
    account_pk: UUID, body: AccountUpdate, db: AsyncSession = Depends(get_db)
):
    obj = await db.get(Account, account_pk)
    if not obj:
        raise HTTPException(status_code=404, detail="Account not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    await db.commit()
    await db.refresh(obj)
    return obj


@router.delete("/{account_pk}")
async def delete_account(account_pk: UUID, db: AsyncSession = Depends(get_db)):
    obj = await db.get(Account, account_pk)
    if not obj:
        raise HTTPException(status_code=404, detail="Account not found")
    from models.trade import Trade
    ref = (
        await db.execute(select(Trade).where(Trade.account_id == account_pk).limit(1))
    ).scalar_one_or_none()
    if ref:
        raise HTTPException(status_code=409, detail="Account is referenced by trades")
    await db.delete(obj)
    await db.commit()
    return {"id": str(account_pk)}
