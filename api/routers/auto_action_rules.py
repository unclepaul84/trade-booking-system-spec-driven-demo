"""Auto-action rules router.

IMPORTANT: Fixed-path routes (/validate, /audit-log) are registered BEFORE /{id}
parameterized routes to avoid FastAPI matching conflicts.
"""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from dependencies import ListParams, parse_list_params
from models.auto_action_rule import AutoActionAuditLog, AutoActionRule
from schemas.auto_action_rule import (
    AuditLogEntryRead,
    AutoActionRuleCreate,
    AutoActionRuleRead,
    AutoActionRuleUpdate,
    ExpressionValidateRequest,
    ExpressionValidateResponse,
    WhatIfFIXMLResponse,
    WhatIfTradesResponse,
    WhatIfTradeResult,
)
from models.trade import Trade
from services.auto_action_service import (
    build_context_from_fixml,
    build_trade_context,
    evaluate_rule,
    validate_expression,
)

router = APIRouter(prefix="/api/auto-action-rules", tags=["auto-action-rules"])


# ── Helpers ───────────────────────────────────────────────────────────────────


async def _get_rule_or_404(rule_id: UUID, db: AsyncSession) -> AutoActionRule:
    obj = await db.get(AutoActionRule, rule_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Rule not found")
    return obj


# ── Fixed-path routes FIRST (must precede /{id}) ──────────────────────────────


@router.post("/validate", response_model=ExpressionValidateResponse)
async def validate_expression_endpoint(body: ExpressionValidateRequest):
    """Validate a rule expression without saving it."""
    errors = validate_expression(body.expression)
    # Also attempt a dry-run parse to detect additional simpleeval issues
    if not errors:
        try:
            # evaluate against a dummy context to surface runtime issues
            dummy_context = {
                "side": "Buy",
                "quantity": 1,
                "price": 1.0,
                "exchange_mic": "XNAS",
                "account_ref": "ACC1",
                "occ_symbol": "AAPL  250117C00150000",
                "underlying": "AAPL",
                "option_type": "C",
                "strike": 150.0,
                "expiration": None,
                "trade_date": None,
            }
            evaluate_rule(body.expression, dummy_context)
        except Exception as exc:
            errors = [str(exc)]

    from services.auto_action_service import ALLOWED_NAMES
    import ast as ast_mod

    detected_names: list[str] = []
    try:
        tree = ast_mod.parse(body.expression, mode="eval")
        detected_names = sorted(
            {
                node.id
                for node in ast_mod.walk(tree)
                if isinstance(node, ast_mod.Name) and node.id in ALLOWED_NAMES
            }
        )
    except SyntaxError:
        pass

    return ExpressionValidateResponse(
        valid=len(errors) == 0,
        error=errors[0] if errors else None,
        detected_names=detected_names,
    )


@router.get("/audit-log", response_model=list[AuditLogEntryRead])
async def list_audit_log(
    trade_id: UUID | None = Query(None),
    rule_id: UUID | None = Query(None),
    limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
):
    """List audit log entries, optionally filtered by trade or rule."""
    stmt = select(AutoActionAuditLog).order_by(AutoActionAuditLog.fired_at.desc())
    if trade_id is not None:
        stmt = stmt.where(AutoActionAuditLog.trade_id == trade_id)
    if rule_id is not None:
        stmt = stmt.where(AutoActionAuditLog.rule_id == rule_id)
    stmt = stmt.limit(limit)
    rows = (await db.execute(stmt)).scalars().all()
    return rows


# ── Collection routes ─────────────────────────────────────────────────────────


@router.get("", response_model=list[AutoActionRuleRead])
async def list_rules(
    response: Response,
    params: ListParams = Depends(parse_list_params),
    db: AsyncSession = Depends(get_db),
):
    """List all auto-action rules."""
    from sqlalchemy import func

    stmt = select(AutoActionRule)
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar_one()
    response.headers["X-Total-Count"] = str(total)
    response.headers["Access-Control-Expose-Headers"] = "X-Total-Count"

    col = getattr(AutoActionRule, params.sort_field, AutoActionRule.priority)
    stmt = stmt.order_by(col.desc() if params.sort_dir == "DESC" else col.asc())
    stmt = stmt.offset(params.offset).limit(params.limit)
    rows = (await db.execute(stmt)).scalars().all()
    return rows


@router.post("", response_model=AutoActionRuleRead, status_code=201)
async def create_rule(body: AutoActionRuleCreate, db: AsyncSession = Depends(get_db)):
    """Create a new auto-action rule (validates expression before saving)."""
    errors = validate_expression(body.expression)
    if errors:
        raise HTTPException(status_code=422, detail={"expression": errors})

    obj = AutoActionRule(
        name=body.name,
        description=body.description,
        expression=body.expression,
        action=body.action,
        rejection_reason=body.rejection_reason,
        is_active=body.is_active,
        priority=body.priority,
    )
    db.add(obj)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail=f"Rule name '{body.name}' already exists")
    await db.refresh(obj)
    return obj


# ── Item routes ───────────────────────────────────────────────────────────────


@router.get("/{rule_id}", response_model=AutoActionRuleRead)
async def get_rule(rule_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get a single auto-action rule by ID."""
    return await _get_rule_or_404(rule_id, db)


@router.put("/{rule_id}", response_model=AutoActionRuleRead)
async def update_rule(
    rule_id: UUID, body: AutoActionRuleUpdate, db: AsyncSession = Depends(get_db)
):
    """Update an existing auto-action rule."""
    obj = await _get_rule_or_404(rule_id, db)

    if body.expression is not None:
        errors = validate_expression(body.expression)
        if errors:
            raise HTTPException(status_code=422, detail={"expression": errors})
        obj.expression = body.expression

    if body.name is not None:
        obj.name = body.name
    if body.description is not None:
        obj.description = body.description
    if body.action is not None:
        obj.action = body.action
    if body.rejection_reason is not None:
        obj.rejection_reason = body.rejection_reason
    if body.is_active is not None:
        obj.is_active = body.is_active
    if body.priority is not None:
        obj.priority = body.priority

    from datetime import datetime, timezone

    obj.updated_at = datetime.now(timezone.utc)

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail=f"Rule name '{body.name}' already exists")
    await db.refresh(obj)
    return obj


@router.delete("/{rule_id}", status_code=204)
async def delete_rule(rule_id: UUID, db: AsyncSession = Depends(get_db)):
    """Delete an auto-action rule permanently."""
    obj = await _get_rule_or_404(rule_id, db)
    await db.delete(obj)
    await db.commit()


# ── What-if routes ────────────────────────────────────────────────────────────


@router.post("/{rule_id}/what-if/trades", response_model=WhatIfTradesResponse)
async def what_if_trades(
    rule_id: UUID,
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """Evaluate the rule's expression against recent PENDING_BOOKING trades (read-only)."""
    rule = await _get_rule_or_404(rule_id, db)

    stmt = (
        select(Trade)
        .where(Trade.status == "PENDING_BOOKING")
        .order_by(Trade.created_at.desc())
        .limit(limit)
    )
    trades = (await db.execute(stmt)).scalars().all()

    results: list[WhatIfTradeResult] = []
    for trade in trades:
        context = build_trade_context(trade)
        try:
            matched = evaluate_rule(rule.expression, context)
        except Exception:
            matched = False
        results.append(
            WhatIfTradeResult(
                trade_id=trade.id,
                action=rule.action if matched else None,
                matched=matched,
                context=context,
            )
        )

    return WhatIfTradesResponse(rule_id=rule_id, results=results)


@router.post("/{rule_id}/what-if/fixml", response_model=WhatIfFIXMLResponse)
async def what_if_fixml(
    rule_id: UUID,
    body: dict,
    db: AsyncSession = Depends(get_db),
):
    """Evaluate the rule's expression against a user-supplied FIXML message (read-only)."""
    rule = await _get_rule_or_404(rule_id, db)

    fixml_xml = body.get("fixml_xml", "")
    if not fixml_xml:
        raise HTTPException(status_code=400, detail="fixml_xml is required")

    try:
        context = build_context_from_fixml(fixml_xml)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"FIXML parse error: {exc}")

    try:
        matched = evaluate_rule(rule.expression, context)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Expression evaluation error: {exc}")

    return WhatIfFIXMLResponse(
        rule_id=rule_id,
        action=rule.action if matched else None,
        matched=matched,
        context=context,
    )
