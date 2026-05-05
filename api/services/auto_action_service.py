"""Auto-action rules engine service.

Provides expression validation, evaluation, trade context building, FIXML context
building, audit log writes, and the main auto-action dispatch functions.
"""
from __future__ import annotations

import ast
import logging
from datetime import date as date_type
from decimal import Decimal
from typing import Any
from uuid import UUID

import asyncio
import defusedxml.ElementTree as DefusedET
from simpleeval import EvalWithCompoundTypes, InvalidExpression
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.auto_action_rule import AutoActionAuditLog, AutoActionRule
from models.trade import Trade
from services.trade_service import book_trade, reject_trade

logger = logging.getLogger(__name__)

# ── Constants ─────────────────────────────────────────────────────────────────

#: Whitelist of names that may appear in rule expressions.
ALLOWED_NAMES: frozenset[str] = frozenset(
    {
        "side",
        "quantity",
        "price",
        "exchange_mic",
        "account_ref",
        "occ_symbol",
        "underlying",
        "option_type",
        "strike",
        "expiration",
        "trade_date",
    }
)

#: Extra names allowed in expressions (Python built-ins needed for date literals).
EXTRA_NAMES: dict[str, Any] = {"date": date_type}

#: Global timeout (seconds) for the entire auto-action evaluation loop per trade.
EVAL_TIMEOUT_SECONDS: float = 2.0

# ── OCC / FIXML helpers ───────────────────────────────────────────────────────

FIXML_NS = "http://www.fixprotocol.org/FIXML-5-0-SP2"
SIDE_MAP: dict[str, str] = {
    "1": "Buy",
    "2": "Sell",
    "3": "Buy minus",
    "4": "Sell plus",
    "5": "Sell short",
    "6": "Sell short exempt",
}


def _find_ns(elem: Any, tag: str) -> Any:
    child = elem.find(f"{{{FIXML_NS}}}{tag}")
    if child is not None:
        return child
    return elem.find(tag)


def _find_all_ns(elem: Any, tag: str) -> list[Any]:
    results = elem.findall(f"{{{FIXML_NS}}}{tag}")
    if results:
        return results
    return elem.findall(tag)


def _parse_occ_derived(occ_symbol: str) -> dict[str, Any]:
    """Derive underlying, option_type, strike, expiration from a 21-char OCC symbol."""
    if not occ_symbol or len(occ_symbol) < 21:
        return {
            "underlying": None,
            "option_type": None,
            "strike": None,
            "expiration": None,
        }
    try:
        underlying = occ_symbol[0:6].strip()
        yy = int(occ_symbol[6:8])
        mm = int(occ_symbol[8:10])
        dd = int(occ_symbol[10:12])
        option_type = occ_symbol[12]
        strike = int(occ_symbol[13:21]) / 1000.0
        year = 2000 + yy
        expiration = date_type(year, mm, dd)
        return {
            "underlying": underlying,
            "option_type": option_type,
            "strike": strike,
            "expiration": expiration,
        }
    except (ValueError, IndexError):
        return {
            "underlying": None,
            "option_type": None,
            "strike": None,
            "expiration": None,
        }


# ── Expression validation ─────────────────────────────────────────────────────


def validate_expression(expression: str) -> list[str]:
    """Validate a rule expression.

    Returns a list of error strings (empty list = valid).
    Checks:
      - Non-empty string
      - Parseable as Python AST
      - All Name references are in ALLOWED_NAMES or EXTRA_NAMES
    """
    if not expression or not expression.strip():
        return ["Expression must not be empty"]

    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        return [f"Syntax error: {exc.msg} (line {exc.lineno}, col {exc.offset})"]

    unknown: list[str] = []
    allowed_all = ALLOWED_NAMES | frozenset(EXTRA_NAMES.keys())
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id not in allowed_all:
            # Provide a did-you-mean hint if possible
            close = _did_you_mean(node.id, allowed_all)
            hint = f" (did you mean '{close}'?)" if close else ""
            unknown.append(f"Unknown variable '{node.id}'{hint}")

    return unknown


def _did_you_mean(name: str, allowed: frozenset[str]) -> str | None:
    """Return closest matching name by edit distance, or None."""
    best: str | None = None
    best_dist = 3  # must be within 3 edits
    for candidate in allowed:
        d = _edit_distance(name, candidate)
        if d < best_dist:
            best_dist = d
            best = candidate
    return best


def _edit_distance(a: str, b: str) -> int:
    if len(a) > len(b):
        a, b = b, a
    current = list(range(len(a) + 1))
    for j, cb in enumerate(b):
        previous, current = current, [j + 1]
        for i, ca in enumerate(a):
            add = previous[i + 1] + 1
            delete = current[i] + 1
            change = previous[i] + (0 if ca == cb else 1)
            current.append(min(add, delete, change))
    return current[len(a)]


# ── Expression evaluation ─────────────────────────────────────────────────────


def evaluate_rule(expression: str, context: dict[str, Any]) -> bool:
    """Evaluate a rule expression against a context dict.

    Returns True if the expression evaluates to a truthy value.
    Raises InvalidExpression (or any simpleeval exception) on error.
    """
    names = {**context, **EXTRA_NAMES}
    evaluator = EvalWithCompoundTypes(names=names, functions={})
    result = evaluator.eval(expression)
    return bool(result)


# ── Context builders ──────────────────────────────────────────────────────────


def build_trade_context(trade: Trade) -> dict[str, Any]:
    """Build an evaluation context dict from a Trade ORM object.

    All 11 fields are populated; derived OCC fields are None if occ_symbol is missing.
    """
    occ_symbol = trade.occ_symbol

    # Derive OCC fields
    if occ_symbol:
        derived = _parse_occ_derived(occ_symbol)
    else:
        derived = {
            "underlying": None,
            "option_type": None,
            "strike": None,
            "expiration": None,
        }

    return {
        "side": trade.side,
        "quantity": trade.quantity,
        "price": float(trade.price) if trade.price is not None else None,
        "exchange_mic": trade.exchange_mic,
        "account_ref": trade.account_ref,
        "occ_symbol": occ_symbol,
        "underlying": derived["underlying"],
        "option_type": derived["option_type"],
        "strike": derived["strike"],
        "expiration": derived["expiration"],
        "trade_date": trade.trade_date,
    }


def build_context_from_fixml(fixml_xml: str) -> dict[str, Any]:
    """Parse a FIXML string and return an evaluation context dict.

    Uses defusedxml to prevent XXE attacks.
    Raises ValueError with a descriptive message on malformed XML or missing fields.
    """
    try:
        root = DefusedET.fromstring(fixml_xml)
    except Exception as exc:
        raise ValueError(f"XML parse error: {exc}") from exc

    local_name = root.tag.split("}")[-1] if "}" in root.tag else root.tag
    if local_name != "FIXML":
        raise ValueError(f"Unexpected root element '{local_name}'; expected 'FIXML'")

    tcr = _find_ns(root, "TrdCaptRpt")
    if tcr is None:
        raise ValueError("Expected TrdCaptRpt element not found")

    instrmt = _find_ns(tcr, "Instrmt")
    if instrmt is None:
        raise ValueError("Required child element 'Instrmt' not found")

    rpt_sides = _find_all_ns(tcr, "RptSide")
    if not rpt_sides:
        raise ValueError("No RptSide elements found in FIXML")

    # Identify buy side
    buy_side = next((s for s in rpt_sides if s.get("Side") == "1"), rpt_sides[0])

    sym = instrmt.get("Sym", "")
    mat = instrmt.get("MMY", "") or instrmt.get("Mat", "")
    put_call_raw = instrmt.get("PutCall")
    strk_px_str = instrmt.get("StrkPx")
    exch = instrmt.get("Exch")

    # Map PutCall
    pc_map = {"0": "P", "1": "C", "P": "P", "C": "C"}
    option_type = pc_map.get(put_call_raw or "", None) if put_call_raw else None

    # Parse strike
    try:
        strike: float | None = float(strk_px_str) if strk_px_str else None
    except ValueError:
        strike = None

    # Parse quantity
    try:
        quantity: int | None = int(tcr.get("LastQty", "")) if tcr.get("LastQty") else None
    except ValueError:
        quantity = None

    # Parse price
    try:
        price_val: float | None = float(tcr.get("LastPx", "")) if tcr.get("LastPx") else None
    except ValueError:
        price_val = None

    # Parse trade date
    trade_date_str = tcr.get("TrdDt")
    try:
        if trade_date_str:
            from datetime import datetime
            trade_date: date_type | None = datetime.strptime(trade_date_str, "%Y-%m-%d").date()
        else:
            trade_date = None
    except ValueError:
        trade_date = None

    # Parse expiration from MMY (YYYYMMDD)
    expiration: date_type | None = None
    if mat:
        try:
            mat_clean = mat.replace("-", "")
            if len(mat_clean) >= 8:
                yy = int(mat_clean[2:4])
                mm = int(mat_clean[4:6])
                dd = int(mat_clean[6:8])
                expiration = date_type(2000 + yy, mm, dd)
        except (ValueError, IndexError):
            expiration = None

    # Build OCC symbol (best-effort)
    occ_symbol: str | None = None
    if sym and mat and option_type and strk_px_str:
        try:
            # Replicate parser._build_occ_symbol logic
            mat_clean = mat.replace("-", "")
            yy_s = mat_clean[2:4]
            mm_s = mat_clean[4:6]
            dd_s = mat_clean[6:8] if len(mat_clean) >= 8 else "01"
            strike_int = round(float(strk_px_str) * 1000)
            sym_padded = f"{sym:<6}"
            occ_symbol = f"{sym_padded}{yy_s}{mm_s}{dd_s}{option_type}{strike_int:08d}"
        except Exception:
            occ_symbol = sym

    underlying = sym.strip() if sym else None
    side = SIDE_MAP.get(buy_side.get("Side", ""), buy_side.get("Side", ""))
    account_ref = buy_side.get("Acct")

    return {
        "side": side,
        "quantity": quantity,
        "price": price_val,
        "exchange_mic": exch,
        "account_ref": account_ref,
        "occ_symbol": occ_symbol,
        "underlying": underlying,
        "option_type": option_type,
        "strike": strike,
        "expiration": expiration,
        "trade_date": trade_date,
    }


# ── Audit log ─────────────────────────────────────────────────────────────────


async def write_audit_log(
    rule: AutoActionRule,
    trade_id: UUID,
    action_taken: str,
    context: dict[str, Any],
    db: AsyncSession,
) -> None:
    """Insert one AutoActionAuditLog row for a fired rule."""
    # Serialize context — convert date objects to ISO strings for JSON storage
    serialised_context: dict[str, Any] = {}
    for k, v in context.items():
        if isinstance(v, date_type):
            serialised_context[k] = v.isoformat()
        elif isinstance(v, Decimal):
            serialised_context[k] = float(v)
        else:
            serialised_context[k] = v

    entry = AutoActionAuditLog(
        rule_id=rule.id,
        rule_name=rule.name,
        trade_id=trade_id,
        action_taken=action_taken,
        evaluated_context=serialised_context,
        rejection_reason=rule.rejection_reason,
    )
    db.add(entry)
    await db.flush()


# ── Core dispatch ─────────────────────────────────────────────────────────────


async def _run_evaluation_loop(trade: Trade, db: AsyncSession) -> None:
    """Inner coroutine that runs the full rule evaluation loop."""
    context = build_trade_context(trade)

    result = await db.execute(
        select(AutoActionRule)
        .where(AutoActionRule.is_active.is_(True))
        .order_by(AutoActionRule.priority.asc(), AutoActionRule.created_at.asc())
    )
    rules = result.scalars().all()

    for rule in rules:
        # --- Evaluation failure: skip rule, continue loop (FR-010) ---
        try:
            matched = evaluate_rule(rule.expression, context)
        except Exception:
            logger.warning(
                "Rule '%s' (%s) expression evaluation error — skipping",
                rule.name,
                rule.id,
            )
            continue

        if matched:
            # --- Action failure: log and stop, leave PENDING_BOOKING (FR-018) ---
            try:
                if rule.action == "book":
                    await book_trade(trade.id, db)
                else:
                    await reject_trade(
                        trade.id,
                        rule.rejection_reason or "Auto-rejected by rule",
                        db,
                    )
                await write_audit_log(rule, trade.id, rule.action, context, db)
                logger.info(
                    "Auto-action fired: rule='%s' trade=%s action=%s",
                    rule.name,
                    trade.id,
                    rule.action,
                )
            except Exception:
                logger.error(
                    "Auto-action operation failed for trade %s with rule '%s'",
                    trade.id,
                    rule.name,
                )
            return  # Stop after first match regardless of success/failure


async def maybe_auto_action(trade: Trade, db: AsyncSession) -> None:
    """Evaluate active rules against a trade and auto-book/reject if a rule matches.

    Wraps the evaluation loop in a 2-second timeout.
    Only called for trades whose status is PENDING_BOOKING.
    """
    if trade.status != "PENDING_BOOKING":
        return

    try:
        await asyncio.wait_for(_run_evaluation_loop(trade, db), timeout=EVAL_TIMEOUT_SECONDS)
    except asyncio.TimeoutError:
        logger.warning(
            "Auto-action evaluation timed out (%.1fs) for trade %s",
            EVAL_TIMEOUT_SECONDS,
            trade.id,
        )
