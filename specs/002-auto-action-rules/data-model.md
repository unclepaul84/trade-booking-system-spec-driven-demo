# Data Model: Auto-Action Rules Engine

**Branch**: `002-auto-action-rules` | **Phase**: 1 | **Date**: 2026-05-05

---

## New Tables

### `auto_action_rules`

Stores user-defined rules. One rule = one expression + one action.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `UUID` | PK, not null, default `uuid4()` | Surrogate primary key |
| `name` | `VARCHAR(100)` | not null, **UNIQUE** | Human-readable rule name (must be unique — FR-017) |
| `description` | `TEXT` | nullable | Optional explanation |
| `expression` | `TEXT` | not null | Python-like boolean expression (validated via simpleeval) |
| `action` | `VARCHAR(10)` | not null, CHECK(`action IN ('book','reject')`) | Action to take when expression is true |
| `rejection_reason` | `VARCHAR(500)` | nullable | Required when `action = 'reject'`; recorded on the trade (FR-003) |
| `is_active` | `BOOLEAN` | not null, default `TRUE` | Whether the rule participates in evaluation |
| `priority` | `INTEGER` | not null, default `0` | Lower number = evaluated first; ties broken by `created_at ASC` |
| `created_at` | `TIMESTAMPTZ` | not null, server default `now()` | Creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | nullable, auto-updated on update | Last modification timestamp |

**Indexes**: Covering index on `(is_active, priority, created_at)` for efficient ordered evaluation sweep.

**Constraint note**: `rejection_reason` NOT NULL enforcement when `action = 'reject'` is applied at the API (Pydantic schema) layer, not at the DB layer, for clarity and error messaging.

---

### `auto_action_audit_log`

Append-only. One row per rule firing. Never updated or deleted through the API.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | `UUID` | PK, not null, default `uuid4()` | Surrogate primary key |
| `rule_id` | `UUID` | not null, FK → `auto_action_rules.id` ON DELETE SET NULL | Rule that fired (nullable after deletion) |
| `rule_name` | `VARCHAR(100)` | not null | Snapshot of rule name at time of firing (preserved after rule deletion) |
| `trade_id` | `UUID` | not null, FK → `trades.id` | Trade that was acted on |
| `action_taken` | `VARCHAR(10)` | not null | `'book'` or `'reject'` |
| `evaluated_context` | `JSONB` | not null | Full context dict at time of evaluation (all 11 fields) |
| `rejection_reason` | `VARCHAR(500)` | nullable | Snapshot of rejection reason at time of firing |
| `fired_at` | `TIMESTAMPTZ` | not null, server default `now()` | When the rule fired |

**Indexes**: `(trade_id)` for trade-detail lookups; `(rule_id)` for rule-history lookups.

**Note**: `rule_id` is SET NULL (not CASCADE DELETE) so audit records survive rule deletion. `rule_name` preserves the name snapshot for readability post-deletion.

---

## Evaluation Context Fields

The `TradeContext` dict built from a `Trade` record and exposed to rule expressions:

| Variable | Python Type | Source | Notes |
|---|---|---|---|
| `side` | `str` | `trade.side` | e.g. `"Buy"`, `"Sell"`, `"Buy to Open"` |
| `quantity` | `int` | `trade.quantity` | Integer lots |
| `price` | `float` | `float(trade.price)` | Premium per share |
| `exchange_mic` | `str` | `trade.exchange_mic` | ISO 10383 MIC code e.g. `"XNAS"` |
| `account_ref` | `str` | `trade.account_ref` | Account identifier string |
| `occ_symbol` | `str` | `trade.occ_symbol` | Full 21-char OCC symbol |
| `underlying` | `str` | OCC symbol chars 0–5, stripped | e.g. `"AAPL"` |
| `option_type` | `str` | OCC symbol char 12 | `"C"` or `"P"` |
| `strike` | `float` | OCC symbol last 8 digits / 1000.0 | e.g. `150.0` |
| `expiration` | `datetime.date` | OCC symbol chars 6–11 (`YYMMDD`) | Expiry date object |
| `trade_date` | `datetime.date` | `trade.trade_date` | Trade date |

**Missing field handling**: If a trade field is None (e.g. occ_symbol absent), derived fields
(`underlying`, `option_type`, `strike`, `expiration`) are set to `None`. Expressions that
compare None to a value evaluate to False without raising an error (simpleeval default).

---

## Migration Sequence

| Migration | File | Action |
|---|---|---|
| 009 | `009_create_auto_action_rules.py` | Create `auto_action_rules` table |
| 010 | `010_create_auto_action_audit_log.py` | Create `auto_action_audit_log` table |

---

## Relationship to Existing Models

```
trades (existing)
  └── auto_action_audit_log.trade_id  (FK, many audit entries per trade)

auto_action_rules (new)
  └── auto_action_audit_log.rule_id   (FK SET NULL, many audit entries per rule)
```

No changes to the existing `trades` table — all rule-related data is stored in the new tables.
The `trades.rejection_reason` column (already exists) is populated by the auto-reject action
using the rule's `rejection_reason` field value.
