"""
Standalone trade validation module.

`validate_trade` is a synchronous function callable from both the API
(via run_in_threadpool or sync routes) and the consumer (sync SQLAlchemy).

Returns a list of error strings — empty list means the trade is valid.
"""
from __future__ import annotations

import re
from datetime import date
from typing import Any

OCC_SYMBOL_RE = re.compile(r"^[A-Z]{1,6}\s*\d{6}[CP]\d{8}$")

ALLOWED_SIDES = {
    "Buy",
    "Sell",
    "Buy to Open",
    "Buy to Close",
    "Sell to Open",
    "Sell to Close",
}


def validate_trade(trade_fields: dict[str, Any], db_session: Any) -> list[str]:
    """Validate trade fields against business rules.

    Args:
        trade_fields: Dict with keys matching Trade model column names.
        db_session: A *synchronous* SQLAlchemy Session (not AsyncSession).

    Returns:
        List of human-readable error strings.  Empty list = valid.
    """
    from sqlalchemy import text

    errors: list[str] = []

    occ_symbol = trade_fields.get("occ_symbol")
    account_ref = trade_fields.get("account_ref")
    exchange_mic = trade_fields.get("exchange_mic")
    side = trade_fields.get("side")
    quantity = trade_fields.get("quantity")
    price = trade_fields.get("price")
    trade_date = trade_fields.get("trade_date")

    # VAL-01: occ_symbol must exist and be active in option_series
    if occ_symbol is not None:
        row = db_session.execute(
            text(
                "SELECT active FROM option_series WHERE occ_symbol = :sym LIMIT 1"
            ),
            {"sym": occ_symbol},
        ).fetchone()
        if row is None:
            errors.append(f"VAL-01: occ_symbol '{occ_symbol}' not found in option_series")
        elif not row[0]:
            errors.append(f"VAL-01: occ_symbol '{occ_symbol}' is inactive")
    else:
        errors.append("VAL-01: occ_symbol is required")

    # VAL-02: account_ref must exist and be active in accounts
    if account_ref is not None:
        row = db_session.execute(
            text(
                "SELECT active FROM accounts WHERE account_id = :acct LIMIT 1"
            ),
            {"acct": account_ref},
        ).fetchone()
        if row is None:
            errors.append(f"VAL-02: account_ref '{account_ref}' not found in accounts")
        elif not row[0]:
            errors.append(f"VAL-02: account_ref '{account_ref}' is inactive")
    else:
        errors.append("VAL-02: account_ref is required")

    # VAL-03: exchange_mic must exist in exchanges
    if exchange_mic is not None:
        row = db_session.execute(
            text("SELECT 1 FROM exchanges WHERE mic = :mic LIMIT 1"),
            {"mic": exchange_mic},
        ).fetchone()
        if row is None:
            errors.append(f"VAL-03: exchange_mic '{exchange_mic}' not found in exchanges")
    else:
        errors.append("VAL-03: exchange_mic is required")

    # VAL-04: side must be one of allowed values
    if side is not None:
        if side not in ALLOWED_SIDES:
            errors.append(
                f"VAL-04: side '{side}' is not allowed; "
                f"must be one of {sorted(ALLOWED_SIDES)}"
            )
    else:
        errors.append("VAL-04: side is required")

    # VAL-05: quantity must be a positive integer
    if quantity is not None:
        try:
            qty_int = int(quantity)
            if qty_int <= 0:
                errors.append(f"VAL-05: quantity must be > 0, got {qty_int}")
        except (TypeError, ValueError):
            errors.append(f"VAL-05: quantity must be an integer, got '{quantity}'")
    else:
        errors.append("VAL-05: quantity is required")

    # VAL-06: price must be a positive decimal
    if price is not None:
        try:
            from decimal import Decimal, InvalidOperation
            price_val = Decimal(str(price))
            if price_val <= 0:
                errors.append(f"VAL-06: price must be > 0, got {price_val}")
        except (InvalidOperation, TypeError):
            errors.append(f"VAL-06: price must be a decimal number, got '{price}'")
    else:
        errors.append("VAL-06: price is required")

    # VAL-07: trade_date must not be in the future
    if trade_date is not None:
        if isinstance(trade_date, str):
            from datetime import datetime as dt
            try:
                trade_date = dt.strptime(trade_date, "%Y-%m-%d").date()
            except ValueError:
                errors.append(f"VAL-07: trade_date '{trade_date}' is not a valid date (YYYY-MM-DD)")
                trade_date = None
        if trade_date is not None and trade_date > date.today():
            errors.append(f"VAL-07: trade_date '{trade_date}' is in the future")
    else:
        errors.append("VAL-07: trade_date is required")

    # VAL-08: contra_account_ref must exist and be active
    contra_account_ref = trade_fields.get("contra_account_ref")
    if contra_account_ref is not None:
        row = db_session.execute(
            text(
                "SELECT active FROM accounts WHERE account_id = :acct LIMIT 1"
            ),
            {"acct": contra_account_ref},
        ).fetchone()
        if row is None:
            errors.append(f"VAL-08: contra_account_ref '{contra_account_ref}' not found in accounts")
        elif not row[0]:
            errors.append(f"VAL-08: contra_account_ref '{contra_account_ref}' is inactive")
    else:
        errors.append("VAL-08: contra_account_ref (sell side Acct) is required")

    return errors
