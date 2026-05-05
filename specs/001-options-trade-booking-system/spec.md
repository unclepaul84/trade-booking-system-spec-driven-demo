# Feature Specification: US Listed Options Trade Booking System

**Feature Branch**: `001-options-trade-booking-system`
**Created**: 2026-05-04
**Status**: Implemented
**Input**: PRD.md — Simplified demo of a US listed options trade booking system.

---

## Clarifications

### Session 2026-05-04

- Q: When a FIXML message arrives with an RptID already in the database, what should happen to the duplicate trade? → A: Create a new trade record with status `DUPLICATE`, linking to the original Trade ID. Appears in the blotter but excluded from booking workflows.
- Q: How are real-time UI updates delivered? → A: Via client-side polling. The Trades Blotter and Raw Messages list poll their respective REST endpoints every 3 seconds using a `usePolling` hook. The Dashboard also polls every 3 seconds. No WebSocket connection is used; the backend has no push mechanism.
- Q: Where are Kafka connection settings persisted when changed via the Admin Settings page? → A: Environment variables only. The Settings page in the UI displays the current effective configuration read from env vars; it does not allow in-app edits in this demo. Configuration changes require restarting the consumer with updated env vars.
- Q: Does editing a trade apply to BOOKED and REJECTED trades, and what happens to the status? → A: Editing is allowed on any trade regardless of status. After editing, the user must click "Re-validate"; if validation passes, the status resets to `PENDING_BOOKING` (clearing a BOOKED or REJECTED state). This allows correction of any booking error.
- Q: Is the Dashboard page (summary counts, Kafka status, activity feed) explicitly required? → A: Yes. The Dashboard is required as the landing page. It must show: trade counts grouped by status, Kafka consumer connectivity status, and a recent activity feed (last 10 trade events).

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Inbound FIXML Trade Ingestion via Kafka (Priority: P1)

An Operations User or Trader wants to see all inbound trade messages — whether they parsed and validated successfully or not — automatically appear in the system as soon as they are produced to Kafka, without any manual intervention.

**Why this priority**: This is the core data pathway of the system. Without it, no trade data enters the system and all other stories are moot. It is the foundation that every other story depends on.

**Independent Test**: A tester can produce a valid FIXML `<TrdCaptRpt>` message to the Kafka topic, then confirm: (1) the raw message appears in the Raw Messages page; (2) a corresponding trade record appears in the Trades Blotter with status `PENDING_BOOKING` — all within 5 seconds. No other story needs to be complete for this to be verified.

**Acceptance Scenarios**:

1. **Given** the system is running and Kafka is connected, **When** a well-formed FIXML trade message is produced to the `trade-inbound` topic, **Then** a raw message record is created immediately with the verbatim XML, and a trade record is created with status `PENDING_BOOKING` (assuming valid ref data and account).
2. **Given** the system is running, **When** a malformed XML message (not valid XML) is produced to Kafka, **Then** a raw message record is created with `parse_status = parse_error`, an error description is stored, and NO trade record is created.
3. **Given** the system is running, **When** a valid FIXML message references an option symbol not present in the ref data, **Then** a trade record is created with status `VALIDATION_FAILED` and the validation error names the missing symbol.
4. **Given** the system is running, **When** a valid FIXML message references an account not present in the accounts list, **Then** a trade record is created with status `VALIDATION_FAILED` and the validation error names the unknown account.
5. **Given** the Kafka broker is unreachable, **When** the consumer loses connectivity, **Then** the Kafka status indicator in the GUI header shows "Disconnected"; it shows "Connected" within 10 seconds of connectivity being restored.

---

### User Story 2 — Reference Data Management (Priority: P2)

An Operations User needs to maintain the universe of valid instruments (underlyings, option series) and venues (exchanges) through a web GUI, so the system knows which trades are valid.

**Why this priority**: Reference data is required for trade validation. Without it, all inbound trades would fail validation. It must be in place before live trade ingestion is meaningful, but it can be seeded initially so the Kafka pipeline can be demonstrated first.

**Independent Test**: With the system running and seeded data loaded, a tester can open the Ref Data section of the UI, add a new underlying (e.g., "NVDA"), add an option series for it, and then produce a FIXML trade for that series via the seed producer script — the trade should appear as `PENDING_BOOKING`. No other story (manual booking, accounts) needs to be complete.

**Acceptance Scenarios**:

1. **Given** the Ref Data → Underlyings page, **When** a user creates an underlying with symbol "NVDA", full name, and exchange, **Then** it appears in the underlyings list and is available as a parent for option series.
2. **Given** an underlying exists, **When** a user creates an option series with a valid OCC symbol, strike, expiration, and exchange, **Then** the series is stored and trades referencing that OCC symbol will pass symbol validation.
3. **Given** an active option series, **When** a user marks it as inactive, **Then** subsequent inbound trades referencing that series fail validation with "symbol inactive".
4. **Given** the Exchanges page, **When** a user creates a new exchange with a valid MIC code, **Then** it becomes available as a valid execution venue.
5. **Given** an existing underlying, **When** a user edits its description, **Then** the change is reflected immediately in the list without requiring a page reload.
6. **Given** a user attempts to create an option series with an OCC symbol that does not conform to the standard format, **When** they submit the form, **Then** the form shows a validation error and the series is not saved.

---

### User Story 3 — Account Management (Priority: P3)

An Operations User maintains the list of valid trading accounts, so the system can verify that inbound trades reference known, active accounts.

**Why this priority**: Accounts are required for trade validation (similar to ref data) but represent a simpler, smaller dataset. Placed after ref data as it is the same validation layer, just a smaller scope.

**Independent Test**: A tester can create a new account in the Accounts page, then produce a FIXML trade referencing that account ID — the trade should appear as `PENDING_BOOKING` instead of `VALIDATION_FAILED`. Fully verifiable without manual booking or raw message viewer.

**Acceptance Scenarios**:

1. **Given** the Accounts page, **When** a user creates an account with ID, name, type (customer/proprietary/market-maker), and clearing firm, **Then** it appears in the accounts list and is recognised during trade validation.
2. **Given** an active account, **When** a user marks it as inactive, **Then** subsequent trades referencing that account fail validation with "account inactive".
3. **Given** the Accounts page, **When** a user filters by account type "market-maker", **Then** only market-maker accounts are shown in the list.
4. **Given** an existing account, **When** a user attempts to create a second account with the same Account ID, **Then** the system rejects the creation with a duplicate ID error.

---

### User Story 4 — Trade Blotter: View, Book, and Reject Trades (Priority: P4)

A Trader or Operations User monitors all trades in a central blotter, and takes action to book validated trades or reject trades that cannot be corrected, with full ability to edit and re-validate any trade.

**Why this priority**: This is the core operational workflow for the users who work with trades day-to-day. It depends on trades already entering the system (US1) and having valid ref data and accounts (US2, US3), so it is placed after the foundational stories.

**Independent Test**: Starting from a system with seeded data and at least one `PENDING_BOOKING` trade, a tester can open the Trades Blotter, select that trade, click "Book", and confirm the status changes to `BOOKED`. Verifiable without manual trade entry.

**Acceptance Scenarios**:

1. **Given** trades exist in the system, **When** a user opens the Trades Blotter, **Then** all trades are listed with columns: Trade ID, Status, Symbol, Side, Quantity, Price, Trade Date, Account, Exchange, Source, Created At — paginated and sortable by any column.
2. **Given** a trade with status `PENDING_BOOKING`, **When** a user clicks "Book", **Then** the trade status changes to `BOOKED` and a booked timestamp is recorded.
3. **Given** a trade with any status, **When** a user clicks "Reject" and enters a rejection reason, **Then** the trade status changes to `REJECTED` and the reason is stored.
4. **Given** a trade with status `VALIDATION_FAILED`, **When** a user corrects the trade fields (e.g., changes the account to a valid one) and clicks "Re-validate", **Then** the trade is re-validated and, if it now passes, its status becomes `PENDING_BOOKING`.
5. **Given** a trade with status `PARSE_ERROR`, **When** a user manually fills in the trade fields and submits, **Then** validation runs on the entered data and the status updates accordingly.
6. **Given** the Trades Blotter, **When** a user applies filters for Status = "VALIDATION_FAILED" and Date Range = today, **Then** only matching trades are shown.
7. **Given** a new Kafka message arrives while the Trades Blotter is open, **When** the consumer processes the message, **Then** the new trade row appears in the blotter automatically without a page refresh.

---

### User Story 5 — Manual Trade Entry (Priority: P5)

A Trader needs to manually enter a trade into the system (e.g., a voice-brokered trade or a correction entry), using a form that leverages the same validation rules as Kafka-sourced trades.

**Why this priority**: Important for completeness of the demo, but it is a secondary input path. The primary path is Kafka. Placed last among core stories as it is purely additive.

**Independent Test**: With ref data and accounts seeded, a tester can open "New Trade", fill in all required fields using the dropdowns, submit, and see the new manual trade appear in the blotter with `source = manual` and status `PENDING_BOOKING`. No Kafka activity required.

**Acceptance Scenarios**:

1. **Given** the "New Trade" form, **When** a user selects a symbol from the autocomplete (populated from option series ref data), selects an account, exchange, and side, enters quantity and price, and submits, **Then** validation runs and the trade is created with `source = manual`.
2. **Given** a user submits a manual trade referencing an inactive option series, **When** the form is submitted, **Then** the trade is created with status `VALIDATION_FAILED` and the error is displayed.
3. **Given** a successfully submitted manual trade, **When** the user opens the Trades Blotter, **Then** the trade appears with `Source = manual` and can be booked or rejected like any other trade.

---

### User Story 6 — Raw FIXML Message Viewer (Priority: P6)

An Operations User or Developer needs to inspect the raw FIXML XML of any inbound Kafka message for debugging and audit purposes.

**Why this priority**: A supporting transparency feature. Valuable for troubleshooting but the system functions without it. Placed last as it is read-only and has no impact on trade processing.

**Independent Test**: With at least one Kafka message consumed (from any earlier test), a tester can open the Raw Messages page, click on a message, and see the full verbatim XML rendered with syntax highlighting. No trade booking or ref data changes are needed.

**Acceptance Scenarios**:

1. **Given** the Raw Messages page, **When** a user opens it, **Then** all inbound Kafka messages are listed with: Received Timestamp, Kafka Topic, Partition, Offset, Parse Status, and linked Trade ID (if parsed successfully).
2. **Given** a message in the list, **When** a user clicks it, **Then** the raw FIXML XML is displayed with XML syntax highlighting.
3. **Given** the Raw Messages page, **When** a user clicks "Copy to Clipboard" on a message, **Then** the raw XML is copied to the system clipboard.
4. **Given** the Raw Messages page, **When** a user filters by `parse_status = parse_error`, **Then** only messages that failed XML parsing are shown.
5. **Given** a message that parsed successfully, **When** a user clicks the linked Trade ID, **Then** they are navigated to the Trade Detail page for that trade.

---

### Edge Cases

- A FIXML message that is valid XML but does not contain a `<TrdCaptRpt>` element: stored as `parse_error` with description "unexpected root element".
- A FIXML trade where quantity is 0 or negative: fails validation with "quantity must be a positive integer".
- A FIXML trade where price is 0 or negative: fails validation with "price must be positive".
- A FIXML trade with a trade date in the future: fails validation with "trade date cannot be in the future".
- Duplicate Kafka message (same RptID already in the database): stored as a new raw message record AND a new trade record with status `DUPLICATE`, with the `duplicate_of_id` field pointing to the original Trade ID. Duplicate trades are visible in the blotter but the Book and Reject actions are disabled for them.
- Kafka consumer restart: the consumer resumes from the last committed offset; no messages skipped or re-processed.
- Option series expiration: no automatic deactivation in this demo; an expired series remains active unless manually deactivated.
- Concurrent edits: last-write-wins in this demo scope; no optimistic locking required.

---

## Requirements *(mandatory)*

### Functional Requirements

**Kafka Ingestion**

- **FR-001**: The system MUST consume trade messages from a configurable Kafka topic (default: `trade-inbound`) using a single consumer group.
- **FR-002**: The system MUST store every inbound Kafka message verbatim (raw XML, timestamp, topic, partition, offset) before any parsing or validation occurs.
- **FR-003**: The system MUST parse FIXML 5.0 SP2 `<TrdCaptRpt>` messages and extract the field set defined in the PRD (§5.5).
- **FR-004**: Messages that fail XML parsing MUST be stored with `parse_status = parse_error` and a human-readable error description; they MUST NOT produce a trade record.
- **FR-005**: Successfully parsed messages MUST be run through trade validation before a trade record is written.

**Trade Validation**

- **FR-010**: The system MUST validate that the option symbol exists in the option series reference data and is active.
- **FR-011**: The system MUST validate that both the buy-side account (`RptSide Side="1"`) and the sell-side account (`RptSide Side="2"`) referenced in the trade exist in the accounts list and are active.
- **FR-012**: The system MUST validate that the execution venue (exchange MIC) exists in the exchanges reference data.
- **FR-013**: The system MUST validate that side is one of the accepted values (Buy, Sell, Buy to Open, Buy to Close, Sell to Open, Sell to Close).
- **FR-014**: The system MUST validate that quantity is a positive integer greater than zero.
- **FR-015**: The system MUST validate that price is a positive decimal greater than zero.
- **FR-016**: The system MUST validate that the trade date is not in the future.
- **FR-017**: A trade failing any validation rule MUST be stored with status `VALIDATION_FAILED` and a list of ALL failing validation errors (not just the first).
- **FR-018**: A trade passing all validation rules MUST be stored with status `PENDING_BOOKING`.

**Reference Data**

- **FR-020**: Users MUST be able to create, read, update, and delete underlying equity symbols.
- **FR-021**: Users MUST be able to create, read, update, and delete option series entries; OCC symbol format MUST be validated on create/update.
- **FR-022**: Users MUST be able to create, read, update, and delete exchange entries.
- **FR-023**: The system MUST provide a seed script that pre-populates six standard US options exchanges (XCBO, XARC, XPHL, XISE, XBOS, XISX), sample underlyings, option series, accounts, and 20 sample FIXML messages. The seed script MUST be run once after `docker compose up` as a manual step: `docker compose run --rm api python scripts/seed.py`.

**Account Management**

- **FR-030**: Users MUST be able to create, read, update, and delete accounts.
- **FR-031**: Accounts MUST support three types: `proprietary`, `customer`, `market-maker`.
- **FR-032**: Account ID MUST be unique across all accounts.

**Trade Blotter**

- **FR-040**: The blotter MUST display all trades (Kafka and manual) in a paginated, sortable grid.
- **FR-041**: Users MUST be able to filter trades by status, symbol, account, date range, and source. The account filter MUST match trades where either the buy-side `account_ref` OR the sell-side `contra_account_ref` contains the search value.
- **FR-042**: Users MUST be able to view full trade detail including all fields and validation errors.
- **FR-043**: Users MUST be able to edit any field of any trade regardless of its current status (including BOOKED and REJECTED). After editing, the user must trigger re-validation; if validation passes, status resets to `PENDING_BOOKING`.
- **FR-044**: Users MUST be able to re-run validation on an edited trade via an explicit "Re-validate" action.
- **FR-045**: Users MUST be able to book a trade in `PENDING_BOOKING` status (status → `BOOKED`). The Book action MUST be disabled for trades in `DUPLICATE` status.
- **FR-046**: Users MUST be able to reject any non-DUPLICATE trade (status → `REJECTED`) with a mandatory rejection reason.
- **FR-047**: The blotter MUST update when new trades arrive without requiring a manual page refresh. The UI MUST poll the `/api/trades` endpoint every 3 seconds to reflect new and updated trades.

**Manual Trade Entry**

- **FR-050**: Users MUST be able to open a form to manually create a trade.
- **FR-051**: Symbol, Account, Exchange, and Side fields MUST use dropdowns or autocomplete backed by reference data.
- **FR-052**: Manual trades MUST be validated by the same rules as Kafka-sourced trades.
- **FR-053**: Manual trades MUST be stored with `source = manual`.

**Raw Message Viewer**

- **FR-060**: A dedicated page MUST list all inbound Kafka messages with metadata (timestamp, topic, partition, offset, parse status, linked trade ID).
- **FR-061**: Users MUST be able to view the raw FIXML XML of any message with syntax highlighting.
- **FR-062**: Users MUST be able to copy the raw XML to the clipboard.
- **FR-063**: Users MUST be able to filter messages by date range and parse status.
- **FR-064**: The raw messages list MUST update without requiring a manual page refresh. The UI MUST poll the `/api/raw-messages` endpoint every 3 seconds.

**Dashboard**

- **FR-080**: The system MUST provide a Dashboard as the default landing page (`/`).
- **FR-081**: The Dashboard MUST display trade counts grouped by status (PENDING_BOOKING, BOOKED, REJECTED, VALIDATION_FAILED, PARSE_ERROR, DUPLICATE).
- **FR-082**: The Dashboard MUST display the current Kafka consumer connectivity status (Connected / Disconnected / Reconnecting).
- **FR-083**: The Dashboard MUST display a recent activity feed showing the last 10 trade status change events (trade ID, status, timestamp).

**FIXML Simulation**

- **FR-090**: The system MUST provide a REST endpoint (`POST /api/simulate/fixml`) that accepts a raw XML string and publishes it to the configured Kafka topic, returning HTTP 202 with a message ID on success.
- **FR-091**: The UI MUST provide a "Simulate FIXML" page accessible from the sidebar navigation with a monospace textarea pre-filled with a valid sample FIXML Trade Capture Report.
- **FR-092**: The Simulate FIXML page MUST have a "Reset to sample" button that restores the pre-filled sample and a "View Raw Messages →" link for quick navigation to verify the published message was consumed.

**Two-sided FIXML Trades**

- **FR-093**: The FIXML parser MUST extract both sides of a Trade Capture Report: `<RptSide Side="1">` (buy side: `account_ref`, `side`) and `<RptSide Side="2">` (sell side: `contra_account_ref`, `contra_side`).
- **FR-094**: Both the buy-side and sell-side accounts MUST be validated against the accounts list during trade validation.

**System & Configuration**

- **FR-070**: The system MUST be startable with `docker compose up` with no manual setup beyond Docker being installed. Initial reference data is loaded by running the seed script once after startup (`docker compose run --rm api python scripts/seed.py`); this is the only required post-startup step.
- **FR-071**: Kafka connection parameters (broker address, topic, consumer group) are configured exclusively via environment variables. The Admin Settings page in the UI MUST display the current effective Kafka configuration (read-only); it does not allow in-app modification. Changes require restarting the consumer service with updated environment variables.
- **FR-072**: A Kafka connectivity status indicator MUST be visible in the GUI header at all times.
- **FR-073**: A seed script MUST be provided that populates sample ref data, accounts, and produces 20 sample FIXML messages to Kafka (15 valid, 3 with invalid accounts, 2 with invalid symbols).

### Key Entities

- **Underlying**: A tradeable equity symbol (e.g., AAPL). Has a ticker symbol, description, primary exchange, and active flag. Parent of option series.
- **Exchange**: A US options exchange identified by its MIC code (e.g., XCBO for CBOE). Has a short name, full name, and active flag.
- **Option Series**: A specific listed options contract. Identified by its OCC symbol. Child of an Underlying. Has put/call, strike price, expiration date, lot size, listed exchange, and active flag.
- **Account**: A trading account. Has a unique account ID, name, type (proprietary/customer/market-maker), clearing firm, and active flag.
- **Raw Message**: The verbatim record of a Kafka message. Has received timestamp, Kafka metadata (topic, partition, offset), the raw XML, and a parse status. Linked to a Trade if parsing succeeded.
- **Trade**: A trade booking record. Sourced from Kafka or entered manually. References an option series and account. Has status (PARSE_ERROR / VALIDATION_FAILED / PENDING_BOOKING / BOOKED / REJECTED / DUPLICATE), all FIXML-extracted fields, validation errors, rejection reason, and timestamps. DUPLICATE trades link to the original Trade ID.

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Starting from cold (`docker compose up --build`), all services are healthy and the UI is accessible within 90 seconds.
- **SC-002**: A valid FIXML trade message produced to Kafka appears in the Trades Blotter with status `PENDING_BOOKING` within 5 seconds of being produced.
- **SC-003**: A FIXML message with an invalid account appears in the blotter as `VALIDATION_FAILED` within 5 seconds, with an error message that names the invalid account.
- **SC-004**: A malformed (invalid XML) Kafka message appears in the Raw Messages page as `parse_error` and does NOT appear as a trade in the blotter.
- **SC-005**: An Operations User can create a new option series in under 2 minutes using the Ref Data UI, and immediately produce a Kafka trade for that series that validates successfully.
- **SC-006**: A Trader can manually enter and book a trade in under 3 minutes using the New Trade form and Trades Blotter.
- **SC-007**: The system correctly processes all 20 seed FIXML messages: 15 appear as `PENDING_BOOKING`, 3 as `VALIDATION_FAILED` (bad account), 2 as `VALIDATION_FAILED` (bad symbol).
- **SC-008**: Disconnecting the Kafka broker causes the header status indicator to show "Disconnected" within 15 seconds; reconnecting causes it to return to "Connected" within 15 seconds.
- **SC-009**: The raw FIXML XML of any inbound message is viewable (with syntax highlighting) within 2 clicks from the Raw Messages page.
- **SC-010**: The Dashboard correctly shows the count of trades in each status group; counts update within 5 seconds of a new trade being processed.

---

## Assumptions

---

### User Story 7 — FIXML Simulation (Priority: P7)

A Developer or Operations User needs to submit a raw FIXML message directly from the web UI to the Kafka topic — without needing command-line access — to simulate an inbound trade capture report during development and testing.

**Why this priority**: A developer convenience and testing tool. The system functions fully without it (the seed script and CLI producer are alternatives). Added post-implementation as an observable improvement over the CLI-only workflow.

**Independent Test**: With the system running, open the "Simulate FIXML" page, modify the pre-loaded sample message (e.g., change the quantity), click "Publish to Kafka", then navigate to Raw Messages — the new message appears with the correct timestamp and processes into a trade record within 5 seconds.

**Acceptance Scenarios**:

1. **Given** the "Simulate FIXML" page, **When** a user edits the textarea containing valid FIXML and clicks "Publish to Kafka", **Then** the message is published to the `trade-inbound` topic and a success confirmation (message ID and topic name) is displayed.
2. **Given** the "Simulate FIXML" page, **When** a user submits an empty textarea, **Then** the submit button is disabled and no request is sent.
3. **Given** a published FIXML message, **When** the consumer processes it, **Then** a new raw message record and trade record appear in the respective pages within 5 seconds.
4. **Given** the "Simulate FIXML" page, **When** the user clicks "Reset to sample", **Then** the textarea reverts to the pre-loaded valid sample FIXML.

---

## Assumptions

- **No authentication**: The demo system has no user login or role-based access control. All users have full access to all features. Authentication can be added in a future iteration.
- **Single environment**: The system runs as a single docker-compose stack on a developer's local machine. No multi-environment (staging/prod) concerns apply.
- **Demo-scale performance**: The system is designed for up to ~10 messages/second via Kafka. No horizontal scaling, caching layers, or high-availability configuration is required.
- **No holiday/weekend calendar**: Trade date validation checks only that the date is not in the future; it does not validate against exchange calendars or settlement schedules.
- **No position keeping**: The system books trades only. It does not calculate positions, P&L, greeks, or net exposure.
- **Single Kafka partition**: The demo Kafka topic uses a single partition. Partition ordering guarantees apply; no parallel consumer partition assignment is needed.
- **OCC symbology**: Option series are identified using standard OCC 21-character symbology. The system validates the format but does not cross-reference an external symbology service.
- **PostgreSQL as the only datastore**: All data (ref data, accounts, trades, raw messages) is stored in a single PostgreSQL instance. No secondary stores (Redis, Elasticsearch, etc.) are used.
- **Seed script is idempotent**: Running the seed script multiple times will not create duplicate underlying/exchange/account records (upsert behaviour); it will produce additional Kafka messages each run.
- **Browser target**: The React-Admin UI targets modern desktop browsers (Chrome, Firefox, Edge). Mobile/tablet layouts are not required.
