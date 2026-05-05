# FIXML Message Contract

**Branch**: `001-options-trade-booking-system`
**Date**: 2026-05-04
**Standard**: FIXML 5.0 SP2 — Trade Capture Report (`<TrdCaptRpt>`)
**Kafka Topic**: `trade-inbound` (default; configurable)
**Encoding**: UTF-8 XML

---

## Expected Message Structure

Trade Capture Reports are **two-sided**: `<RptSide Side="1">` is the buy side and `<RptSide Side="2">` is the sell side. Both sides MUST be present; validation fails if either account is unknown or inactive.

```xml
<FIXML xmlns="http://www.fixprotocol.org/FIXML-5-0-SP2">
  <TrdCaptRpt
    RptID="TCR-20260504-001"
    ExecID="EXEC-001"
    TrdTyp="0"
    LastQty="10"
    LastPx="3.50"
    TrdDt="2026-05-04"
    BizDt="2026-05-04">
    <Instrmt
      Sym="AAPL"
      CFI="OCESXX"
      PutCall="1"
      StrkPx="200.00"
      Mat="2026-05-15"
      Exch="XCBO"/>
    <RptSide
      Side="1"
      Acct="ACCT-001"
      ClOrdID="ORD-20260504-001"/>
    <RptSide
      Side="2"
      Acct="ACCT-003"/>
  </TrdCaptRpt>
</FIXML>
```

---

## Field Extraction Mapping

| FIXML Attribute | Parent Element | FIX Tag | Internal Field | Type | Required |
|---|---|---|---|---|---|
| `RptID` | `<TrdCaptRpt>` | 571 | `report_id` | String | Yes |
| `ExecID` | `<TrdCaptRpt>` | 17 | `exec_id` | String | No |
| `TrdTyp` | `<TrdCaptRpt>` | 828 | trade_type (informational) | String | No |
| `LastQty` | `<TrdCaptRpt>` | 32 | `quantity` | Integer | Yes |
| `LastPx` | `<TrdCaptRpt>` | 31 | `price` | Decimal | Yes |
| `TrdDt` | `<TrdCaptRpt>` | 75 | `trade_date` | Date (YYYY-MM-DD) | Yes |
| `BizDt` | `<TrdCaptRpt>` | 715 | business_date (informational) | Date | No |
| `Sym` | `<Instrmt>` | 55 | Used to look up `occ_symbol` components | String | Yes |
| `CFI` | `<Instrmt>` | 461 | CFI code (informational) | String | No |
| `PutCall` | `<Instrmt>` | 201 | put_call component (`0`=Put, `1`=Call) | String | No |
| `StrkPx` | `<Instrmt>` | 202 | strike_price component | Decimal | No |
| `Mat` | `<Instrmt>` | 541 | expiration_date component | Date | No |
| `Exch` | `<Instrmt>` | 207 | `exchange_mic` | String (MIC) | Yes |
| `Side` | `<RptSide>` (Side="1") | 54 | `side` | String (mapped below) | Yes |
| `Acct` | `<RptSide>` (Side="1") | 1 | `account_ref` | String | Yes |
| `ClOrdID` | `<RptSide>` (Side="1") | 11 | `cl_ord_id` | String | No |
| `Side` | `<RptSide>` (Side="2") | 54 | `contra_side` | String (mapped below) | No |
| `Acct` | `<RptSide>` (Side="2") | 1 | `contra_account_ref` | String | No |

---

## Symbol Resolution

The `occ_symbol` stored in the `trades` table is the canonical OCC 21-character symbol used to look up `option_series`. It is constructed from the `<Instrmt>` child element during parsing using the attributes `Sym`, `Mat`, `PutCall`, and `StrkPx`:

```
occ_symbol = f"{Sym:<6}{Mat[2:4]}{Mat[5:7]}{Mat[8:10]}{P_or_C}{round(float(StrkPx)*1000):08d}"
```

The consumer first attempts to match the constructed `occ_symbol` against `option_series.occ_symbol`. If no match is found, `occ_symbol` from the message is stored verbatim and VAL-01 fails.

---

## Side Mapping

| FIXML `Side` value (Tag 54) | Internal `side` string |
|---|---|
| `1` | `Buy` |
| `2` | `Sell` |
| `3` | `Buy minus` |
| `4` | `Sell plus` |
| `5` | `Sell short` |
| `6` | `Sell short exempt` |
| Any other | Stored verbatim; fails VAL-04 |

Note: The actual side value used for options (buy to open, sell to close, etc.) is often conveyed via the `PosMaintRptID` or custom tag; for this demo the raw Side value is stored and the 6-value validation in VAL-04 applies.

---

## Parse Error Handling

| Condition | `parse_status` | `parse_error_detail` example |
|---|---|---|
| Not valid XML | `parse_error` | `"XML parse error at line 3: mismatched tag"` |
| Valid XML but root not `<FIXML>` | `parse_error` | `"Unexpected root element 'Fix'; expected 'FIXML'"` |
| Valid FIXML but no `<TrdCaptRpt>` child | `parse_error` | `"Expected TrdCaptRpt element not found"` |
| Missing required field (`LastQty`, `TrdDt`, etc.) | `parse_error` | `"Required attribute 'LastQty' missing from TrdCaptRpt"` |
| `<Instrmt>` or `<RptSide>` child missing | `parse_error` | `"Required child element 'Instrmt' not found"` |

---

## Sample Messages

### Valid Trade
```xml
<FIXML xmlns="http://www.fixprotocol.org/FIXML-5-0-SP2">
  <TrdCaptRpt RptID="TCR-001" ExecID="EX-001" TrdTyp="0"
              LastQty="10" LastPx="3.50" TrdDt="2026-05-04" BizDt="2026-05-04">
    <Instrmt Sym="AAPL" PutCall="1" StrkPx="200.00" Mat="2026-05-15" Exch="XCBO"/>
    <RptSide Side="1" Acct="ACCT-001" ClOrdID="ORD-001"/>
  </TrdCaptRpt>
</FIXML>
```

### Valid Structure but Unknown Account → VALIDATION_FAILED
```xml
<FIXML xmlns="http://www.fixprotocol.org/FIXML-5-0-SP2">
  <TrdCaptRpt RptID="TCR-002" ExecID="EX-002" TrdTyp="0"
              LastQty="5" LastPx="1.75" TrdDt="2026-05-04" BizDt="2026-05-04">
    <Instrmt Sym="SPY" PutCall="0" StrkPx="500.00" Mat="2026-06-20" Exch="XARC"/>
    <RptSide Side="2" Acct="UNKNOWN-ACCT" ClOrdID="ORD-002"/>
  </TrdCaptRpt>
</FIXML>
```

### Malformed XML → PARSE_ERROR
```xml
<FIXML xmlns="http://www.fixprotocol.org/FIXML-5-0-SP2">
  <TrdCaptRpt RptID="TCR-003"
    <!-- missing closing tag -->
```
