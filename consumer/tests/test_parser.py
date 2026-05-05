"""Unit tests for consumer/parser.py"""
import pytest
from decimal import Decimal

from consumer.parser import parse_fixml, ParseError

VALID_FIXML = """<FIXML xmlns="http://www.fixprotocol.org/FIXML-5-0-SP2">
  <TrdCaptRpt
    RptID="TCR-001"
    ExecID="EXEC-001"
    LastQty="10"
    LastPx="3.50"
    TrdDt="2026-05-04">
    <Instrmt Sym="AAPL" Exch="XCBO" Mat="2026-05-15" PutCall="1" StrkPx="200.00"/>
    <RptSide Side="1" Acct="ACCT-001" ClOrdID="ORD-001"/>
  </TrdCaptRpt>
</FIXML>"""


def test_valid_fixml_extracts_correct_fields():
    result = parse_fixml(VALID_FIXML)
    assert result["report_id"] == "TCR-001"
    assert result["exec_id"] == "EXEC-001"
    assert result["cl_ord_id"] == "ORD-001"
    assert result["quantity"] == 10
    assert result["price"] == Decimal("3.50")
    assert result["trade_date"] == "2026-05-04"
    assert result["account_ref"] == "ACCT-001"
    assert result["exchange_mic"] == "XCBO"
    assert result["side"] == "Buy"


def test_occ_symbol_constructed_from_instrmt():
    result = parse_fixml(VALID_FIXML)
    # AAPL  (6 chars) + 26 + 05 + 15 + C + 200.00*1000=200000 → 00200000
    assert result["occ_symbol"] == "AAPL  260515C00200000"


def test_malformed_xml_raises_parse_error():
    with pytest.raises(ParseError, match="XML parse error"):
        parse_fixml("<not><valid xml>")


def test_wrong_root_element_raises_parse_error():
    xml = """<Fix><TrdCaptRpt RptID="1" LastQty="1" LastPx="1.0" TrdDt="2026-01-01">
        <Instrmt Sym="A" Exch="X"/><RptSide Side="1" Acct="A"/>
    </TrdCaptRpt></Fix>"""
    with pytest.raises(ParseError, match="Unexpected root element"):
        parse_fixml(xml)


def test_missing_trdcaptrpt_raises_parse_error():
    xml = """<FIXML xmlns="http://www.fixprotocol.org/FIXML-5-0-SP2"><Order/></FIXML>"""
    with pytest.raises(ParseError, match="TrdCaptRpt element not found"):
        parse_fixml(xml)


def test_missing_lastqty_raises_parse_error():
    xml = """<FIXML xmlns="http://www.fixprotocol.org/FIXML-5-0-SP2">
      <TrdCaptRpt RptID="1" LastPx="3.5" TrdDt="2026-01-01">
        <Instrmt Sym="AAPL" Exch="XCBO"/>
        <RptSide Side="1" Acct="ACCT-001"/>
      </TrdCaptRpt>
    </FIXML>"""
    with pytest.raises(ParseError, match="LastQty"):
        parse_fixml(xml)


def test_side_mapping_buy():
    result = parse_fixml(VALID_FIXML)
    assert result["side"] == "Buy"


def test_side_mapping_sell():
    xml = VALID_FIXML.replace('Side="1"', 'Side="2"')
    result = parse_fixml(xml)
    assert result["side"] == "Sell"


def test_side_mapping_unknown_stored_verbatim():
    xml = VALID_FIXML.replace('Side="1"', 'Side="99"')
    result = parse_fixml(xml)
    assert result["side"] == "99"


def test_missing_instrmt_raises_parse_error():
    xml = """<FIXML xmlns="http://www.fixprotocol.org/FIXML-5-0-SP2">
      <TrdCaptRpt RptID="1" LastQty="10" LastPx="3.5" TrdDt="2026-01-01">
        <RptSide Side="1" Acct="ACCT-001"/>
      </TrdCaptRpt>
    </FIXML>"""
    with pytest.raises(ParseError, match="Instrmt"):
        parse_fixml(xml)


def test_missing_rptsid_raises_parse_error():
    xml = """<FIXML xmlns="http://www.fixprotocol.org/FIXML-5-0-SP2">
      <TrdCaptRpt RptID="1" LastQty="10" LastPx="3.5" TrdDt="2026-01-01">
        <Instrmt Sym="AAPL" Exch="XCBO"/>
      </TrdCaptRpt>
    </FIXML>"""
    with pytest.raises(ParseError, match="RptSide"):
        parse_fixml(xml)


def test_put_occ_symbol():
    xml = VALID_FIXML.replace('PutCall="1"', 'PutCall="0"')
    result = parse_fixml(xml)
    assert "P" in result["occ_symbol"]
