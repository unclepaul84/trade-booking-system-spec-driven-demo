# Quickstart: Auto-Action Rules Engine

**Branch**: `002-auto-action-rules` | **Date**: 2026-05-05

---

## Prerequisites

The full system must already be running:
```bash
docker compose up --build -d
```

---

## Step 1: Create a Rule via API

Create a book rule that auto-books Buy trades on AAPL with > 50 contracts:

```bash
curl -s -X POST http://localhost:8000/api/auto-action-rules \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Auto-book AAPL buys",
    "description": "Automatically book buy trades on AAPL > 50 contracts",
    "expression": "underlying == \"AAPL\" and side == \"Buy\" and quantity > 50",
    "action": "book",
    "is_active": true,
    "priority": 10
  }' | python3 -m json.tool
```

Create a reject rule that rejects small-lot SPY puts:

```bash
curl -s -X POST http://localhost:8000/api/auto-action-rules \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Reject SPY micro-lots",
    "description": "Reject any SPY put trade with quantity < 5",
    "expression": "underlying == \"SPY\" and option_type == \"P\" and quantity < 5",
    "action": "reject",
    "rejection_reason": "SPY put quantity below minimum threshold (5 contracts)",
    "is_active": true,
    "priority": 5
  }' | python3 -m json.tool
```

---

## Step 2: Validate an Expression Without Saving

```bash
curl -s -X POST http://localhost:8000/api/auto-action-rules/validate \
  -H "Content-Type: application/json" \
  -d '{"expression": "side == \"Buy\" and quantity > 100"}' | python3 -m json.tool
# Expected: { "valid": true, "errors": [] }

curl -s -X POST http://localhost:8000/api/auto-action-rules/validate \
  -H "Content-Type: application/json" \
  -d '{"expression": "qty > 100"}' | python3 -m json.tool
# Expected: { "valid": false, "errors": ["Unknown variable 'qty' ..."] }
```

---

## Step 3: Run a What-If Against PENDING_BOOKING Trades

```bash
# Replace <rule-id> with the UUID returned in Step 1
curl -s "http://localhost:8000/api/auto-action-rules/<rule-id>/what-if/trades?limit=20" \
  | python3 -m json.tool
```

Expected response shows `matched` count and per-trade context. No trade statuses change.

---

## Step 4: Run a What-If Against a FIXML Message

```bash
FIXML='<FIXML><TrdCaptRpt ...>...</TrdCaptRpt></FIXML>'

curl -s -X POST "http://localhost:8000/api/auto-action-rules/<rule-id>/what-if/fixml" \
  -H "Content-Type: application/json" \
  -d "{\"fixml_xml\": \"$FIXML\"}" | python3 -m json.tool
```

---

## Step 5: Send a FIXML Message and Verify Auto-Action

Use the existing seed/simulate tool to produce a trade that matches your rule:

```bash
# Via Simulate FIXML page in the UI at http://localhost:5173
# - Paste a two-sided FIXML with underlying=AAPL, side=Buy, qty>50
# - Submit — observe the trade appear as BOOKED (not PENDING_BOOKING) in the blotter
```

Check the audit log to see the rule firing:

```bash
curl -s "http://localhost:8000/api/auto-action-rules/audit-log?limit=5" \
  | python3 -m json.tool
```

---

## Step 6: Disable a Rule

```bash
curl -s -X PUT http://localhost:8000/api/auto-action-rules/<rule-id> \
  -H "Content-Type: application/json" \
  -d '{"is_active": false}' | python3 -m json.tool
```

Subsequent trades will not be auto-acted on by this rule until it is re-enabled.

---

## UI Access

The Auto-Action Rules page is accessible in the React-Admin UI at:
```
http://localhost:5173/#/auto-action-rules
```

Features:
- Rules list with Book/Reject badges and priority ordering
- Click a rule to open the Monaco editor with field reference sidebar
- "Validate" button for expression syntax checking
- What-If panel with two tabs (Existing Trades / FIXML Message)

---

## Running Tests

```bash
# Unit tests for expression evaluation and context building
docker compose exec api pytest api/tests/test_auto_action_service.py -v

# Unit tests for FIXML context parsing
docker compose exec api pytest api/tests/test_auto_action_fixml.py -v
```
