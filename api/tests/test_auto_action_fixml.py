"""Unit tests for build_context_from_fixml()."""
from __future__ import annotations

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from services.auto_action_service import build_context_from_fixml

VALID_FIXML = """<?xml version="1.0" encoding="UTF-8"?>
<FIXML xmlns="http://www.fixprotocol.org/FIXML-5-0-SP2">
  <TrdCaptRpt RptID="RPT001" LastQty="50" LastPx="2.35" TrdDt="2025-01-17" ExecID="EXEC-001">
    <Instrmt Sym="AAPL" Exch="XCBO" MMY="20250117" PutCall="1" StrkPx="150.0" SecTyp="OPT"/>
    <RptSide Side="1" Acct="ACCT001"/>
    <RptSide Side="2" Acct="ACCT002"/>
  </TrdCaptRpt>
</FIXML>"""

VALID_FIXML_PUT = """<?xml version="1.0" encoding="UTF-8"?>
<FIXML xmlns="http://www.fixprotocol.org/FIXML-5-0-SP2">
  <TrdCaptRpt RptID="RPT002" LastQty="10" LastPx="1.50" TrdDt="2025-03-21" ExecID="EXEC-002">
    <Instrmt Sym="MSFT" Exch="XNAS" MMY="20250321" PutCall="0" StrkPx="400.0" SecTyp="OPT"/>
    <RptSide Side="1" Acct="ACCT003"/>
    <RptSide Side="2" Acct="ACCT004"/>
  </TrdCaptRpt>
</FIXML>"""

FIXML_MISSING_OPTIONAL = """<?xml version="1.0" encoding="UTF-8"?>
<FIXML xmlns="http://www.fixprotocol.org/FIXML-5-0-SP2">
  <TrdCaptRpt RptID="RPT003" LastQty="5" LastPx="0.75">
    <Instrmt Sym="TSLA" Exch="BATS"/>
    <RptSide Side="1" Acct="ACCX"/>
    <RptSide Side="2" Acct="ACCY"/>
  </TrdCaptRpt>
</FIXML>"""

MALFORMED_XML = """<?xml version="1.0"?>
<FIXML>
  <TrdCaptRpt UNCLOSED
"""

NOT_FIXML = """<?xml version="1.0"?>
<FooBar>
  <Baz/>
</FooBar>"""


class TestBuildContextFromFIXML:
    def test_valid_call_all_fields_extracted(self):
        ctx = build_context_from_fixml(VALID_FIXML)
        assert ctx["side"] == "Buy"
        assert ctx["quantity"] == 50
        assert ctx["price"] == pytest.approx(2.35)
        assert ctx["exchange_mic"] == "XCBO"
        assert ctx["account_ref"] == "ACCT001"
        assert ctx["underlying"] == "AAPL"
        assert ctx["option_type"] == "C"
        assert ctx["strike"] == pytest.approx(150.0)
        assert ctx["expiration"] is not None

    def test_valid_put_option(self):
        ctx = build_context_from_fixml(VALID_FIXML_PUT)
        assert ctx["underlying"] == "MSFT"
        assert ctx["option_type"] == "P"
        assert ctx["strike"] == pytest.approx(400.0)

    def test_malformed_xml_raises_value_error(self):
        with pytest.raises(ValueError, match="[Xx][Mm][Ll]|parse"):
            build_context_from_fixml(MALFORMED_XML)

    def test_wrong_root_element_raises_value_error(self):
        with pytest.raises(ValueError, match="[Ff]oo|[Ff]IXML|root|element"):
            build_context_from_fixml(NOT_FIXML)

    def test_missing_optional_fields_sets_none_defaults(self):
        ctx = build_context_from_fixml(FIXML_MISSING_OPTIONAL)
        # No PutCall, no StrkPx, no TrdDt → derived fields should be None
        assert ctx["option_type"] is None
        assert ctx["strike"] is None
        assert ctx["trade_date"] is None
        # But we still get what we can
        assert ctx["underlying"] == "TSLA"
        assert ctx["quantity"] == 5
        assert ctx["exchange_mic"] == "BATS"
