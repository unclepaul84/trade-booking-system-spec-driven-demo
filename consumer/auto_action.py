"""Synchronous auto-action rules engine for the Kafka consumer.

This mirrors the logic in api/services/auto_action_service.py but uses synchronous
SQLAlchemy sessions to integrate with the consumer's existing sync database setup.
"""
from __future__ import annotations

import ast
import logging
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any

from simpleeval import EvalWithCompoundTypes
from sqlalchemy import text
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

# ── Constants ─────────────────────────────────────────────────────────────────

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

EXTRA_NAMES: dict[str, Any] = {"date": date}


# ── OCC symbol utilities ──────────────────────────────────────────────────────


def _parse_occ_derived(occ_symbol: str) -> dict[str, Any]:
    if not occ_symbol or len(occ_symbol) < 21:
        return {"underlying": None, "option_type": None, "strike": None, "expiration": None}
    try:
        underlying = occ_symbol[0:6].strip()
        yy = int(occ_symbol[6:8])
        mm = int(occ_symbol[8:10])
        dd = int(occ_symbol[10:12])
        option_type = occ_symbol[12]
        strike = int(occ_symbol[13:21]) / 1000.0
        expiration = date(2000 + yy, mm, dd)
        return {
            "underlying": underlying,
            "option_type": option_type,
            "strike": strike,
            "expiration": expiration,
        }
    except (ValueError, IndexError):
        return {"underlying": None, "option_type": None, "strike": None, "expiration": None}


# ── Expression evaluation ─────────────────────────────────────────────────────


def _evaluate_rule(expression: str, context: dict[str, Any]) -> bool:
    names = {**context, **EXTRA_NAMES}
    evaluator = EvalWithCompoundTypes(names=names, functions={})
    return bool(evaluator.eval(expression))


# ── Context builder ───────────────────────────────────────────────────────────


def _build_trade_context(trade: Any) -> dict[str, Any]:
    occ_symbol = trade.occ_symbol
    derived = _parse_occ_derived(occ_symbol) if occ_symbol else {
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


# ── DB operations ─────────────────────────────────────────────────────────────


def _serialise_context(context: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for k, v in context.items():
        if isinstance(v, date):
            result[k] = v.isoformat()
        elif isinstance(v, Decimal):
            result[k] = float(v)
        else:
            result[k] = v
    return result


def _book_trade(trade_id: uuid.UUID, session: Session) -> None:
    session.execute(
        text(
            "UPDATE trades SET status = 'BOOKED', booked_at = :now "
            "WHERE id = :id AND status = 'PENDING_BOOKING'"
        ),
        {"now": datetime.now(timezone.utc), "id": str(trade_id)},
    )


def _reject_trade(trade_id: uuid.UUID, rejection_reason: str, session: Session) -> None:
    session.execute(
        text(
            "UPDATE trades SET status = 'REJECTED', rejection_reason = :reason "
            "WHERE id = :id"
        ),
        {"reason": rejection_reason, "id": str(trade_id)},
    )


def _write_audit_log(
    rule_id: uuid.UUID | None,
    rule_name: str,
    trade_id: uuid.UUID,
    action_taken: str,
    context: dict[str, Any],
    rejection_reason: str | None,
    session: Session,
) -> None:
    import json

    serialised = _serialise_context(context)
    session.execute(
        text(
            """INSERT INTO auto_action_audit_log
               (id, rule_id, rule_name, trade_id, action_taken,
                evaluated_context, rejection_reason, fired_at)
               VALUES (:id, :rule_id, :rule_name, :trade_id, :action_taken,
                       :context, :rejection_reason, :fired_at)"""
        ),
        {
            "id": str(uuid.uuid4()),
            "rule_id": str(rule_id) if rule_id else None,
            "rule_name": rule_name,
            "trade_id": str(trade_id),
            "action_taken": action_taken,
            "context": json.dumps(serialised),
            "rejection_reason": rejection_reason,
            "fired_at": datetime.now(timezone.utc),
        },
    )


# ── Main dispatch ─────────────────────────────────────────────────────────────


def maybe_auto_action_sync(trade: Any, session: Session) -> None:
    """Evaluate active auto-action rules against a trade synchronously.

    Called from the Kafka consumer after a trade is committed with
    status == 'PENDING_BOOKING'. Opens its own transaction via the session.

    Args:
        trade: Trade ORM object (consumer models.trade.Trade).
        session: Active synchronous SQLAlchemy session.
    """
    if getattr(trade, "status", None) != "PENDING_BOOKING":
        return

    try:
        rows = session.execute(
            text(
                """SELECT id, name, expression, action, rejection_reason
                   FROM auto_action_rules
                   WHERE is_active = TRUE
                   ORDER BY priority ASC, created_at ASC"""
            )
        ).fetchall()
    except Exception:
        logger.exception("Failed to load auto-action rules for trade %s", trade.id)
        return

    context = _build_trade_context(trade)

    for row in rows:
        rule_id = uuid.UUID(str(row[0]))
        rule_name: str = row[1]
        expression: str = row[2]
        action: str = row[3]
        rejection_reason: str | None = row[4]

        # Evaluation failure → skip rule, continue (FR-010)
        try:
            matched = _evaluate_rule(expression, context)
        except Exception:
            logger.warning(
                "Consumer: rule '%s' (%s) eval error — skipping", rule_name, rule_id
            )
            continue

        if matched:
            # Action failure → log and stop, leave PENDING_BOOKING (FR-018)
            try:
                if action == "book":
                    _book_trade(trade.id, session)
                else:
                    _reject_trade(
                        trade.id,
                        rejection_reason or "Auto-rejected by rule",
                        session,
                    )
                _write_audit_log(
                    rule_id,
                    rule_name,
                    trade.id,
                    action,
                    context,
                    rejection_reason,
                    session,
                )
                session.commit()
                logger.info(
                    "Consumer auto-action: rule='%s' trade=%s action=%s",
                    rule_name,
                    trade.id,
                    action,
                )
            except Exception:
                session.rollback()
                logger.error(
                    "Consumer auto-action operation failed for trade %s rule '%s'",
                    trade.id,
                    rule_name,
                    exc_info=True,
                )
            return  # Stop after first match
