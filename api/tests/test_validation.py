"""Unit tests for api/validation.py"""
from datetime import date, timedelta

import pytest

from validation import validate_trade

VALID_FIELDS = {
    "occ_symbol": "AAPL  260515C00200000",
    "account_ref": "ACCT-001",
    "exchange_mic": "XCBO",
    "side": "Buy",
    "quantity": 10,
    "price": "3.50",
    "trade_date": date.today(),
}


# --- VAL-01: OCC symbol ---

def test_val01_valid_occ_symbol(db_session):
    errors = validate_trade(VALID_FIELDS, db_session)
    assert "VAL-01" not in " ".join(errors)


def test_val01_unknown_occ_symbol(db_session):
    fields = {**VALID_FIELDS, "occ_symbol": "FAKE  260515C00200000"}
    errors = validate_trade(fields, db_session)
    assert any("VAL-01" in e for e in errors)


def test_val01_missing_occ_symbol(db_session):
    fields = {**VALID_FIELDS, "occ_symbol": None}
    errors = validate_trade(fields, db_session)
    assert any("VAL-01" in e for e in errors)


# --- VAL-02: Account ---

def test_val02_valid_account(db_session):
    errors = validate_trade(VALID_FIELDS, db_session)
    assert "VAL-02" not in " ".join(errors)


def test_val02_unknown_account(db_session):
    fields = {**VALID_FIELDS, "account_ref": "UNKNOWN-999"}
    errors = validate_trade(fields, db_session)
    assert any("VAL-02" in e for e in errors)


def test_val02_missing_account(db_session):
    fields = {**VALID_FIELDS, "account_ref": None}
    errors = validate_trade(fields, db_session)
    assert any("VAL-02" in e for e in errors)


# --- VAL-03: Exchange MIC ---

def test_val03_valid_exchange(db_session):
    errors = validate_trade(VALID_FIELDS, db_session)
    assert "VAL-03" not in " ".join(errors)


def test_val03_unknown_exchange(db_session):
    fields = {**VALID_FIELDS, "exchange_mic": "XXXX"}
    errors = validate_trade(fields, db_session)
    assert any("VAL-03" in e for e in errors)


def test_val03_missing_exchange(db_session):
    fields = {**VALID_FIELDS, "exchange_mic": None}
    errors = validate_trade(fields, db_session)
    assert any("VAL-03" in e for e in errors)


# --- VAL-04: Side ---

def test_val04_valid_side_buy(db_session):
    errors = validate_trade(VALID_FIELDS, db_session)
    assert "VAL-04" not in " ".join(errors)


def test_val04_valid_side_sell_to_close(db_session):
    fields = {**VALID_FIELDS, "side": "Sell to Close"}
    errors = validate_trade(fields, db_session)
    assert "VAL-04" not in " ".join(errors)


def test_val04_invalid_side(db_session):
    fields = {**VALID_FIELDS, "side": "Short"}
    errors = validate_trade(fields, db_session)
    assert any("VAL-04" in e for e in errors)


def test_val04_missing_side(db_session):
    fields = {**VALID_FIELDS, "side": None}
    errors = validate_trade(fields, db_session)
    assert any("VAL-04" in e for e in errors)


# --- VAL-05: Quantity ---

def test_val05_valid_quantity(db_session):
    errors = validate_trade(VALID_FIELDS, db_session)
    assert "VAL-05" not in " ".join(errors)


def test_val05_zero_quantity(db_session):
    fields = {**VALID_FIELDS, "quantity": 0}
    errors = validate_trade(fields, db_session)
    assert any("VAL-05" in e for e in errors)


def test_val05_negative_quantity(db_session):
    fields = {**VALID_FIELDS, "quantity": -5}
    errors = validate_trade(fields, db_session)
    assert any("VAL-05" in e for e in errors)


def test_val05_missing_quantity(db_session):
    fields = {**VALID_FIELDS, "quantity": None}
    errors = validate_trade(fields, db_session)
    assert any("VAL-05" in e for e in errors)


# --- VAL-06: Price ---

def test_val06_valid_price(db_session):
    errors = validate_trade(VALID_FIELDS, db_session)
    assert "VAL-06" not in " ".join(errors)


def test_val06_zero_price(db_session):
    fields = {**VALID_FIELDS, "price": "0.00"}
    errors = validate_trade(fields, db_session)
    assert any("VAL-06" in e for e in errors)


def test_val06_negative_price(db_session):
    fields = {**VALID_FIELDS, "price": "-1.50"}
    errors = validate_trade(fields, db_session)
    assert any("VAL-06" in e for e in errors)


def test_val06_missing_price(db_session):
    fields = {**VALID_FIELDS, "price": None}
    errors = validate_trade(fields, db_session)
    assert any("VAL-06" in e for e in errors)


# --- VAL-07: Trade date ---

def test_val07_today_is_valid(db_session):
    fields = {**VALID_FIELDS, "trade_date": date.today()}
    errors = validate_trade(fields, db_session)
    assert "VAL-07" not in " ".join(errors)


def test_val07_past_date_is_valid(db_session):
    fields = {**VALID_FIELDS, "trade_date": date(2024, 1, 1)}
    errors = validate_trade(fields, db_session)
    assert "VAL-07" not in " ".join(errors)


def test_val07_future_date_fails(db_session):
    future = date.today() + timedelta(days=1)
    fields = {**VALID_FIELDS, "trade_date": future}
    errors = validate_trade(fields, db_session)
    assert any("VAL-07" in e for e in errors)


def test_val07_missing_trade_date(db_session):
    fields = {**VALID_FIELDS, "trade_date": None}
    errors = validate_trade(fields, db_session)
    assert any("VAL-07" in e for e in errors)


# --- Multiple failures ---

def test_multiple_rules_fail_simultaneously(db_session):
    fields = {
        "occ_symbol": None,
        "account_ref": None,
        "exchange_mic": None,
        "side": None,
        "quantity": None,
        "price": None,
        "trade_date": None,
    }
    errors = validate_trade(fields, db_session)
    assert len(errors) == 7  # all 7 rules fail


# --- Empty list on valid trade ---

def test_valid_trade_returns_empty_list(db_session):
    errors = validate_trade(VALID_FIELDS, db_session)
    assert errors == []
