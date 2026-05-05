# REST API Contract: Auto-Action Rules

**Service**: FastAPI backend (`api/`)
**Base path**: `/api`
**Date**: 2026-05-05

All endpoints return `application/json`. Error responses follow the existing pattern:
```json
{ "detail": "<human-readable message>" }
```

---

## Resource: Auto-Action Rules

### `GET /api/auto-action-rules`

List all rules ordered by `priority ASC, created_at ASC`.

**Response 200**:
```json
[
  {
    "id": "uuid",
    "name": "string",
    "description": "string | null",
    "expression": "string",
    "action": "book | reject",
    "rejection_reason": "string | null",
    "is_active": true,
    "priority": 0,
    "created_at": "ISO8601",
    "updated_at": "ISO8601 | null"
  }
]
```

---

### `POST /api/auto-action-rules`

Create a new rule. Expression is validated before persistence. Name must be unique.

**Request body**:
```json
{
  "name": "string (required, max 100 chars, unique)",
  "description": "string | null",
  "expression": "string (required, non-empty)",
  "action": "book | reject (required)",
  "rejection_reason": "string (required when action=reject, max 500 chars)",
  "is_active": "boolean (default: true)",
  "priority": "integer (default: 0)"
}
```

**Response 201**: Created rule object (same shape as GET item)

**Response 400**: Expression validation failed
```json
{ "detail": "Expression validation failed", "errors": ["<error message>", ...] }
```

**Response 409**: Duplicate rule name
```json
{ "detail": "A rule named '<name>' already exists" }
```

**Response 422**: Schema validation error (missing required field, wrong type, etc.)

---

### `GET /api/auto-action-rules/{id}`

Get a single rule by ID.

**Response 200**: Rule object
**Response 404**: Rule not found

---

### `PUT /api/auto-action-rules/{id}`

Update an existing rule. Expression is re-validated on update.

**Request body**: Same as POST (all fields optional on update; omitted fields unchanged)

**Response 200**: Updated rule object
**Response 400**: Expression validation failed
**Response 404**: Rule not found
**Response 409**: Duplicate rule name (if name changed to an existing name)
**Response 422**: Schema validation error

---

### `DELETE /api/auto-action-rules/{id}`

Permanently delete a rule. Audit log entries for this rule have `rule_id` set to NULL
(preserved with `rule_name` snapshot).

**Response 204**: No content
**Response 404**: Rule not found

---

## Expression Validation

### `POST /api/auto-action-rules/validate`

Validate a boolean expression without saving it.

**Request body**:
```json
{ "expression": "side == \"Buy\" and quantity > 100" }
```

**Response 200** (valid):
```json
{ "valid": true, "errors": [] }
```

**Response 200** (invalid — always 200, errors in body):
```json
{
  "valid": false,
  "errors": [
    "Unknown variable 'qty' — did you mean 'quantity'?",
    "SyntaxError at position 12: unexpected token"
  ]
}
```

---

## What-If Testing

### `POST /api/auto-action-rules/{id}/what-if/trades`

Evaluate a rule against the last N `PENDING_BOOKING` trades (read-only). Default N=50.

**Query parameters**:
- `limit` (integer, optional, default 50, max 200)

**Response 200**:
```json
{
  "rule_id": "uuid",
  "rule_name": "string",
  "action": "book | reject",
  "total_evaluated": 50,
  "matched": 12,
  "results": [
    {
      "trade_id": "uuid",
      "matched": true,
      "context": {
        "side": "Buy",
        "quantity": 100,
        "price": 2.5,
        "exchange_mic": "XNAS",
        "account_ref": "ACC001",
        "occ_symbol": "AAPL  260117C00150000",
        "underlying": "AAPL",
        "option_type": "C",
        "strike": 150.0,
        "expiration": "2026-01-17",
        "trade_date": "2026-05-05"
      }
    }
  ]
}
```

**Response 404**: Rule not found

---

### `POST /api/auto-action-rules/{id}/what-if/fixml`

Evaluate a rule against a user-supplied FIXML string (read-only). No trade is created.

**Request body**:
```json
{ "fixml_xml": "<FIXML>...</FIXML>" }
```

**Response 200**:
```json
{
  "rule_id": "uuid",
  "rule_name": "string",
  "action": "book | reject",
  "matched": true,
  "context": {
    "side": "Buy",
    "quantity": 50,
    "price": 1.75,
    "exchange_mic": "XCBO",
    "account_ref": "ACC002",
    "occ_symbol": "SPY   260620P00400000",
    "underlying": "SPY",
    "option_type": "P",
    "strike": 400.0,
    "expiration": "2026-06-20",
    "trade_date": "2026-05-05"
  }
}
```

**Response 400**: FIXML parse error
```json
{ "detail": "FIXML parse error: <specific message>" }
```

**Response 404**: Rule not found

---

## Audit Log

### `GET /api/auto-action-rules/audit-log`

List all audit entries, newest first.

**Query parameters**:
- `trade_id` (UUID, optional) — filter by trade
- `rule_id` (UUID, optional) — filter by rule
- `limit` (integer, optional, default 100, max 500)

**Response 200**:
```json
[
  {
    "id": "uuid",
    "rule_id": "uuid | null",
    "rule_name": "string",
    "trade_id": "uuid",
    "action_taken": "book | reject",
    "evaluated_context": { "side": "Buy", "quantity": 100, ... },
    "rejection_reason": "string | null",
    "fired_at": "ISO8601"
  }
]
```
