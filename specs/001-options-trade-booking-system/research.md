# Research: US Listed Options Trade Booking System

**Branch**: `001-options-trade-booking-system`
**Date**: 2026-05-04
**Status**: Complete — no NEEDS CLARIFICATION items remain

---

## R-01: confluent-kafka-python Integration Pattern

**Decision**: Run the Kafka consumer as a **standalone Python process** (`consumer/main.py`) using a **synchronous `poll()` loop in a daemon thread**. The consumer is not embedded inside the FastAPI process.

**Rationale**:
- `confluent-kafka-python` is synchronous (librdkafka C bindings). Calling `poll()` from within FastAPI's asyncio event loop would block the loop.
- The constitution mandates `confluent-kafka-python` — aiokafka is excluded.
- A dedicated process (separate docker-compose service) gives clean restarts, independent logs, and isolation from the API.
- Within the consumer process, a `threading.Thread` running the poll loop is the idiomatic pattern per Confluent's own examples.
- Offset commits are done manually after each message is successfully written to the database.

**Alternatives considered**:
- *aiokafka* — Excluded by constitution.
- *asyncio run_in_executor* — Adds latency per message; not idiomatic for persistent consumers.
- *multiprocessing.Process inside the API service* — More isolation but unnecessary complexity for a demo; separate docker-compose service achieves the same.

**Pattern**:
```python
class KafkaConsumerThread(threading.Thread):
    def run(self):
        self.consumer.subscribe(['trade-inbound'])
        while not self._stop.is_set():
            msg = self.consumer.poll(timeout=1.0)
            if msg is None:
                continue
            if msg.error():
                log_error(msg.error())
            else:
                process_message(msg)
                self.consumer.commit()
```

---

## R-02: React-Admin 5 Data Provider for FastAPI

**Decision**: Use **`ra-data-simple-rest`** adapter with a custom `httpClient` that injects required headers. FastAPI endpoints return `X-Total-Count` response header for pagination.

**Rationale**:
- `ra-data-simple-rest` is React-Admin's official lightweight adapter for RESTful APIs.
- Accepts a `countHeader` parameter (3rd constructor arg) so the total count is read from `X-Total-Count` rather than `Content-Range`, simplifying CORS configuration.
- FastAPI adds the header trivially: `Response.headers["X-Total-Count"] = str(total)`.
- No JSON:API or GraphQL complexity needed.

**Alternatives considered**:
- *Custom dataProvider from scratch* — ~200 lines; verbose; only worth it for highly non-standard APIs.
- *ra-data-json-server* — Expects `_sort`/`_order`/`_start`/`_limit` query param dialect and `Content-Range`; would require FastAPI to emulate json-server behavior.

**FastAPI contract per resource endpoint**:
```python
@router.get("/trades")
def list_trades(
    _start: int = 0, _end: int = 10,
    _sort: str = "created_at", _order: str = "DESC",
    response: Response = None
):
    items, total = service.list(skip=_start, limit=_end - _start, sort=_sort, order=_order)
    response.headers["X-Total-Count"] = str(total)
    return items
```

Note: `ra-data-simple-rest` sends `_start`, `_end`, `_sort`, `_order` as query params. FastAPI must accept and map these.

---

## R-03: Alembic Migrations in Docker Compose

**Decision**: Use a **dedicated `migrate` docker-compose service** that runs `alembic upgrade head` and exits. The `api` and `consumer` services declare `depends_on: migrate: condition: service_completed_successfully`.

**Rationale**:
- Ensures schema is complete before any process tries to use the database.
- Alembic's `upgrade head` is idempotent — safe to run on every `docker compose up`.
- Errors surface clearly as migration failures, not as opaque API crashes.
- Avoids the multi-replica race condition of running migrations at app startup.

**Alternatives considered**:
- *Run at API startup via FastAPI `lifespan`* — Works for single-instance, but entangles application lifecycle with schema management.
- *Manual migrations* — Violates FR-070 (single `docker compose up` requirement).

**docker-compose.yml pattern**:
```yaml
migrate:
  build: ./api
  command: alembic upgrade head
  depends_on:
    db:
      condition: service_healthy

api:
  depends_on:
    migrate:
      condition: service_completed_successfully
```

---

## R-04: WebSocket Broadcast Pattern

**Decision**: Use **FastAPI's built-in `@app.websocket()` endpoint** with an **in-memory `ConnectionManager`** class that maintains a list of active `WebSocket` connections and broadcasts JSON events to all connected clients.

**Rationale**:
- Native Starlette/FastAPI support; no external library.
- Sufficient for a single-instance demo; no Redis or multi-process pubsub needed.
- Push payload is minimal (3 fields) — client fetches fresh row data via REST on receipt.
- React-Admin has no built-in WebSocket support; client uses `useEffect` with the native `WebSocket` API and calls `useRefresh()` or query invalidation on event receipt.

**Alternatives considered**:
- *Server-Sent Events (SSE)* — Simpler (no framing, works over HTTP), but can't send from client to server. For a future "subscribe to specific trade" feature, WebSocket is more extensible. WebSocket chosen for flexibility.
- *`encode/broadcaster` with Redis backend* — Better for multi-replica; overkill for this single-instance demo.
- *Polling with `refetchInterval`* — Generates excessive traffic; not real-time.

**Event payload contract** (matches spec FR-047, FR-064):
```json
{"event_type": "new_trade",      "id": "<uuid>", "status": "PENDING_BOOKING"}
{"event_type": "trade_updated",  "id": "<uuid>", "status": "BOOKED"}
{"event_type": "new_raw_message","id": "<uuid>", "parse_status": "ok"}
```

**Consumer → API notification**: Since the consumer and API are separate processes, the consumer notifies the API of new events by writing to a dedicated `events` PostgreSQL table. The API polls this table every 500ms via an async background task and broadcasts events over WebSocket, then marks events as dispatched.

---

## R-05: Cross-Service Communication (Consumer → API Notification)

**Decision**: The Kafka consumer **writes directly to the same PostgreSQL database** shared with the API. For real-time UI notifications, the consumer inserts a row into an `events` table; the FastAPI process has an **async background task** polling this table every 500ms, broadcasting dispatched events via the WebSocket `ConnectionManager`, then deleting them.

**Rationale**:
- No additional infrastructure (no Redis, no message queue) for cross-service communication.
- PostgreSQL is already in the stack; leveraging it for lightweight event signaling keeps the system simple.
- 500ms polling interval is imperceptible to users and negligible in load (1 lightweight query per 500ms).
- This is a known pattern for "poor man's pub/sub" that is well-suited to demo-scale systems.

**Alternatives considered**:
- *Consumer calls API HTTP endpoint* — Creates a circular dependency (consumer depends on API); violates constitution Principle IV (Separation of Concerns).
- *Shared in-memory queue* — Only works if consumer and API run in the same process (they don't).
- *Redis pub/sub* — Correct solution at scale, but outside the declared stack.

---

## R-06: FIXML Parsing Library

**Decision**: Use **Python's `xml.etree.ElementTree`** (standard library) for FIXML parsing. No third-party XML library needed.

**Rationale**:
- FIXML `<TrdCaptRpt>` messages are structurally simple: a single root element with child elements `<Instrmt>` and `<RptSide>`. `ElementTree` handles this trivially.
- No external dependency; constitution Principle V (Simplicity) applies.
- The constitution notes "standard library preferred for simplicity".
- `ElementTree.fromstring()` raises `xml.etree.ElementTree.ParseError` on malformed XML — maps directly to `parse_error` status.

**Alternatives considered**:
- *lxml* — More robust XML handling, XPath support, XSLT. Overkill for FIXML field extraction which is a simple element traversal.
- *xmltodict* — Converts XML to Python dicts; loses attribute vs. element distinction that FIXML relies on for attributes like `Sym`, `Side`. Not suitable.

---

## R-07: OCC Symbol Validation

**Decision**: Validate OCC symbols against this regex: `^[A-Z]{1,6}\s*\d{6}[CP]\d{8}$`

- Root: 1–6 uppercase letters (padded to 6 with spaces in canonical form)
- Date: 6 digits (YYMMDD)
- Put/Call: `C` or `P`
- Strike: 8 digits (price × 1000, zero-padded to 8)

**Example**: `AAPL  260515C00200000` = AAPL, May 15 2026 expiry, Call, $200.00 strike

Store the canonical 21-char padded form; accept and normalize on input.

---

## Summary: All Unknowns Resolved

| Unknown | Resolution |
|---|---|
| Kafka consumer threading model | Dedicated process + daemon thread poll loop |
| React-Admin data provider | ra-data-simple-rest + X-Total-Count header |
| Alembic migration timing | Dedicated migrate service in docker-compose |
| WebSocket broadcast | FastAPI ConnectionManager, in-memory |
| Consumer→API notification | Shared DB events table, 500ms background poll |
| FIXML parsing library | Standard library `xml.etree.ElementTree` |
| OCC symbol validation | Regex `^[A-Z]{1,6}\s*\d{6}[CP]\d{8}$` |
