# Data Model: US Listed Options Trade Booking System

**Branch**: `001-options-trade-booking-system`
**Date**: 2026-05-04
**ORM**: SQLAlchemy 2.x with Alembic migrations
**Database**: PostgreSQL 16

---

## Entity Relationship Overview

```
exchanges ←──── underlyings ←──── option_series
                                       │
                          ┌────────────┘
                          ▼
accounts ────────────► trades ◄──── raw_messages
                                       │
                           ┌───────────┘
                           ▼
                         events
```

---

## Entity: `exchanges`

Stores US options exchange venues, identified by MIC code.

| Column | SQLAlchemy Type | Constraints | Notes |
|---|---|---|---|
| `id` | `UUID` | PK, default `gen_random_uuid()` | |
| `mic` | `String(4)` | UNIQUE, NOT NULL | e.g. `XCBO` |
| `short_name` | `String(20)` | NOT NULL | e.g. `CBOE` |
| `full_name` | `Text` | NOT NULL | e.g. `Chicago Board Options Exchange` |
| `active` | `Boolean` | NOT NULL, default `True` | |
| `created_at` | `DateTime(timezone=True)` | NOT NULL, default `now()` | |
| `updated_at` | `DateTime(timezone=True)` | NOT NULL, default `now()`, onupdate | |

**Seed data** (FR-023):

| MIC | Short | Full Name |
|---|---|---|
| XCBO | CBOE | Chicago Board Options Exchange |
| XARC | NYSE Arca | NYSE Arca Options |
| XPHL | Nasdaq PHLX | Nasdaq PHLX |
| XISE | ISE | Nasdaq ISE |
| XBOS | BOX | BOX Options Exchange |
| XISX | ISE Gemini | Nasdaq ISE Gemini |

---

## Entity: `underlyings`

Tradeable equity symbols that are parents of option series.

| Column | SQLAlchemy Type | Constraints | Notes |
|---|---|---|---|
| `id` | `UUID` | PK, default `gen_random_uuid()` | |
| `symbol` | `String(10)` | UNIQUE, NOT NULL | Ticker, e.g. `AAPL` |
| `description` | `Text` | NULLABLE | Full name |
| `primary_exchange_id` | `UUID` | FK → `exchanges.id`, NULLABLE | |
| `active` | `Boolean` | NOT NULL, default `True` | |
| `created_at` | `DateTime(timezone=True)` | NOT NULL, default `now()` | |
| `updated_at` | `DateTime(timezone=True)` | NOT NULL, default `now()`, onupdate | |

**Relationships**:
- `primary_exchange` → `exchanges` (many-to-one)
- `option_series` → `option_series` (one-to-many)

---

## Entity: `option_series`

A specific listed options contract, identified by its OCC symbol.

| Column | SQLAlchemy Type | Constraints | Notes |
|---|---|---|---|
| `id` | `UUID` | PK, default `gen_random_uuid()` | |
| `occ_symbol` | `String(21)` | UNIQUE, NOT NULL | OCC 21-char canonical form |
| `underlying_id` | `UUID` | FK → `underlyings.id`, NOT NULL | |
| `put_call` | `String(1)` | NOT NULL, CHECK IN ('P','C') | |
| `strike_price` | `Numeric(12,4)` | NOT NULL | |
| `expiration_date` | `Date` | NOT NULL | |
| `lot_size` | `Integer` | NOT NULL, default `100` | |
| `listed_exchange_id` | `UUID` | FK → `exchanges.id`, NOT NULL | |
| `active` | `Boolean` | NOT NULL, default `True` | |
| `created_at` | `DateTime(timezone=True)` | NOT NULL, default `now()` | |
| `updated_at` | `DateTime(timezone=True)` | NOT NULL, default `now()`, onupdate | |

**Validation** (enforced at API layer, not DB layer):
- `occ_symbol` MUST match regex `^[A-Z]{1,6}\s*\d{6}[CP]\d{8}$`
- `expiration_date` MUST be a valid calendar date

**Relationships**:
- `underlying` → `underlyings` (many-to-one)
- `listed_exchange` → `exchanges` (many-to-one)
- `trades` → `trades` (one-to-many)

---

## Entity: `accounts`

Trading accounts used for validation of inbound trades.

| Column | SQLAlchemy Type | Constraints | Notes |
|---|---|---|---|
| `id` | `UUID` | PK, default `gen_random_uuid()` | Internal ID |
| `account_id` | `String(50)` | UNIQUE, NOT NULL | Business key, e.g. `ACCT-001` |
| `account_name` | `Text` | NOT NULL | |
| `account_type` | `String(20)` | NOT NULL, CHECK IN ('proprietary','customer','market-maker') | |
| `clearing_firm` | `String(100)` | NULLABLE | |
| `active` | `Boolean` | NOT NULL, default `True` | |
| `created_at` | `DateTime(timezone=True)` | NOT NULL, default `now()` | |
| `updated_at` | `DateTime(timezone=True)` | NOT NULL, default `now()`, onupdate | |

**Relationships**:
- `trades` → `trades` (one-to-many)

---

## Entity: `raw_messages`

Verbatim record of every Kafka message received, stored before any processing.

| Column | SQLAlchemy Type | Constraints | Notes |
|---|---|---|---|
| `id` | `UUID` | PK, default `gen_random_uuid()` | |
| `received_at` | `DateTime(timezone=True)` | NOT NULL | Wall clock at receipt |
| `kafka_topic` | `String(255)` | NOT NULL | |
| `kafka_partition` | `Integer` | NOT NULL | |
| `kafka_offset` | `BigInteger` | NOT NULL | |
| `raw_xml` | `Text` | NOT NULL | Verbatim FIXML string |
| `parse_status` | `String(20)` | NOT NULL, CHECK IN ('ok','parse_error') | |
| `parse_error_detail` | `Text` | NULLABLE | Human-readable error; null if `ok` |
| `created_at` | `DateTime(timezone=True)` | NOT NULL, default `now()` | |

**Unique constraint**: `(kafka_topic, kafka_partition, kafka_offset)` — prevents duplicate ingestion.

**Relationships**:
- `trade` → `trades` (one-to-one, nullable)

---

## Entity: `trades`

Central trade booking record. Sourced from Kafka (after parsing) or entered manually.

| Column | SQLAlchemy Type | Constraints | Notes |
|---|---|---|---|
| `id` | `UUID` | PK, default `gen_random_uuid()` | |
| `raw_message_id` | `UUID` | FK → `raw_messages.id`, NULLABLE | NULL for manual trades |
| `source` | `String(10)` | NOT NULL, CHECK IN ('kafka','manual') | |
| `status` | `String(20)` | NOT NULL | See status enum below |
| `report_id` | `String(64)` | NULLABLE | FIXML RptID (Tag 571) |
| `exec_id` | `String(64)` | NULLABLE | FIXML ExecID (Tag 17) |
| `cl_ord_id` | `String(64)` | NULLABLE | FIXML ClOrdID (Tag 11) |
| `occ_symbol` | `String(21)` | NULLABLE | As received in FIXML |
| `option_series_id` | `UUID` | FK → `option_series.id`, NULLABLE | Set if symbol validated |
| `side` | `String(20)` | NULLABLE | e.g. `Buy`, `Sell to Open` |
| `quantity` | `Integer` | NULLABLE | |
| `price` | `Numeric(12,4)` | NULLABLE | |
| `trade_date` | `Date` | NULLABLE | |
| `account_ref` | `String(50)` | NULLABLE | Raw account value from FIXML |
| `account_id` | `UUID` | FK → `accounts.id`, NULLABLE | Set if account validated |
| `exchange_mic` | `String(4)` | NULLABLE | Raw exchange MIC from FIXML |
| `validation_errors` | `JSONB` | NULLABLE | Array of error strings; null if none |
| `rejection_reason` | `Text` | NULLABLE | Set on REJECTED |
| `duplicate_of_id` | `UUID` | FK → `trades.id`, NULLABLE | Set if status = DUPLICATE |
| `booked_at` | `DateTime(timezone=True)` | NULLABLE | Set on BOOKED |
| `created_at` | `DateTime(timezone=True)` | NOT NULL, default `now()` | |
| `updated_at` | `DateTime(timezone=True)` | NOT NULL, default `now()`, onupdate | |

**Status enum** (stored as VARCHAR — Postgres CHECK constraint):
```
PARSE_ERROR        — XML parsing failed; no field extraction
VALIDATION_FAILED  — Parsed successfully; ≥1 validation rule failed
PENDING_BOOKING    — All validation rules passed; awaiting booking action
BOOKED             — Booked by a user
REJECTED           — Rejected by a user (rejection_reason required)
DUPLICATE          — Duplicate RptID; refers to original via duplicate_of_id
```

**Relationships**:
- `raw_message` → `raw_messages` (many-to-one)
- `option_series` → `option_series` (many-to-one)
- `account` → `accounts` (many-to-one)
- `duplicate_of` → `trades` (self-referential many-to-one)

---

## Entity: `events`

Lightweight event bus table for consumer→API real-time notification (R-05).

| Column | SQLAlchemy Type | Constraints | Notes |
|---|---|---|---|
| `id` | `UUID` | PK, default `gen_random_uuid()` | |
| `event_type` | `String(30)` | NOT NULL | `new_trade`, `trade_updated`, `new_raw_message` |
| `entity_id` | `UUID` | NOT NULL | ID of the trade or raw_message |
| `payload` | `JSONB` | NOT NULL | Full event payload to broadcast |
| `created_at` | `DateTime(timezone=True)` | NOT NULL, default `now()` | |
| `dispatched` | `Boolean` | NOT NULL, default `False` | Set true after WebSocket broadcast |

**Background task**: FastAPI polls `WHERE dispatched = false ORDER BY created_at` every 500ms, broadcasts each, sets `dispatched = true`. Old dispatched rows may be pruned after 24h.

---

## Validation Rules (Business Logic Layer)

Implemented as a standalone `validation.py` module callable from both the consumer and the API.

| Rule | Fields Used | Error Message Format |
|---|---|---|
| VAL-01 | `occ_symbol` → `option_series.active` | `"Symbol '{occ_symbol}' not found in reference data"` / `"Symbol '{occ_symbol}' is inactive"` |
| VAL-02 | `account_ref` → `accounts.account_id`, `accounts.active` | `"Account '{account_ref}' not found"` / `"Account '{account_ref}' is inactive"` |
| VAL-03 | `exchange_mic` → `exchanges.mic` | `"Exchange '{exchange_mic}' not found in reference data"` |
| VAL-04 | `side` | `"Side '{side}' is not a valid option trade side"` |
| VAL-05 | `quantity` | `"Quantity must be a positive integer greater than zero"` |
| VAL-06 | `price` | `"Price must be a positive decimal greater than zero"` |
| VAL-07 | `trade_date` | `"Trade date '{trade_date}' cannot be in the future"` |
| EDGE-01 | `report_id` → existing `trades.report_id` | Status set to DUPLICATE; no error text |

---

## Alembic Migration Structure

```
api/
├── alembic/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       ├── 001_create_exchanges.py
│       ├── 002_create_underlyings.py
│       ├── 003_create_option_series.py
│       ├── 004_create_accounts.py
│       ├── 005_create_raw_messages.py
│       ├── 006_create_trades.py
│       └── 007_create_events.py
└── alembic.ini
```

Migrations are ordered to respect FK dependencies. Each migration is independently up/downgradeable.
