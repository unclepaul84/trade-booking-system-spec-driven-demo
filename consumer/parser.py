"""FIXML Trade Capture Report parser."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from decimal import Decimal, InvalidOperation

FIXML_NS = "http://www.fixprotocol.org/FIXML-5-0-SP2"

SIDE_MAP: dict[str, str] = {
    "1": "Buy",
    "2": "Sell",
    "3": "Buy minus",
    "4": "Sell plus",
    "5": "Sell short",
    "6": "Sell short exempt",
}

REQUIRED_TCR_ATTRS = ("RptID", "LastQty", "LastPx", "TrdDt")
REQUIRED_INSTRMT_ATTRS = ("Sym", "Exch")
REQUIRED_RPT_SIDE_ATTRS = ("Side", "Acct")


def _find_all_ns(elem: ET.Element, tag: str, ns: str = FIXML_NS) -> list[ET.Element]:
    """Find all direct child elements matching tag, with or without namespace."""
    with_ns = elem.findall(f"{{{ns}}}{tag}")
    if with_ns:
        return with_ns
    return elem.findall(tag)


class ParseError(Exception):
    """Raised when a FIXML message cannot be parsed into trade fields."""


def _find_ns(elem: ET.Element, tag: str, ns: str = FIXML_NS) -> ET.Element | None:
    """Find a child element with or without the FIXML namespace."""
    # Try with namespace first
    child = elem.find(f"{{{ns}}}{tag}")
    if child is not None:
        return child
    # Try without namespace (documents may omit xmlns)
    return elem.find(tag)


def _build_occ_symbol(sym: str, mat: str, put_call: str | None, strk_px: str | None) -> str:
    """Construct OCC 21-char symbol from Instrmt attributes.

    Format: {Sym:<6}{YY}{MM}{DD}{P|C}{StrkPx*1000:08d}
    e.g.    AAPL  260515C00200000
    """
    # Mat is YYYYMMDD (from MMY attribute) or YYYY-MM-DD
    try:
        mat_clean = mat.replace("-", "")
        yy = mat_clean[2:4]
        mm = mat_clean[4:6]
        dd = mat_clean[6:8]
    except IndexError:
        return sym  # cannot construct — return sym verbatim

    # PutCall: 0=Put, 1=Call (or 'P'/'C' if already mapped)
    if put_call in (None, ""):
        pc = ""
    elif put_call == "0":
        pc = "P"
    elif put_call == "1":
        pc = "C"
    elif put_call in ("P", "C"):
        pc = put_call
    else:
        pc = put_call

    if strk_px:
        try:
            strike_int = round(float(strk_px) * 1000)
            strike_str = f"{strike_int:08d}"
        except (ValueError, TypeError):
            strike_str = "00000000"
    else:
        strike_str = "00000000"

    # Left-pad sym to 6 chars
    sym_padded = f"{sym:<6}"
    return f"{sym_padded}{yy}{mm}{dd}{pc}{strike_str}"


def parse_fixml(raw_xml: str) -> dict:
    """Parse a FIXML TrdCaptRpt message and return a dict of trade fields.

    Raises:
        ParseError: With a human-readable message on any structural issue.

    Returns:
        Dict with keys matching trade model fields.
    """
    # Step 1: Parse XML
    try:
        root = ET.fromstring(raw_xml)
    except ET.ParseError as exc:
        raise ParseError(f"XML parse error: {exc}") from exc

    # Step 2: Check root element (allow namespace or bare)
    local_name = root.tag.split("}")[-1] if "}" in root.tag else root.tag
    if local_name != "FIXML":
        raise ParseError(f"Unexpected root element '{local_name}'; expected 'FIXML'")

    # Step 3: Find TrdCaptRpt
    tcr = _find_ns(root, "TrdCaptRpt")
    if tcr is None:
        raise ParseError("Expected TrdCaptRpt element not found")

    # Step 4: Check required TrdCaptRpt attributes
    for attr in REQUIRED_TCR_ATTRS:
        if tcr.get(attr) is None:
            raise ParseError(f"Required attribute '{attr}' missing from TrdCaptRpt")

    # Step 5: Find Instrmt
    instrmt = _find_ns(tcr, "Instrmt")
    if instrmt is None:
        raise ParseError("Required child element 'Instrmt' not found")

    for attr in REQUIRED_INSTRMT_ATTRS:
        if instrmt.get(attr) is None:
            raise ParseError(f"Required attribute '{attr}' missing from Instrmt")

    # Step 6: Find RptSide elements — OCC FIXML requires exactly two (Buy + Sell)
    rpt_sides = _find_all_ns(tcr, "RptSide")
    if len(rpt_sides) < 2:
        raise ParseError(
            f"OCC FIXML requires two RptSide elements (Buy and Sell); found {len(rpt_sides)}"
        )

    for i, rs in enumerate(rpt_sides[:2]):
        for attr in REQUIRED_RPT_SIDE_ATTRS:
            if rs.get(attr) is None:
                raise ParseError(f"Required attribute '{attr}' missing from RptSide[{i}]")

    # Identify buy side (Side=1) and sell side (Side=2)
    buy_side = next((s for s in rpt_sides if s.get("Side") == "1"), rpt_sides[0])
    sell_side = next((s for s in rpt_sides if s.get("Side") == "2"), rpt_sides[1])

    # Step 7: Extract and map fields
    report_id = tcr.get("RptID")
    exec_id = tcr.get("ExecID")

    try:
        quantity = int(tcr.get("LastQty", ""))
    except ValueError:
        raise ParseError(f"Invalid LastQty value: '{tcr.get('LastQty')}'")

    try:
        price = Decimal(tcr.get("LastPx", ""))
    except InvalidOperation:
        raise ParseError(f"Invalid LastPx value: '{tcr.get('LastPx')}'")

    trade_date = tcr.get("TrdDt")  # stored as string; model/DB handles date

    sym = instrmt.get("Sym", "")
    mat = instrmt.get("MMY", "") or instrmt.get("Mat", "")  # MMY is standard FIXML 5.0
    put_call_raw = instrmt.get("PutCall")
    strk_px = instrmt.get("StrkPx")
    exch = instrmt.get("Exch")

    # Build OCC symbol
    if mat:
        occ_symbol = _build_occ_symbol(sym, mat, put_call_raw, strk_px)
    else:
        occ_symbol = sym  # fallback — VAL-01 will fail

    side = SIDE_MAP.get(buy_side.get("Side", ""), buy_side.get("Side", ""))
    account_ref = buy_side.get("Acct")
    cl_ord_id = buy_side.get("ClOrdID")

    contra_side = SIDE_MAP.get(sell_side.get("Side", ""), sell_side.get("Side", ""))
    contra_account_ref = sell_side.get("Acct")

    return {
        "report_id": report_id,
        "exec_id": exec_id,
        "cl_ord_id": cl_ord_id,
        "occ_symbol": occ_symbol,
        "side": side,
        "account_ref": account_ref,
        "contra_side": contra_side,
        "contra_account_ref": contra_account_ref,
        "quantity": quantity,
        "price": price,
        "trade_date": trade_date,
        "exchange_mic": exch,
    }
