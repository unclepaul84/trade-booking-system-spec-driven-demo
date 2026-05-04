# Product Requirements Document
## US Listed Options Trade Booking System — Simplified Demo

**Version:** 1.0  
**Date:** May 4, 2026  
**Status:** Draft

---

## 1. Overview

This document describes the requirements for a simplified, demo-grade trade booking system for US Listed Options. The purpose is to showcase a spec-driven development workflow: a Kafka-based trade intake pipeline, reference data management, trade validation, manual booking, and a web GUI — all backed by FIXML message handling.

---

## 2. Goals & Scope

### Goals
- Demonstrate an end-to-end trade booking flow for US Listed Options.
- Ingest trade messages from Kafka in FIXML format.
- Validate inbound trade messages against configurable reference data and accounts.
- Provide a GUI for managing reference data, accounts, and trades.
- Allow manual entry and editing of trades.
- Expose raw inbound message inspection in the UI.

### Out of Scope (for this demo)
- Real exchange connectivity or FIX session management.
- Position keeping, P&L, or risk calculations.
- Multi-asset classes beyond US Listed Options (equity options listed on US exchanges: CBOE, NYSE Arca, Nasdaq PHLX, etc.).
- Production-grade security, HA, or DR.

---

## 3. User Personas

| Persona | Description |
|---|---|
| **Operations User** | Manages ref data (underlyings, option series, exchanges) and accounts. Reviews and corrects trade bookings. |
| **Trader / Middle Office** | Monitors incoming trades, manually books or amends trades. |
| **Administrator** | Configures Kafka connectivity and system settings. |

---

## 4. System Architecture (High Level)

```
┌──────────────────────────────────────────────────────────────────┐
│                        Web GUI (React)                           │
│  ┌─────────────┐ ┌──────────────┐ ┌──────────┐ ┌─────────────┐ │
│  │  Ref Data   │ │   Accounts   │ │  Trades  │ │ Raw Messages│ │
│  │  Management │ │  Management  │ │  Blotter │ │   Viewer    │ │
│  └─────────────┘ └──────────────┘ └──────────┘ └─────────────┘ │
└───────────────────────────┬──────────────────────────────────────┘
                            │ REST / WebSocket
┌───────────────────────────▼──────────────────────────────────────┐
│                     Backend API (Node.js / Python)               │
│  ┌──────────────┐  ┌────────────────┐  ┌───────────────────────┐ │
│  │  Trade Svc   │  │  Ref Data Svc  │  │  Message Store Svc    │ │
│  └──────────────┘  └────────────────┘  └───────────────────────┘ │
└────────┬──────────────────────────────────────────────────────────┘
         │
┌────────▼───────────┐        ┌──────────────────────────────────┐
│   Kafka Consumer   │◄───────│  Apache Kafka (trade-inbound     │
│   (FIXML Parser &  │        │  topic)                          │
│    Validator)      │        └──────────────────────────────────┘
└────────────────────┘
         │
┌────────▼───────────┐
│   Database         │
│   (PostgreSQL /    │
│    SQLite for demo)│
└────────────────────┘
```

---

## 5. Functional Requirements

### 5.1 Kafka Trade Ingestion

| ID | Requirement |
|---|---|
| KFX-01 | The system SHALL consume trade messages from a configurable Kafka topic (default: `trade-inbound`). |
| KFX-02 | Trade messages SHALL be in FIXML 5.0 SP2 format (Trade Capture Report — `<TrdCaptRpt>`). |
| KFX-03 | Each raw inbound message SHALL be stored verbatim (raw XML string, timestamp, Kafka partition, offset) before any processing. |
| KFX-04 | The system SHALL parse FIXML XML and extract relevant trade fields (see §5.5). |
| KFX-05 | Parsing failures SHALL result in the message being stored with status `PARSE_ERROR` and an error description. |
| KFX-06 | Kafka broker address, topic, consumer group, and TLS settings SHALL be configurable via the Admin UI or a config file. |

### 5.2 Reference Data Management

Reference data defines the universe of valid instruments and venues.

#### 5.2.1 Underlyings

| ID | Requirement |
|---|---|
| RD-01 | Users SHALL be able to create, edit, and delete underlying equity symbols (e.g., AAPL, SPY). |
| RD-02 | Each underlying SHALL have: Symbol (ticker), Description, Exchange (primary listing), Active flag. |

#### 5.2.2 Option Series

| ID | Requirement |
|---|---|
| RD-10 | Users SHALL be able to create, edit, and delete option series entries. |
| RD-11 | Each option series SHALL have: OCC Symbol, Underlying Symbol (FK), Put/Call, Strike Price, Expiration Date, Lot Size (default 100), Listed Exchange(s), Active flag. |
| RD-12 | The OCC Symbol SHALL be validated against the standard OCC symbology format: `XXXXXXXXXYYMMDDCNNNNNNNN` (6-char root, 6-digit date, C/P, 8-digit strike). |

#### 5.2.3 Exchanges

| ID | Requirement |
|---|---|
| RD-20 | Users SHALL be able to create, edit, and delete exchange entries. |
| RD-21 | Each exchange SHALL have: MIC code, Short Name, Full Name, Active flag. |
| RD-22 | Pre-populated exchanges SHALL include: XCBO (CBOE), XARC (NYSE Arca), XPHL (Nasdaq PHLX), XISE (ISE), XBOS (BOX), XISX (ISE Gemini). |

### 5.3 Account Management

| ID | Requirement |
|---|---|
| ACC-01 | Users SHALL be able to create, edit, and delete accounts. |
| ACC-02 | Each account SHALL have: Account ID, Account Name, Account Type (proprietary \| customer \| market-maker), Broker/Clearing Firm, Active flag. |
| ACC-03 | Accounts SHALL be searchable and filterable by type and active status. |

### 5.4 Trade Validation

Upon successful parsing, each inbound FIXML trade SHALL be validated:

| ID | Requirement |
|---|---|
| VAL-01 | **Symbol validation**: The option symbol in the trade SHALL exist in the Option Series ref data and be Active. |
| VAL-02 | **Account validation**: The account in the trade SHALL exist in Account Management and be Active. |
| VAL-03 | **Exchange validation**: The execution venue SHALL exist in the Exchange ref data. |
| VAL-04 | **Side validation**: Side SHALL be one of: Buy (`1`), Sell (`2`), Buy to Open, Buy to Close, Sell to Open, Sell to Close. |
| VAL-05 | **Quantity validation**: Quantity SHALL be a positive integer > 0. |
| VAL-06 | **Price validation**: Price SHALL be a positive decimal. |
| VAL-07 | **Trade Date validation**: Trade date SHALL not be a future date (demo: no holiday/weekend check). |
| VAL-08 | A trade that fails any validation SHALL be stored with status `VALIDATION_FAILED` and a list of all validation errors. |
| VAL-09 | A trade that passes all validations SHALL be stored with status `PENDING_BOOKING`. |

### 5.5 FIXML Field Mapping

The following FIXML fields from `<TrdCaptRpt>` SHALL be extracted:

| FIXML Field | FIX Tag | Internal Field |
|---|---|---|
| `TrdTyp` | 828 | Trade Type |
| `LastQty` | 32 | Quantity |
| `LastPx` | 31 | Price |
| `TrdDt` | 75 | Trade Date |
| `BizDt` | 715 | Business Date |
| `Sym` (in `<Instrmt>`) | 55 | Symbol |
| `CFI` (in `<Instrmt>`) | 461 | CFI Code |
| `StrkPx` (in `<Instrmt>`) | 202 | Strike Price |
| `Mat` (in `<Instrmt>`) | 541 | Maturity Date |
| `PutCall` (in `<Instrmt>`) | 201 | Put/Call |
| `Exch` (in `<Instrmt>`) | 207 | Exchange |
| `Side` (in `<RptSide>`) | 54 | Side |
| `Acct` (in `<RptSide>`) | 1 | Account |
| `ClOrdID` (in `<RptSide>`) | 11 | Client Order ID |
| `ExecID` | 17 | Execution ID |
| `RptID` | 571 | Report ID |

### 5.6 Trade Blotter

| ID | Requirement |
|---|---|
| TRD-01 | The trades blotter SHALL display all trades (from Kafka and manually entered) in a paginated, sortable grid. |
| TRD-02 | Columns: Trade ID, Status, Symbol, Side, Quantity, Price, Trade Date, Account, Exchange, Source (kafka \| manual), Created At. |
| TRD-03 | Trades SHALL be filterable by: Status, Symbol, Account, Date Range, Source. |
| TRD-04 | Clicking a trade row SHALL open a Trade Detail panel showing all fields and validation errors (if any). |
| TRD-05 | Users SHALL be able to manually **edit** any trade field and re-validate, regardless of current status. |
| TRD-06 | Users SHALL be able to manually **book** a trade (change status to `BOOKED`) from `PENDING_BOOKING` or after correction. |
| TRD-07 | Users SHALL be able to **reject** a trade (status → `REJECTED`) with a mandatory rejection reason. |
| TRD-08 | Trade status transitions: `PARSE_ERROR` → (edit) → `PENDING_BOOKING` → `BOOKED` or `REJECTED`. |

### 5.7 Manual Trade Entry

| ID | Requirement |
|---|---|
| MAN-01 | Users SHALL be able to open a "New Trade" form to manually enter all trade fields. |
| MAN-02 | The form SHALL use dropdowns/autocomplete for Symbol (from ref data), Account, Exchange, and Side. |
| MAN-03 | Submitting the form SHALL run the same validation logic as inbound Kafka trades (§5.4). |
| MAN-04 | Manually entered trades SHALL be stored with `source = manual`. |

### 5.8 Raw Message Viewer

| ID | Requirement |
|---|---|
| RAW-01 | The GUI SHALL have a dedicated "Raw Messages" page listing all inbound Kafka messages. |
| RAW-02 | The list SHALL show: Received Timestamp, Kafka Topic, Partition, Offset, Parse Status, linked Trade ID (if parsed). |
| RAW-03 | Clicking a message SHALL display the raw FIXML XML with syntax highlighting. |
| RAW-04 | Users SHALL be able to filter messages by: date range, parse status. |
| RAW-05 | Users SHALL be able to copy the raw XML to clipboard. |

### 5.9 Real-time Updates

| ID | Requirement |
|---|---|
| RT-01 | The trades blotter and raw messages page SHALL update in real-time when new Kafka messages arrive (WebSocket push). |
| RT-02 | A status indicator in the GUI header SHALL show Kafka consumer connectivity (Connected / Disconnected / Reconnecting). |

---

## 6. Non-Functional Requirements

| ID | Requirement |
|---|---|
| NFR-01 | The system SHALL be runnable locally via `docker compose up` with no external dependencies beyond Docker. |
| NFR-02 | A Kafka instance (single-broker) SHALL be included in the docker-compose stack. |
| NFR-03 | The GUI SHALL be responsive and usable on a 1440px wide desktop. |
| NFR-04 | The system SHALL handle up to 10 messages/second inbound throughput (demo scale). |
| NFR-05 | All API endpoints SHALL return JSON. |
| NFR-06 | The system SHALL include a seed script to populate sample ref data, accounts, and replay sample FIXML trade messages into Kafka. |

---

## 7. Data Model (Simplified)

### `underlyings`
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| symbol | VARCHAR(10) UNIQUE | Ticker, e.g. AAPL |
| description | TEXT | |
| primary_exchange_mic | VARCHAR(4) FK | → exchanges |
| active | BOOLEAN | Default true |

### `exchanges`
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| mic | VARCHAR(4) UNIQUE | e.g. XCBO |
| short_name | VARCHAR(20) | |
| full_name | TEXT | |
| active | BOOLEAN | |

### `option_series`
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| occ_symbol | VARCHAR(21) UNIQUE | OCC standard format |
| underlying_id | UUID FK | → underlyings |
| put_call | CHAR(1) | 'P' or 'C' |
| strike_price | DECIMAL(12,4) | |
| expiration_date | DATE | |
| lot_size | INTEGER | Default 100 |
| listed_exchange_mic | VARCHAR(4) FK | → exchanges |
| active | BOOLEAN | |

### `accounts`
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| account_id | VARCHAR(50) UNIQUE | |
| account_name | TEXT | |
| account_type | VARCHAR(20) | proprietary / customer / market-maker |
| clearing_firm | VARCHAR(100) | |
| active | BOOLEAN | |

### `raw_messages`
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| received_at | TIMESTAMPTZ | |
| kafka_topic | VARCHAR(255) | |
| kafka_partition | INTEGER | |
| kafka_offset | BIGINT | |
| raw_xml | TEXT | Verbatim FIXML |
| parse_status | VARCHAR(20) | ok / parse_error |
| parse_error_detail | TEXT | Null if ok |

### `trades`
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| raw_message_id | UUID FK NULL | → raw_messages; null if manual |
| source | VARCHAR(10) | kafka / manual |
| status | VARCHAR(20) | PARSE_ERROR / VALIDATION_FAILED / PENDING_BOOKING / BOOKED / REJECTED |
| report_id | VARCHAR(64) | FIXML RptID |
| exec_id | VARCHAR(64) | |
| cl_ord_id | VARCHAR(64) | |
| occ_symbol | VARCHAR(21) | |
| option_series_id | UUID FK NULL | → option_series |
| side | VARCHAR(20) | |
| quantity | INTEGER | |
| price | DECIMAL(12,4) | |
| trade_date | DATE | |
| account_id | UUID FK NULL | → accounts |
| exchange_mic | VARCHAR(4) | |
| validation_errors | JSONB | Array of error strings |
| rejection_reason | TEXT | |
| booked_at | TIMESTAMPTZ | |
| created_at | TIMESTAMPTZ | |
| updated_at | TIMESTAMPTZ | |

---

## 8. API Endpoints (Summary)

### Reference Data
| Method | Path | Description |
|---|---|---|
| GET/POST | `/api/underlyings` | List / create underlyings |
| GET/PUT/DELETE | `/api/underlyings/:id` | Get / update / delete underlying |
| GET/POST | `/api/option-series` | List / create option series |
| GET/PUT/DELETE | `/api/option-series/:id` | Get / update / delete option series |
| GET/POST | `/api/exchanges` | List / create exchanges |
| GET/PUT/DELETE | `/api/exchanges/:id` | Get / update / delete exchange |

### Accounts
| Method | Path | Description |
|---|---|---|
| GET/POST | `/api/accounts` | List / create accounts |
| GET/PUT/DELETE | `/api/accounts/:id` | Get / update / delete account |

### Trades
| Method | Path | Description |
|---|---|---|
| GET | `/api/trades` | List trades (filterable) |
| POST | `/api/trades` | Create manual trade |
| GET | `/api/trades/:id` | Get trade detail |
| PUT | `/api/trades/:id` | Edit trade fields |
| POST | `/api/trades/:id/book` | Book a trade |
| POST | `/api/trades/:id/reject` | Reject a trade |
| POST | `/api/trades/:id/revalidate` | Re-run validation |

### Raw Messages
| Method | Path | Description |
|---|---|---|
| GET | `/api/raw-messages` | List raw messages (filterable) |
| GET | `/api/raw-messages/:id` | Get raw message detail (includes raw XML) |

### System
| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | Health check |
| GET/PUT | `/api/config/kafka` | Get / update Kafka configuration |
| WebSocket | `/ws` | Real-time trade and message push events |

---

## 9. GUI Pages & Navigation

| Page | Path | Description |
|---|---|---|
| **Dashboard** | `/` | Summary counts: trades by status, Kafka consumer status, recent activity feed. |
| **Trades Blotter** | `/trades` | Paginated, filterable trade grid with book/reject actions. |
| **New Trade** | `/trades/new` | Manual trade entry form. |
| **Trade Detail** | `/trades/:id` | Full trade detail, validation errors, edit form, status history. |
| **Raw Messages** | `/messages` | List of all raw Kafka messages with FIXML viewer. |
| **Underlyings** | `/ref-data/underlyings` | CRUD table for underlyings. |
| **Option Series** | `/ref-data/option-series` | CRUD table for option series. |
| **Exchanges** | `/ref-data/exchanges` | CRUD table for exchanges. |
| **Accounts** | `/accounts` | CRUD table for accounts. |
| **Settings** | `/settings` | Kafka broker configuration. |

---

## 10. Sample FIXML Message

```xml
<FIXML xmlns="http://www.fixprotocol.org/FIXML-5-0-SP2">
  <TrdCaptRpt RptID="TCR-20260504-001" ExecID="EXEC-001" TrdTyp="0"
              LastQty="10" LastPx="3.50" TrdDt="2026-05-04" BizDt="2026-05-04">
    <Instrmt Sym="AAPL" CFI="OCESXX" PutCall="1" StrkPx="200.00"
             Mat="2026-05-15" Exch="XCBO"/>
    <RptSide Side="1" Acct="ACCT-001" ClOrdID="ORD-20260504-001"/>
  </TrdCaptRpt>
</FIXML>
```

---

## 11. Technology Stack (Recommended)

| Component | Technology |
|---|---|
| Frontend | React 18, TypeScript, Vite, TanStack Table, React Query |
| Backend API | Node.js 20, Express (or Fastify), TypeScript |
| Kafka Consumer | kafkajs |
| FIXML Parsing | fast-xml-parser |
| Database | PostgreSQL 16 (via docker-compose) |
| ORM / Query Builder | Drizzle ORM |
| Real-time | WebSocket (ws library) |
| Containerization | Docker, docker-compose |
| Seed / Test Data | Custom seed script + sample FIXML producer script |

---

## 12. Docker Compose Services

| Service | Image | Port |
|---|---|---|
| `postgres` | postgres:16-alpine | 5432 |
| `kafka` | confluentinc/cp-kafka:7.6 | 9092 (internal), 29092 (host) |
| `zookeeper` | confluentinc/cp-zookeeper:7.6 | 2181 |
| `api` | (build from ./api) | 3001 |
| `ui` | (build from ./ui) | 3000 |

---

## 13. Seed & Demo Data

The seed script SHALL:
1. Insert 5 underlyings: AAPL, MSFT, SPY, QQQ, TSLA.
2. Insert 6 exchanges (see §5.2.3).
3. Insert 10 option series across the underlyings (mix of calls and puts, various strikes and expirations).
4. Insert 4 accounts (2 customer, 1 proprietary, 1 market-maker).
5. Produce 20 sample FIXML trade messages to Kafka: 15 valid trades, 3 with invalid accounts, 2 with invalid symbols.

---

## 14. Acceptance Criteria

| # | Criteria |
|---|---|
| AC-01 | Starting the system with `docker compose up` brings up all services within 60 seconds with no manual steps. |
| AC-02 | A valid FIXML trade message produced to the Kafka topic appears in the trades blotter within 5 seconds, with status `PENDING_BOOKING`. |
| AC-03 | A FIXML message with an unknown account appears with status `VALIDATION_FAILED` and an error message naming the unknown account. |
| AC-04 | A malformed XML message appears in Raw Messages with status `parse_error` and is NOT added to the trades blotter. |
| AC-05 | A user can manually enter a trade, submit it, and see it in the blotter with status `PENDING_BOOKING`. |
| AC-06 | A user can book a `PENDING_BOOKING` trade; its status changes to `BOOKED`. |
| AC-07 | A user can view the raw FIXML XML of any inbound Kafka message from the Raw Messages page. |
| AC-08 | A user can add a new option series in Ref Data, then produce a trade for that series and have it validate successfully. |
| AC-09 | The Kafka connectivity indicator in the header reflects the real consumer state (disconnect Kafka → indicator turns red). |
