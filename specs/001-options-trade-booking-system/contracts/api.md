# API Contract: REST Endpoints

**Branch**: `001-options-trade-booking-system`
**Date**: 2026-05-04
**Base URL**: `http://localhost:3001` (dev) — configurable via `API_BASE_URL` env var
**Response Format**: All endpoints return `application/json`
**Pagination**: React-Admin v5 `ra-data-simple-rest` style — query params `range=[0,24]` (JSON array, inclusive; offset = range[0], limit = range[1]-range[0]+1), `sort=["field","ASC"]` (JSON array), `filter={...}` (JSON object); `X-Total-Count` response header. Legacy `_start`/`_end`/`_sort`/`_order` flat params are also accepted as a fallback via the shared `parse_list_params` dependency.

---

## Global Conventions

### Pagination (list endpoints)
Query params: `_start=0&_end=10&_sort=created_at&_order=DESC`
Response header: `X-Total-Count: 142`
Response body: JSON array of resource objects

### Error Response
```json
{
  "detail": "Human-readable error message",
  "errors": ["field1: validation error", "field2: validation error"]
}
```

### Common Fields
All resources include `id` (UUID string), `created_at` (ISO 8601 UTC), `updated_at` (ISO 8601 UTC).

---

## Resource: Exchanges

### `GET /api/exchanges`
List exchanges. Supports filtering by `active`.

**Query params**: `_start`, `_end`, `_sort`, `_order`, `active` (bool)

**Response 200**:
```json
[
  {
    "id": "uuid",
    "mic": "XCBO",
    "short_name": "CBOE",
    "full_name": "Chicago Board Options Exchange",
    "active": true,
    "created_at": "2026-05-04T00:00:00Z",
    "updated_at": "2026-05-04T00:00:00Z"
  }
]
```

### `GET /api/exchanges/:id`
**Response 200**: Single exchange object (same shape as list item)
**Response 404**: `{"detail": "Exchange not found"}`

### `POST /api/exchanges`
**Request body**:
```json
{
  "mic": "XNSE",
  "short_name": "NSE",
  "full_name": "New Exchange",
  "active": true
}
```
**Response 201**: Created exchange object
**Response 422**: `{"detail": "MIC code already exists"}`

### `PUT /api/exchanges/:id`
**Request body**: Same as POST (all fields, full replace)
**Response 200**: Updated exchange object
**Response 404**: `{"detail": "Exchange not found"}`

### `DELETE /api/exchanges/:id`
**Response 200**: `{"id": "uuid"}`
**Response 404**: `{"detail": "Exchange not found"}`
**Response 409**: `{"detail": "Exchange in use by underlyings or option series"}` (FK constraint)

---

## Resource: Underlyings

### `GET /api/underlyings`
**Query params**: `_start`, `_end`, `_sort`, `_order`, `active` (bool)

**Response 200**:
```json
[
  {
    "id": "uuid",
    "symbol": "AAPL",
    "description": "Apple Inc.",
    "primary_exchange_id": "uuid",
    "active": true,
    "created_at": "...",
    "updated_at": "..."
  }
]
```

### `GET /api/underlyings/:id`
**Response 200**: Single underlying object
**Response 404**: `{"detail": "Underlying not found"}`

### `POST /api/underlyings`
**Request body**:
```json
{
  "symbol": "NVDA",
  "description": "NVIDIA Corporation",
  "primary_exchange_id": "uuid",
  "active": true
}
```
**Response 201**: Created underlying object
**Response 422**: `{"detail": "Symbol already exists"}`

### `PUT /api/underlyings/:id`
**Request body**: Same as POST
**Response 200**: Updated underlying object

### `DELETE /api/underlyings/:id`
**Response 200**: `{"id": "uuid"}`
**Response 409**: `{"detail": "Underlying in use by option series"}`

---

## Resource: Option Series

### `GET /api/option-series`
**Query params**: `_start`, `_end`, `_sort`, `_order`, `active` (bool), `underlying_id` (uuid), `put_call` (P|C)

**Response 200**:
```json
[
  {
    "id": "uuid",
    "occ_symbol": "AAPL  260515C00200000",
    "underlying_id": "uuid",
    "put_call": "C",
    "strike_price": "200.0000",
    "expiration_date": "2026-05-15",
    "lot_size": 100,
    "listed_exchange_id": "uuid",
    "active": true,
    "created_at": "...",
    "updated_at": "..."
  }
]
```

### `GET /api/option-series/:id`
**Response 200**: Single option series object
**Response 404**: `{"detail": "Option series not found"}`

### `POST /api/option-series`
**Request body**:
```json
{
  "occ_symbol": "AAPL  260515C00200000",
  "underlying_id": "uuid",
  "put_call": "C",
  "strike_price": "200.00",
  "expiration_date": "2026-05-15",
  "lot_size": 100,
  "listed_exchange_id": "uuid",
  "active": true
}
```
**Response 201**: Created option series object
**Response 422**:
```json
{
  "detail": "Validation failed",
  "errors": ["occ_symbol: does not match OCC symbology format"]
}
```

### `PUT /api/option-series/:id`
**Request body**: Same as POST
**Response 200**: Updated option series object

### `DELETE /api/option-series/:id`
**Response 200**: `{"id": "uuid"}`

---

## Resource: Accounts

### `GET /api/accounts`
**Query params**: `_start`, `_end`, `_sort`, `_order`, `active` (bool), `account_type` (proprietary|customer|market-maker)

**Response 200**:
```json
[
  {
    "id": "uuid",
    "account_id": "ACCT-001",
    "account_name": "Prop Desk Alpha",
    "account_type": "proprietary",
    "clearing_firm": "Goldman Sachs",
    "active": true,
    "created_at": "...",
    "updated_at": "..."
  }
]
```

### `GET /api/accounts/:id`
**Response 200**: Single account object
**Response 404**: `{"detail": "Account not found"}`

### `POST /api/accounts`
**Request body**:
```json
{
  "account_id": "ACCT-005",
  "account_name": "MM Desk Beta",
  "account_type": "market-maker",
  "clearing_firm": "Virtu Financial",
  "active": true
}
```
**Response 201**: Created account object
**Response 422**: `{"detail": "Account ID already exists"}`

### `PUT /api/accounts/:id`
**Request body**: Same as POST (full replace)
**Response 200**: Updated account object

### `DELETE /api/accounts/:id`
**Response 200**: `{"id": "uuid"}`

---

## Resource: Trades

### `GET /api/trades`
**Query params**: `range`, `sort`, `filter` (RA v5 format); also accepts `_start`, `_end`, `_sort`, `_order` (legacy). Filter keys inside `filter={}`: `status`, `occ_symbol` (ilike), `account_ref` (ilike; matches buy-side `account_ref` OR sell-side `contra_account_ref`), `source` (kafka|manual), `trade_date_from` (ISO date), `trade_date_to` (ISO date)

**Response 200**:
```json
[
  {
    "id": "uuid",
    "raw_message_id": "uuid",
    "source": "kafka",
    "status": "PENDING_BOOKING",
    "report_id": "TCR-001",
    "exec_id": "EXEC-001",
    "cl_ord_id": "ORD-001",
    "occ_symbol": "AAPL  260515C00200000",
    "option_series_id": "uuid",
    "side": "Buy",
    "contra_side": "Sell",
    "contra_account_ref": "ACCT-003",
    "contra_account_id": "uuid",
    "quantity": 10,
    "price": "3.5000",
    "trade_date": "2026-05-04",
    "account_ref": "ACCT-001",
    "account_id": "uuid",
    "exchange_mic": "XCBO",
    "validation_errors": null,
    "rejection_reason": null,
    "duplicate_of_id": null,
    "booked_at": null,
    "created_at": "...",
    "updated_at": "..."
  }
]
```

### `GET /api/trades/:id`
**Response 200**: Single trade object (same shape)
**Response 404**: `{"detail": "Trade not found"}`

### `POST /api/trades`
Create a manual trade.

**Request body**:
```json
{
  "occ_symbol": "AAPL  260515C00200000",
  "side": "Buy to Open",
  "quantity": 5,
  "price": "3.25",
  "trade_date": "2026-05-04",
  "account_ref": "ACCT-001",
  "exchange_mic": "XCBO"
}
```
**Response 201**: Created trade object (after validation runs; status may be PENDING_BOOKING or VALIDATION_FAILED)

### `PUT /api/trades/:id`
Edit any field of a trade (allowed on all statuses).

**Request body**: Same fields as POST (all fields optional — partial update)
**Response 200**: Updated trade object (status unchanged; use `/revalidate` to trigger re-validation)

### `POST /api/trades/:id/revalidate`
Re-run all validation rules on the current trade field values.

**Request body**: None
**Response 200**:
```json
{
  "id": "uuid",
  "status": "PENDING_BOOKING",
  "validation_errors": null
}
```

### `POST /api/trades/:id/book`
Book a trade. Only valid when status is `PENDING_BOOKING`.

**Request body**: None
**Response 200**:
```json
{
  "id": "uuid",
  "status": "BOOKED",
  "booked_at": "2026-05-04T14:30:00Z"
}
```
**Response 409**: `{"detail": "Trade cannot be booked from status VALIDATION_FAILED"}`

### `POST /api/trades/:id/reject`
Reject a trade. Valid for any non-DUPLICATE status.

**Request body**:
```json
{
  "rejection_reason": "Trade entered in error — wrong expiry."
}
```
**Response 200**:
```json
{
  "id": "uuid",
  "status": "REJECTED",
  "rejection_reason": "Trade entered in error — wrong expiry."
}
```
**Response 422**: `{"detail": "rejection_reason is required"}`

---

## Resource: Raw Messages

### `GET /api/raw-messages`
**Query params**: `_start`, `_end`, `_sort`, `_order`, `parse_status` (ok|parse_error), `received_from` (ISO datetime), `received_to` (ISO datetime)

**Response 200**:
```json
[
  {
    "id": "uuid",
    "received_at": "2026-05-04T14:00:00Z",
    "kafka_topic": "trade-inbound",
    "kafka_partition": 0,
    "kafka_offset": 42,
    "parse_status": "ok",
    "parse_error_detail": null,
    "trade_id": "uuid",
    "created_at": "..."
  }
]
```
Note: `raw_xml` is NOT returned in list responses (avoid large payloads). Only in `GET /api/raw-messages/:id`.

### `GET /api/raw-messages/:id`
**Response 200**: Full raw message object including `raw_xml` field.
```json
{
  "id": "uuid",
  "received_at": "2026-05-04T14:00:00Z",
  "kafka_topic": "trade-inbound",
  "kafka_partition": 0,
  "kafka_offset": 42,
  "raw_xml": "<FIXML xmlns=\"...\">...</FIXML>",
  "parse_status": "ok",
  "parse_error_detail": null,
  "trade_id": "uuid",
  "created_at": "..."
}
```
**Response 404**: `{"detail": "Raw message not found"}`

---

## Resource: System

### `GET /api/health`
**Response 200**:
```json
{
  "status": "healthy",
  "database": "connected",
  "timestamp": "2026-05-04T14:00:00Z"
}
```

### `GET /api/config/kafka`
Returns current Kafka configuration (read-only; sourced from env vars).

**Response 200**:
```json
{
  "bootstrap_servers": "kafka:9092",
  "topic": "trade-inbound",
  "consumer_group": "trade-booking-consumer",
  "auto_offset_reset": "earliest"
}
```

### `GET /api/kafka-status`
Returns current consumer connectivity status (polled by UI header indicator).

**Response 200**:
```json
{
  "status": "connected",
  "seconds_since_heartbeat": 1.23
}
```
`status` values: `connected` | `disconnected` | `reconnecting`
`seconds_since_heartbeat`: seconds since last consumer heartbeat event; `null` if no heartbeat has ever been received.

### `GET /api/dashboard`
Returns aggregate counts and recent activity for the Dashboard page.

**Response 200**:
```json
{
  "trade_counts": {
    "PENDING_BOOKING": 12,
    "BOOKED": 45,
    "REJECTED": 3,
    "VALIDATION_FAILED": 5,
    "PARSE_ERROR": 2,
    "DUPLICATE": 1
  },
  "kafka_status": "connected",
  "recent_activity": [
    {
      "trade_id": "uuid",
      "occ_symbol": "AAPL  260515C00200000",
      "status": "BOOKED",
      "timestamp": "2026-05-04T14:30:00Z"
    }
  ]
}
```

---

## Resource: Simulate

### `POST /api/simulate/fixml`
Publish a raw FIXML message directly to the Kafka `trade-inbound` topic for testing and simulation. The Kafka consumer will pick it up and process it as a normal inbound message.

**Request body**:
```json
{
  "xml": "<?xml version=\"1.0\" encoding=\"UTF-8\"?><FIXML xmlns=\"...\">...</FIXML>"
}
```
**Response 202**:
```json
{
  "status": "accepted",
  "message_id": "4C7BFE30",
  "topic": "trade-inbound"
}
```
**Response 422**: `{"detail": "xml field must not be empty"}`
**Response 502**: `{"detail": "Failed to publish to Kafka: <error detail>"}`

---

## WebSocket Contract

### ~~`WS /ws`~~ *(Not implemented — replaced by client-side polling)*

The implementation uses client-side polling (every 3 seconds via `setInterval`) instead of WebSocket push. All resource lists and the Dashboard fetch from REST endpoints on a timer. There is no WebSocket endpoint in the current implementation.

**Reconnect**: Client MUST implement exponential backoff reconnection (1s, 2s, 4s, max 30s).
