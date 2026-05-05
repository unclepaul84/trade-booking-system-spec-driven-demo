---
description: "Task list for US Listed Options Trade Booking System"
---

# Tasks: US Listed Options Trade Booking System

**Input**: Design documents from `specs/001-options-trade-booking-system/`
**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, contracts/api.md ✅, contracts/fixml-message.md ✅, quickstart.md ✅

**Tests**: Unit tests for FIXML parsing and validation logic are REQUIRED per constitution. No UI tests required for demo.

**Organization**: Tasks grouped by user story. Each story phase is independently testable.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story label — US1 through US6 (only in Phase 3+)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Repository structure, Docker Compose stack, service skeletons, dependency manifests. No application logic.

- [X] T001 Create top-level directory structure: `api/`, `consumer/`, `ui/`, `api/alembic/versions/`, `api/models/`, `api/schemas/`, `api/routers/`, `api/services/`, `api/scripts/`, `consumer/models/`, `consumer/tests/`, `api/tests/`, `ui/src/resources/`, `ui/src/pages/`, `ui/src/components/`, `ui/src/hooks/`
- [X] T002 [P] Create `docker-compose.yml` with all 7 services: `db` (postgres:16-alpine, port 5432, healthcheck), `zookeeper` (confluentinc/cp-zookeeper:7.6, port 2181), `kafka` (confluentinc/cp-kafka:7.6, ports 9092/29092, depends_on zookeeper), `migrate` (build api/, command `alembic upgrade head`, depends_on db healthy), `api` (build api/, port 3001, depends_on migrate completed_successfully), `consumer` (build consumer/, depends_on migrate completed_successfully + kafka), `ui` (build ui/, port 3000)
- [X] T003 [P] Create `.env.example` with all env vars: `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `DATABASE_URL` (asyncpg for api), `CONSUMER_DATABASE_URL` (psycopg2 for consumer), `KAFKA_BOOTSTRAP_SERVERS`, `KAFKA_TOPIC`, `KAFKA_CONSUMER_GROUP`, `KAFKA_AUTO_OFFSET_RESET`, `VITE_API_URL`
- [X] T004 [P] Create `api/Dockerfile`: Python 3.12-slim base, WORKDIR /app, COPY requirements.txt, RUN pip install, COPY . ., CMD uvicorn main:app --host 0.0.0.0 --port 3001
- [X] T005 [P] Create `consumer/Dockerfile`: Python 3.12-slim base, WORKDIR /app, COPY requirements.txt, RUN pip install --no-cache-dir librdkafka dependencies, COPY . ., CMD python main.py
- [X] T006 [P] Create `ui/Dockerfile`: multi-stage — Node 20 builder (npm install, npm run build), then nginx:alpine serving dist/ on port 3000; create `ui/nginx.conf` with server block on port 3000, `root /usr/share/nginx/html`, `try_files $uri /index.html` for SPA routing, and `/api` proxy_pass to the API service URL
- [X] T007 [P] Create `api/requirements.txt`: fastapi>=0.111, uvicorn[standard], sqlalchemy[asyncio]>=2.0, asyncpg, alembic, pydantic>=2.0, python-dotenv, confluent-kafka, httpx, psycopg2-binary
- [X] T008 [P] Create `consumer/requirements.txt`: confluent-kafka, sqlalchemy>=2.0, psycopg2-binary, python-dotenv
- [X] T009 [P] Create `ui/package.json` (react-admin@^5, react@^18, ra-data-simple-rest, react-dom, typescript, vite, @vitejs/plugin-react) and `ui/vite.config.ts` (React plugin, server proxy `/api` → VITE_API_URL)

**Checkpoint**: All containers can be built with `docker compose build`. No app logic yet.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Database models, migrations, Pydantic schemas, validation module, and consumer DB infrastructure. Must be complete before any user story can be implemented.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### API Database Layer

- [X] T010 Create `api/database.py`: async SQLAlchemy engine using `DATABASE_URL` env var (asyncpg driver), `AsyncSessionLocal` factory, `Base = declarative_base()`, `async def get_db()` FastAPI dependency yielding `AsyncSession`
- [X] T011 [P] Create `api/models/exchange.py`: `Exchange` SQLAlchemy model — UUID PK (server_default gen_random_uuid()), `mic` String(4) unique not-null, `short_name` String(20), `full_name` Text, `active` Boolean default True, `created_at`/`updated_at` DateTime(timezone=True) with server defaults
- [X] T012 [P] Create `api/models/underlying.py`: `Underlying` model — UUID PK, `symbol` String(10) unique not-null, `description` Text nullable, `primary_exchange_id` UUID FK→exchanges.id nullable, `active` Boolean default True, timestamps
- [X] T013 [P] Create `api/models/account.py`: `Account` model — UUID PK, `account_id` String(50) unique not-null, `account_name` Text, `account_type` String(20) with CHECK IN ('proprietary','customer','market-maker'), `clearing_firm` String(100) nullable, `active` Boolean default True, timestamps
- [X] T014 [P] Create `api/models/option_series.py`: `OptionSeries` model — UUID PK, `occ_symbol` String(21) unique not-null, `underlying_id` UUID FK→underlyings.id not-null, `put_call` String(1) CHECK IN ('P','C'), `strike_price` Numeric(12,4), `expiration_date` Date, `lot_size` Integer default 100, `listed_exchange_id` UUID FK→exchanges.id not-null, `active` Boolean default True, timestamps
- [X] T015 [P] Create `api/models/raw_message.py`: `RawMessage` model — UUID PK, `received_at` DateTime(timezone=True) not-null, `kafka_topic` String(255), `kafka_partition` Integer, `kafka_offset` BigInteger, unique constraint on (kafka_topic, kafka_partition, kafka_offset), `raw_xml` Text not-null, `parse_status` String(20) CHECK IN ('ok','parse_error'), `parse_error_detail` Text nullable, `created_at` DateTime
- [X] T016 [P] Create `api/models/trade.py`: `Trade` model — UUID PK, `raw_message_id` UUID FK→raw_messages.id nullable, `source` String(10) CHECK IN ('kafka','manual'), `status` String(20) CHECK IN ('PARSE_ERROR','VALIDATION_FAILED','PENDING_BOOKING','BOOKED','REJECTED','DUPLICATE'), all FIXML fields (`report_id`, `exec_id`, `cl_ord_id`, `occ_symbol`, `option_series_id` FK nullable, `side`, `quantity` Integer nullable, `price` Numeric(12,4) nullable, `trade_date` Date nullable, `account_ref` String(50), `account_id` UUID FK→accounts.id nullable, `exchange_mic` String(4)), `validation_errors` JSONB nullable, `rejection_reason` Text nullable, `duplicate_of_id` UUID FK→trades.id nullable (self-ref), `booked_at` DateTime nullable, timestamps
- [X] T017 [P] Create `api/models/event.py`: `Event` model — UUID PK, `event_type` String(30) not-null (only value used: `consumer_heartbeat`), `entity_id` UUID not-null, `payload` JSON not-null, `created_at` DateTime(timezone=True) — used exclusively for Kafka connectivity status tracking via `/api/kafka-status`; no `dispatched` column
- [X] T018 Create `api/models/__init__.py` importing all models so Alembic autogenerate detects them: Exchange, Underlying, Account, OptionSeries, RawMessage, Trade, Event

### Alembic Migrations

- [X] T019 Create `api/alembic.ini` (sqlalchemy.url from DATABASE_URL env) and `api/alembic/env.py` (import Base from api.models, use async engine, `target_metadata = Base.metadata`)
- [X] T020 Create all 7 Alembic migration files in `api/alembic/versions/` in dependency order: `001_create_exchanges.py` → `002_create_underlyings.py` → `003_create_option_series.py` → `004_create_accounts.py` → `005_create_raw_messages.py` → `006_create_trades.py` (includes self-ref FK and all status CHECK constraints) → `007_create_events.py`; each migration has correct `down_revision` chain and both `upgrade()` and `downgrade()` functions

### Pydantic Schemas

- [X] T021 [P] Create all API Pydantic schemas: `api/schemas/exchange.py` (ExchangeBase, ExchangeCreate, ExchangeResponse), `api/schemas/underlying.py`, `api/schemas/account.py`, `api/schemas/option_series.py` (with `@field_validator` for occ_symbol regex `^[A-Z]{1,6}\s*\d{6}[CP]\d{8}$`), `api/schemas/raw_message.py` (list shape without raw_xml, detail shape with raw_xml), `api/schemas/trade.py` (TradeCreate, TradeUpdate, TradeResponse, TradeListItem, TradeReject with required rejection_reason, TradeCounts)

### Validation Module

- [X] T022 Create `api/validation.py`: standalone sync function `validate_trade(trade_fields: dict, db_session) -> list[str]` implementing all 7 rules: VAL-01 occ_symbol exists + active in option_series, VAL-02 account_ref exists + active in accounts, VAL-03 exchange_mic exists in exchanges, VAL-04 side in allowed values ('Buy','Sell','Buy to Open','Buy to Close','Sell to Open','Sell to Close'), VAL-05 quantity > 0 integer, VAL-06 price > 0 decimal, VAL-07 trade_date not in future; returns list of all failing error strings (empty = valid)

### Polling Hook (UI infrastructure)

- [X] T023 [P] Create `ui/src/hooks/usePolling.ts`: `usePolling(fetchFn: () => Promise<void>, intervalMs: number)` React hook — calls `fetchFn` immediately on mount, then every `intervalMs` milliseconds via `setInterval`; clears interval on unmount; export type `UsePollingOptions`; no external dependencies beyond React

### Consumer Infrastructure

- [X] T024 [P] Create `consumer/database.py`: sync SQLAlchemy engine using `CONSUMER_DATABASE_URL` env var (psycopg2 driver), `SessionLocal` sync factory, `def get_session()` context manager
- [X] T025 [P] Create `consumer/models/` with duplicated SQLAlchemy model definitions for Exchange, Underlying, OptionSeries, Account, RawMessage, Trade, Event — identical column definitions to `api/models/` using the same `Base`; add comment "Kept in sync with api/models/ — update both when schema changes"

**Checkpoint**: Foundation ready — `docker compose run api alembic upgrade head` succeeds; all models importable; validation.py unit-testable.

---

## Phase 3: User Story 1 — Kafka Ingestion (Priority: P1) 🎯 MVP

**Goal**: Inbound FIXML messages consumed from Kafka, stored (raw + trade), validated, and available for the UI to poll — the complete data pipeline.

**Independent Test**: Run seed script → produce one valid FIXML to `trade-inbound` → raw_message row in DB with parse_status=ok AND trade row with status=PENDING_BOOKING within 5 seconds.

### Required Unit Tests (Constitution §III)

- [X] T026 [US1] Create `consumer/tests/test_parser.py` with pytest tests for `consumer/parser.py`: test valid FIXML extracts correct fields, test malformed XML raises ParseError with message, test valid XML missing `<TrdCaptRpt>` raises ParseError, test missing required attribute (LastQty) raises ParseError, test Side mapping (FIX '1' → 'Buy', '2' → 'Sell', unknown → stored verbatim), test occ_symbol construction from Sym/Mat/PutCall/StrkPx
- [X] T027 [US1] Create `api/tests/test_validation.py` and `api/tests/conftest.py` with pytest tests for `api/validation.py`: `conftest.py` provides a pytest fixture `db_session` that creates an in-memory SQLite session pre-populated with one valid exchange, one active option series, and one active account; `test_validation.py` tests each of 7 rules individually (invalid + valid case per rule), tests multiple rules fail simultaneously returning all errors, tests valid trade returns empty list

### Implementation

- [X] T028 [US1] Create `consumer/parser.py`: `parse_fixml(raw_xml: str) -> dict` using `xml.etree.ElementTree`; extract all fields per `contracts/fixml-message.md` field mapping table; construct `occ_symbol` from Sym/Mat/PutCall/StrkPx; map FIX Side values; raise `ParseError(message)` on: non-XML, wrong root element, missing `<TrdCaptRpt>`, missing `<Instrmt>` or `<RptSide>`, missing required attributes (LastQty, LastPx, TrdDt, Sym, Exch, Side, Acct, RptID)
- [X] T029 [US1] Create `consumer/consumer.py`: `KafkaConsumerThread(threading.Thread)` — `__init__` takes kafka config dict and `on_message` callback; `run()` calls `self.consumer.subscribe([topic])` then poll loop `while not self._stop.is_set(): msg = self.consumer.poll(1.0)`; on valid message calls `on_message(msg)`; on error logs; `stop()` sets event and calls `self.consumer.close()`
- [X] T030 [US1] Create `consumer/main.py`: read all config from env vars; define `process_message(msg)` callback — (1) store RawMessage verbatim, (2) attempt `parse_fixml`, on ParseError set parse_status=parse_error and return, (3) check duplicate RptID: if exists create Trade(status=DUPLICATE, duplicate_of_id=original_id), (4) run `validate_trade` (import from shared validation logic — copy validate_trade logic into consumer since no shared package), (5) create Trade with status PENDING_BOOKING or VALIDATION_FAILED, (6) commit offset; start `KafkaConsumerThread`; every 5 seconds write `Event(event_type='consumer_heartbeat', entity_id=uuid4(), payload={'status':'connected'})` via a timer thread (this is the only event type written — used by `/api/kafka-status`); handle SIGTERM for graceful stop

**Checkpoint**: `docker compose up` → produce FIXML to Kafka → `docker compose logs consumer` shows processing → trade row in postgres with PENDING_BOOKING.

---

## Phase 4: User Story 2 — Reference Data Management (Priority: P2)

**Goal**: Full CRUD for exchanges, underlyings, and option series via REST API and React-Admin UI pages.

**Independent Test**: Open UI → Ref Data → Underlyings → create NVDA → create option series for NVDA → produce FIXML trade for that series → trade appears PENDING_BOOKING.

### API (parallelizable within phase)

- [X] T031 [P] [US2] Create `api/routers/exchanges.py`: GET `/api/exchanges` (list, `_start`/`_end`/`_sort`/`_order` params, optional `active` filter, sets `X-Total-Count` header), GET `/api/exchanges/{id}`, POST `/api/exchanges` (201, 422 on duplicate MIC), PUT `/api/exchanges/{id}` (200, 404), DELETE `/api/exchanges/{id}` (200, 409 if FK referencing rows exist)
- [X] T032 [P] [US2] Create `api/routers/underlyings.py`: same CRUD pattern, `active` filter, 409 on delete if option_series reference this underlying
- [X] T033 [P] [US2] Create `api/routers/option_series.py`: same CRUD pattern; POST/PUT validate `occ_symbol` against regex `^[A-Z]{1,6}\s*\d{6}[CP]\d{8}$` via Pydantic schema validator; filters: `active`, `underlying_id`, `put_call`

### UI Foundation (parallelizable within phase)

- [X] T034 [P] [US2] Create `ui/index.html` (Vite entry) and `ui/src/main.tsx` (`ReactDOM.createRoot` rendering `<App />`)
- [X] T035 [P] [US2] Create `ui/src/dataProvider.ts`: import `simpleRestProvider` from `ra-data-simple-rest`; configure with `VITE_API_URL + '/api'` as base, custom `httpClient` passing `Accept: application/json`, third arg `'X-Total-Count'` for pagination header
- [X] T036 [P] [US2] Create `ui/src/App.tsx`: `<Admin dataProvider={dataProvider} dashboard={Dashboard}>` with `<Resource name="exchanges" ...>`, `<Resource name="underlyings" ...>`, `<Resource name="option-series" ...>`, `<Resource name="accounts" ...>`, `<Resource name="trades" ...>`, `<Resource name="raw-messages" ...>`; custom menu with Ref Data section grouping; no authProvider (demo)

### UI Ref Data Resources (parallelizable)

- [X] T037 [P] [US2] Create `ui/src/resources/exchanges/` — `index.tsx` exports ExchangeList (Datagrid with MIC, short_name, full_name, active, BooleanField), ExchangeCreate (SimpleForm with TextInput for mic/short_name/full_name, BooleanInput for active), ExchangeEdit (same fields)
- [X] T038 [P] [US2] Create `ui/src/resources/underlyings/` — UnderlyingList (symbol, description, primary_exchange_id as ReferenceField→exchanges.mic, active), UnderlyingCreate/Edit (TextInput symbol/description, ReferenceInput for primary_exchange_id, BooleanInput active)
- [X] T039 [P] [US2] Create `ui/src/resources/optionSeries/` — OptionSeriesList (occ_symbol, underlying ReferenceField, put_call, strike_price, expiration_date, active, listed_exchange ReferenceField), OptionSeriesCreate/Edit (TextInput occ_symbol with helper text showing OCC format, ReferenceInput underlying_id, SelectInput put_call P/C, NumberInput strike_price, DateInput expiration_date, NumberInput lot_size default 100, ReferenceInput listed_exchange_id, BooleanInput active)

**Checkpoint**: Open http://localhost:3000/ref-data/exchanges → 6 pre-seeded exchanges visible. Can create/edit/delete. OCC symbol format enforced on option series form.

---

## Phase 5: User Story 3 — Account Management (Priority: P3)

**Goal**: Full CRUD for trading accounts via REST API and React-Admin UI.

**Independent Test**: Create new account ACCT-NEW in UI → produce FIXML referencing ACCT-NEW → trade appears PENDING_BOOKING.

- [X] T040 [P] [US3] Create `api/routers/accounts.py`: GET `/api/accounts` (list with `account_type` filter, `active` filter, X-Total-Count), GET `/api/accounts/{id}`, POST `/api/accounts` (422 if account_id already exists), PUT `/api/accounts/{id}`, DELETE `/api/accounts/{id}` (409 if trades reference this account via `account_id` FK)
- [X] T041 [P] [US3] Create `ui/src/resources/accounts/` — AccountList (Datagrid: account_id, account_name, account_type, clearing_firm, active; filter sidebar with SelectInput account_type, BooleanInput active), AccountCreate/Edit (TextInput account_id/account_name/clearing_firm, SelectInput account_type with choices proprietary/customer/market-maker, BooleanInput active)

**Checkpoint**: Open http://localhost:3000/accounts → 4 seeded accounts visible. Filter by type works. Create/edit/delete works.

---

## Phase 6: User Story 4 — Trade Blotter: View, Book, Reject (Priority: P4)

**Goal**: Paginated filterable trade grid with real-time updates; book, reject, edit, and re-validate actions on individual trades.

**Independent Test**: With seeded PENDING_BOOKING trades visible in blotter → click Book → status changes to BOOKED without page reload.

### API

- [X] T042 [US4] Create `api/services/trade_service.py`: `async def book_trade(trade_id, db)` — fetch trade, check status==PENDING_BOOKING else raise 409, set status=BOOKED booked_at=now(), emit trade_updated event; `async def reject_trade(trade_id, rejection_reason, db)` — check status not DUPLICATE else raise 409, set status=REJECTED, emit event; `async def revalidate_trade(trade_id, db)` — call validate_trade on current field values, update status and validation_errors, emit trade_updated event; `async def update_trade_fields(trade_id, update_data, db)` — partial update, do NOT change status (leave to explicit revalidate call)
- [X] T043 [US4] Create `api/routers/trades.py`: GET `/api/trades` (list with filters: `status`, `occ_symbol` ilike, `account_ref` ilike, `source`, `trade_date_from`, `trade_date_to`; `_start`/`_end`/`_sort`/`_order`; X-Total-Count), GET `/api/trades/{id}`, PUT `/api/trades/{id}` (partial update via trade_service.update_trade_fields), POST `/api/trades/{id}/book`, POST `/api/trades/{id}/reject` (body: rejection_reason required), POST `/api/trades/{id}/revalidate`

### UI

- [X] T044 [US4] ~~Superseded by T023~~ — `usePolling.ts` is created in T023 (Phase 2). No additional file to create in this phase; T046, T053, and T058 import from `ui/src/hooks/usePolling.ts`.
- [X] T045 [P] [US4] Create `ui/src/components/ValidationErrorsList.tsx`: takes `errors: string[] | null`; renders nothing if null/empty; renders a bulleted list of error strings styled in warning color
- [X] T046 [US4] Create `ui/src/resources/trades/TradeList.tsx`: React-Admin `<List>` with `<Datagrid rowClick="show">` — columns: id (short), status (colored ChipField), occ_symbol, side, quantity, price, trade_date, account_ref, exchange_mic, source, created_at; filter sidebar with SelectInput status (all 6 values), TextInput occ_symbol, TextInput account_ref, SelectInput source, DateInput trade_date_from/to; `usePolling` hook calling `useRefresh()` every 3 seconds for automatic list refresh
- [X] T047 [US4] Create `ui/src/resources/trades/TradeShow.tsx`: `<Show>` with all trade fields, `<ValidationErrorsList errors={record.validation_errors} />`, custom action toolbar with: **Book** button (visible and enabled only when status==PENDING_BOOKING, calls POST `/api/trades/{id}/book`, refreshes), **Reject** button (disabled when status==DUPLICATE, opens Dialog with required TextInput for rejection_reason, calls POST `/api/trades/{id}/reject`), **Re-validate** button (calls POST `/api/trades/{id}/revalidate`), **Edit** button (navigates to TradeEdit); show duplicate_of_id as link to original trade when status==DUPLICATE
- [X] T048 [US4] Create `ui/src/resources/trades/TradeEdit.tsx`: `<Edit>` form with all editable fields (TextInput occ_symbol, SelectInput side, NumberInput quantity, NumberInput price, DateInput trade_date, TextInput account_ref, TextInput exchange_mic); save calls PUT `/api/trades/{id}`; after save navigates back to TradeShow with note "Re-validate to update status"

**Checkpoint**: Trades blotter loads with all trades, filters work, Book/Reject changes status, real-time row appears on new Kafka message without page reload.

---

## Phase 7: User Story 5 — Manual Trade Entry (Priority: P5)

**Goal**: Form-based manual trade creation using the same validation rules as Kafka-sourced trades.

**Independent Test**: Open New Trade → fill all fields using dropdowns → submit → trade appears in blotter with source=manual and status PENDING_BOOKING.

- [X] T049 [US5] Add `POST /api/trades` endpoint to `api/routers/trades.py`: accept TradeCreate body (occ_symbol, side, quantity, price, trade_date, account_ref, exchange_mic), set source='manual', run validate_trade, set status=PENDING_BOOKING or VALIDATION_FAILED, create Trade, return 201 with trade object
- [X] T050 [US5] Create `ui/src/pages/NewTrade.tsx` and **edit existing `ui/src/App.tsx`** to add custom route `/trades/new`: form with `AutocompleteInput` for occ_symbol fetching from `/api/option-series?active=true`, `ReferenceInput→SelectInput` for account_ref, `SelectInput` for exchange_mic fetching from `/api/exchanges?active=true`, `SelectInput` for side (Buy/Sell/Buy to Open/Buy to Close/Sell to Open/Sell to Close), `NumberInput` quantity and price, `DateInput` trade_date; on submit POST to `/api/trades`, on success navigate to TradeShow for the new trade

**Checkpoint**: `/trades/new` accessible, form dropdowns load from ref data, submit creates trade visible in blotter with `source = manual`.

---

## Phase 8: User Story 6 — Raw FIXML Message Viewer (Priority: P6)

**Goal**: Dedicated page listing all inbound Kafka messages with verbatim syntax-highlighted FIXML viewer and copy-to-clipboard.

**Independent Test**: Open Raw Messages → click any message → verbatim FIXML XML displayed with syntax highlighting.

- [X] T051 [P] [US6] Create `api/routers/raw_messages.py`: GET `/api/raw-messages` (list WITHOUT `raw_xml` field for performance, filters: `parse_status`, `received_at_from`/`received_at_to` ISO datetime, `_start`/`_end`/`_sort`/`_order`, X-Total-Count; add computed `trade_id` field by joining to trades on `raw_message_id`), GET `/api/raw-messages/{id}` (full object INCLUDING `raw_xml` field)
- [X] T052 [P] [US6] Create `ui/src/components/XmlViewer.tsx`: takes `xml: string` prop; renders in `<pre>` with monospace font; applies basic XML syntax highlighting via regex (tag names in blue, attributes in green, values in orange); "Copy to Clipboard" button using `navigator.clipboard.writeText(xml)` with visual feedback
- [X] T053 [P] [US6] Create `ui/src/resources/rawMessages/RawMessageList.tsx`: `<List>` with `<Datagrid rowClick="show">` — columns: received_at, kafka_topic, kafka_partition, kafka_offset, parse_status (ChipField colored red for parse_error), trade_id (link to TradeShow if set, else '—'); filter sidebar with SelectInput parse_status (ok/parse_error), DateTimeInput received_at_from/to; `usePolling` hook calling `useRefresh()` every 3 seconds for automatic list refresh
- [X] T054 [US6] Create `ui/src/resources/rawMessages/RawMessageShow.tsx`: fetch full record (includes raw_xml) from GET `/api/raw-messages/{id}`; display all metadata fields; render `<XmlViewer xml={record.raw_xml} />`; if trade_id set, render clickable link "View Trade →" navigating to TradeShow

**Checkpoint**: Raw Messages page lists all 20 seed messages, click one shows full FIXML with syntax highlighting, Copy button works.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Dashboard, Kafka status indicator, system endpoints, seed script, produce utility, and final main.py assembly.

- [X] T055 [P] Create `api/services/dashboard_service.py`: `async def get_trade_counts(db) -> dict` — SQL GROUP BY status on trades table returning counts for all 6 statuses; `async def get_recent_activity(db, limit=10) -> list` — query trades ORDER BY updated_at DESC LIMIT 10 returning id/occ_symbol/status/updated_at
- [X] T056 [P] Create `api/routers/system.py`: GET `/api/health` (returns db ping result, timestamp); GET `/api/config/kafka` (returns KAFKA_BOOTSTRAP_SERVERS, KAFKA_TOPIC, KAFKA_CONSUMER_GROUP, KAFKA_AUTO_OFFSET_RESET from env vars — read-only); GET `/api/kafka-status` (query latest Event WHERE event_type='consumer_heartbeat', if exists and created_at > now()-10s → connected, 10-15s → reconnecting, >15s or none → disconnected; thresholds chosen so amber "Reconnecting" appears within 15s of heartbeat loss, satisfying SC-008); GET `/api/dashboard` (calls dashboard_service for counts + kafka_status from kafka-status logic + recent_activity)
- [X] T057 Create `api/main.py`: FastAPI app (no lifespan background tasks needed — polling replaces server push); add CORS middleware (allow all origins for demo); mount all routers with prefix: exchanges, underlyings, option-series, accounts, trades, raw-messages, system; configure uvicorn logging
- [X] T058 Create `ui/src/pages/Dashboard.tsx`: custom React-Admin dashboard — use `usePolling` hook to fetch GET `/api/dashboard` every 3 seconds; render 6 colored stat cards (one per status) using trade_counts; render KafkaStatusIndicator; render activity feed table (trade_id, occ_symbol, status, timestamp) for last 10 events
- [X] T059 [P] Create `ui/src/components/KafkaStatusIndicator.tsx`: polls GET `/api/kafka-status` every 5 seconds via `setInterval`; renders a badge in the React-Admin AppBar — green "● Connected", red "● Disconnected", amber "● Reconnecting"; integrate into App.tsx via `<AppBar>` customization
- [X] T060 [P] Create `ui/src/pages/Settings.tsx` and **edit existing `ui/src/App.tsx`** to add custom route `/settings`: fetch GET `/api/config/kafka`; display all Kafka settings as read-only labeled fields with a note "Configuration is managed via environment variables. Restart the consumer service after changes."
- [X] T061 [P] Create `api/scripts/seed.py`: upsert (INSERT ... ON CONFLICT DO NOTHING) 6 exchanges from data-model.md seed data; upsert 5 underlyings (AAPL, MSFT, SPY, QQQ, TSLA); upsert 10 option series (mix of P/C across underlyings, various strikes/expirations); upsert 4 accounts (ACCT-001 customer, ACCT-002 customer, ACCT-003 proprietary, ACCT-004 market-maker); produce 20 FIXML messages to Kafka topic using confluent-kafka Producer: 15 valid trades referencing seeded symbols/accounts/exchanges, 3 trades with `Acct="UNKNOWN-999"`, 2 trades with `Sym="FAKE"` (non-existent symbol)
- [X] T062 [P] Create `api/scripts/produce_trade.py`: argparse CLI with `--symbol`, `--account`, `--side`, `--qty`, `--price`, `--exchange`, `--topic` args; constructs FIXML `<TrdCaptRpt>` XML from args; produces to Kafka topic; prints produced offset on success
- [X] T063 Verify and finalise `docker-compose.yml`: confirm postgres service has `healthcheck` (pg_isready), migrate `depends_on: db: condition: service_healthy`, api and consumer `depends_on: migrate: condition: service_completed_successfully`, kafka KAFKA_ADVERTISED_LISTENERS set for both internal (kafka:9092) and external (localhost:29092) access; add `restart: unless-stopped` to api and consumer; add `volumes: - db_data:/var/lib/postgresql/data` with named volume declaration

**Checkpoint (Final)**: `docker compose up --build` → all services healthy → `docker compose run --rm api python scripts/seed.py` → 20 messages processed → Dashboard shows 15 PENDING_BOOKING + 5 VALIDATION_FAILED → book a trade → status updates in real time → raw message XML viewable → SC-001 through SC-010 all pass.

---

## Phase 10: Post-Implementation Fixes & Enhancements

**Purpose**: Bugs fixed and features added after initial Phase 9 completion. All tasks below are completed.

- [X] T064 Create `api/dependencies.py`: `ListParams` dataclass and `parse_list_params` FastAPI dependency that normalises React-Admin v5 `ra-data-simple-rest` query format (`range=[0,24]`, `sort=["field","ASC"]`, `filter={}` JSON arrays) as well as the legacy `_start`/`_end`/`_sort`/`_order` flat params. This fixes pagination, sorting, and filtering broken by the RA v5 format change.
- [X] T065 Update all 6 list routers (`exchanges.py`, `underlyings.py`, `option_series.py`, `accounts.py`, `trades.py`, `raw_messages.py`) to replace inline `_start`/`_end`/`_sort`/`_order` Query params with `params: ListParams = Depends(parse_list_params)` from `api/dependencies.py`.
- [X] T066 Fix account filter in `api/routers/trades.py`: update `account_ref` filter to use SQLAlchemy `or_()` so it matches trades where either `account_ref` (buy side) OR `contra_account_ref` (sell side) contains the search value.
- [X] T067 Create `api/routers/simulate.py`: `POST /api/simulate/fixml` endpoint accepting `{"xml": "..."}` JSON body; publishes the raw XML to the configured Kafka topic using a confluent-kafka `Producer`; returns HTTP 202 with `{status, message_id, topic}`; returns HTTP 502 on Kafka publish failure; registered in `api/main.py`.
- [X] T068 Create `ui/src/pages/SimulateFIXML.tsx`: monospace textarea pre-filled with a valid sample FIXML Trade Capture Report for today's date; "Publish to Kafka" button POSTs to `POST /api/simulate/fixml`; displays success confirmation (message ID + topic); "Reset to sample" and "View Raw Messages →" utility buttons; route `/simulate-fixml` registered in `ui/src/App.tsx`.
- [X] T069 Add `CustomMenu` and `CustomLayout` components to `ui/src/App.tsx`: renders all resource menu items plus a `MenuItemLink` to `/simulate-fixml` ("Simulate FIXML" with 📨 icon); `<Admin layout={CustomLayout}>` replaces the default layout.
- [X] T070 Fix Kafka status `NaN` display: update `api/routers/system.py` `_kafka_connectivity` to return `(status: str, seconds: float | None)` tuple; update `GET /api/kafka-status` to include `seconds_since_heartbeat` field in response; update `ui/src/components/KafkaStatusIndicator.tsx` to use `?? null` guard on `seconds_since_heartbeat` to prevent `Math.round(undefined) = NaN`.

---

## Dependency Graph

```
Phase 1 (T001-T009)
    └── Phase 2 (T010-T025) — must complete before any user story
            ├── Phase 3 / US1 (T026-T030) ← MVP — verify Kafka pipeline
            │       └── [US1 complete: raw_messages + trades written to DB]
            ├── Phase 4 / US2 (T031-T039) ← can start after T010-T025
            │       └── [US2 complete: ref data CRUD in UI]
            ├── Phase 5 / US3 (T040-T041) ← can start after T010-T025
            │       └── [US3 complete: account CRUD in UI]
            ├── Phase 6 / US4 (T042-T048) ← requires US1 for live data
            │       └── [US4 complete: book/reject/edit trades in blotter]
            ├── Phase 7 / US5 (T049-T050) ← requires US4 trades router + UI
            │       └── [US5 complete: manual trade entry working]
            ├── Phase 8 / US6 (T051-T054) ← requires US1 for raw_messages
            │       └── [US6 complete: raw FIXML viewer working]
            └── Phase 9 / Polish (T055-T063) ← requires all stories
                    └── [All done: full system assembled and verified]
```

## Parallel Execution Examples per Story

**US2 (Ref Data)**: T031 (exchanges router) ‖ T032 (underlyings router) ‖ T033 (option_series router) ‖ T034-T036 (UI foundation) — all independent files

**US3 (Accounts)**: T040 (API) ‖ T041 (UI) — independent files

**US6 (Raw Messages)**: T051 (API) ‖ T052 (XmlViewer component) ‖ T053 (List page) — all independent, T054 depends on T052

**Phase 9**: T055 ‖ T056 ‖ T059 ‖ T060 ‖ T061 ‖ T062 — all independent files; T057 (main.py) depends on T056 completion; T058 (Dashboard) depends on T059 (KafkaStatusIndicator)

## Implementation Strategy

**MVP Scope** (US1 alone — Stories 2-6 provide seeded data via script):
Complete Phases 1 + 2 + 3 (T001–T030): working Kafka→parse→validate→DB pipeline demonstrable via `docker compose logs consumer` and direct DB query. All subsequent stories build on this foundation.

**Incremental Delivery**:
1. Phase 1+2+3 (MVP): Kafka pipeline working, all DB tables created
2. + Phase 4 (US2): Ref data manageable in UI; exchanges/underlyings/option_series CRUDable
3. + Phase 5 (US3): Accounts manageable in UI; full validation layer active
4. + Phase 6 (US4): Trade blotter live; book/reject/edit working; real-time updates via WebSocket
5. + Phase 7 (US5): Manual trade entry form complete
6. + Phase 8 (US6): Raw message viewer with FIXML highlight complete
7. + Phase 9 (Polish): Dashboard, seed script, final docker-compose assembly — full demo ready

## Format Validation

All 63 tasks follow the required format:
- ✅ All start with `- [ ]`
- ✅ All have sequential TaskID (T001–T063)
- ✅ All have `[P]` marker where parallelizable
- ✅ All Phase 3–8 tasks have `[US1]`–`[US6]` story labels
- ✅ All include exact file paths in descriptions
- ✅ Phase 1 and 2 tasks have no story labels
- ✅ Phase 9 (Polish) tasks have no story labels
