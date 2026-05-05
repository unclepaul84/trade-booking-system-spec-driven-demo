"""Unit tests for auto_action_service: validate_expression() and evaluate_rule()."""
from __future__ import annotations

import sys
import os

# Ensure the api package root is on the path when running pytest from the repo root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from services.auto_action_service import (
    ALLOWED_NAMES,
    evaluate_rule,
    validate_expression,
)


# ── validate_expression ────────────────────────────────────────────────────────


class TestValidateExpression:
    def test_valid_simple_expression(self):
        errors = validate_expression('side == "Buy"')
        assert errors == []

    def test_valid_complex_expression(self):
        errors = validate_expression(
            'side == "Buy" and underlying == "AAPL" and quantity > 50'
        )
        assert errors == []

    def test_valid_with_date_builtin(self):
        errors = validate_expression('expiration > date(2025, 6, 1)')
        assert errors == []

    def test_unknown_variable(self):
        errors = validate_expression('qty > 10')
        assert len(errors) == 1
        assert "qty" in errors[0]

    def test_unknown_variable_did_you_mean(self):
        # 'quantty' is close to 'quantity' — did-you-mean hint expected
        errors = validate_expression('quantty > 10')
        assert len(errors) >= 1
        assert "quantty" in errors[0]

    def test_syntax_error(self):
        errors = validate_expression('side == ')
        assert len(errors) >= 1
        assert "syntax" in errors[0].lower() or "error" in errors[0].lower()

    def test_empty_string(self):
        errors = validate_expression('')
        assert len(errors) >= 1

    def test_whitespace_only(self):
        errors = validate_expression('   ')
        assert len(errors) >= 1

    def test_expression_with_multiple_unknown_names(self):
        errors = validate_expression('foo > 0 and bar == "x"')
        # Both foo and bar are unknown
        assert len(errors) >= 2

    def test_all_allowed_names(self):
        # All allowed names should be accepted
        expr = (
            'side == "Buy" and quantity > 0 and price < 10.0 '
            'and exchange_mic == "XCBO" and account_ref == "A" '
            'and occ_symbol == "X" and underlying == "AAPL" '
            'and option_type == "C" and strike < 200 '
            'and trade_date != None'
        )
        errors = validate_expression(expr)
        assert errors == []


# ── evaluate_rule ─────────────────────────────────────────────────────────────


_BASE_CONTEXT = {
    "side": "Buy",
    "quantity": 100,
    "price": 2.5,
    "exchange_mic": "XCBO",
    "account_ref": "ACCT001",
    "occ_symbol": "AAPL  250117C00150000",
    "underlying": "AAPL",
    "option_type": "C",
    "strike": 150.0,
    "expiration": None,
    "trade_date": None,
}


class TestEvaluateRule:
    def test_simple_match(self):
        result = evaluate_rule('side == "Buy"', _BASE_CONTEXT)
        assert result is True

    def test_simple_no_match(self):
        result = evaluate_rule('side == "Sell"', _BASE_CONTEXT)
        assert result is False

    def test_numeric_comparison(self):
        assert evaluate_rule("quantity > 50", _BASE_CONTEXT) is True
        assert evaluate_rule("quantity > 200", _BASE_CONTEXT) is False

    def test_compound_expression(self):
        expr = 'side == "Buy" and underlying == "AAPL" and quantity > 50'
        assert evaluate_rule(expr, _BASE_CONTEXT) is True

    def test_none_field_comparison_returns_false(self):
        # expiration is None — comparing None to a value should evaluate to False
        result = evaluate_rule("expiration != None", _BASE_CONTEXT)
        assert result is False

    def test_option_type_filter(self):
        assert evaluate_rule('option_type == "C"', _BASE_CONTEXT) is True
        assert evaluate_rule('option_type == "P"', _BASE_CONTEXT) is False

    def test_strike_range(self):
        assert evaluate_rule("strike >= 100 and strike <= 200", _BASE_CONTEXT) is True
        assert evaluate_rule("strike > 200", _BASE_CONTEXT) is False

    def test_invalid_expression_raises(self):
        with pytest.raises(Exception):
            evaluate_rule("side == ", _BASE_CONTEXT)
