# Implementation Plan: US Listed Options Trade Booking System

**Branch**: `001-options-trade-booking-system` | **Date**: 2026-05-04 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `specs/001-options-trade-booking-system/spec.md`

## Summary

A containerized demo of a US Listed Options trade booking system. Inbound FIXML trade messages are consumed from Apache Kafka, parsed, validated against reference data and accounts, and stored in PostgreSQL. A React-Admin web UI provides ref data management (underlyings, option series, exchanges), account management, a real-time trade blotter with book/reject/edit/re-validate workflows, manual trade entry, and a raw FIXML message viewer. The UI polls the REST API every 3 seconds for live updates. The entire system starts with `docker compose up`.

**Technical approach** (from research.md):
- Kafka consumer runs as a separate Python process using a confluent-kafka synchronous poll loop
- FastAPI serves the REST API only; the UI polls REST endpoints every 3 seconds for live updates
- React-Admin 5 uses `ra-data-simple-rest` v5 adapter; **RA v5 sends pagination/sort as JSON arrays** (`range=[0,24]`, `sort=["field","ASC"]`) — a shared `parse_list_params` FastAPI dependency (`api/dependencies.py`) normalises both RA v5 and legacy `_start/_end` formats; FastAPI returns `X-Total-Count` headers
- Alembic migrations run via a dedicated `migrate` docker-compose service before API/consumer start

## Technical Context

**Language/Version**: Python 3.12 (API + Consumer), TypeScript / Node 20 (UI build only)
**Primary Dependencies**:
- API: FastAPI, Uvicorn, SQLAlchemy 2.x (async), asyncpg, Alembic, Pydantic v2
- Consumer: confluent-kafka-python, SQLAlchemy 2.x (sync), psycopg2-binary
- UI: React 18, React-Admin 5.x, ra-data-simple-rest, Vite
**Storage**: PostgreSQL 16 (single instance, shared by API and consumer)
**Testing**: pytest (API unit + validation logic); no UI tests required for demo
**Target Platform**: Linux containers via Docker Compose; desktop Chrome/Firefox/Edge for UI
**Project Type**: Multi-service web application (API service + consumer service + UI service)
**Performance Goals**: ≤10 messages/second inbound Kafka throughput; UI response <500ms p95 (demo scale)
**Constraints**: Single `docker compose up` startup; no auth; no mobile; no position keeping
**Scale/Scope**: Single developer workstation; ~20 seed messages; ~10 simultaneous UI users max

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design — all gates PASS.*

| Principle | Gate | Status |
|---|---|---|
| I. Containerization-First | All services in docker-compose.yml; no host dependencies | ✅ PASS — api, consumer, ui, db, kafka, zookeeper, migrate all in compose |
| II. Spec-Driven Development | PRD → spec → plan → tasks sequence | ✅ PASS — all artifacts exist |
| III. Validation at Boundaries | FIXML validated at parser; API inputs validated via Pydantic; validation is a discrete module | ✅ PASS — `consumer/validation.py` is standalone and reused by API |
| IV. Separation of Concerns | Consumer / API / DB / UI are separate layers | ✅ PASS — consumer→API only via shared DB events table; no HTTP calls between services |
| V. Simplicity | No extra stores, no auth, standard library XML parser, no abstraction layers | ✅ PASS — `xml.etree.ElementTree`, ra-data-simple-rest, no Redis |

**No violations. Complexity Tracking section not needed.**

## Project Structure

### Documentation (this feature)

```text
specs/001-options-trade-booking-system/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── api.md           # REST endpoint contracts
│   └── fixml-message.md # FIXML parse/field mapping contract
└── tasks.md             # Phase 2 output (created by /speckit.tasks)
```

### Source Code (repository root)

```text
api/                          # FastAPI backend service
├── Dockerfile
├── alembic.ini
├── alembic/
│   ├── env.py
│   └── versions/
│       ├── 001_create_exchanges.py
│       ├── 002_create_underlyings.py
│       ├── 003_create_option_series.py
│       ├── 004_create_accounts.py
│       ├── 005_create_raw_messages.py
│       ├── 006_create_trades.py
│       └── 007_create_events.py
├── requirements.txt
├── main.py                   # FastAPI app entrypoint; mounts all routers
├── database.py               # SQLAlchemy async engine + session factory
├── models/
│   ├── __init__.py
│   ├── exchange.py
│   ├── underlying.py
│   ├── option_series.py
│   ├── account.py
│   ├── raw_message.py
│   ├── trade.py
│   └── event.py
├── schemas/                  # Pydantic request/response schemas
│   ├── exchange.py
│   ├── underlying.py
│   ├── option_series.py
│   ├── account.py
│   ├── raw_message.py
│   └── trade.py
├── routers/
│   ├── exchanges.py
│   ├── underlyings.py
│   ├── option_series.py
│   ├── accounts.py
│   ├── trades.py
│   ├── raw_messages.py
│   ├── simulate.py            # POST /api/simulate/fixml — publish raw XML to Kafka
│   └── system.py             # /health, /config/kafka, /kafka-status, /dashboard
├── dependencies.py           # Shared parse_list_params — normalises RA v5 range/sort/filter params
├── services/
│   ├── trade_service.py      # Book, reject, revalidate logic
│   └── dashboard_service.py
├── validation.py             # Standalone validation module (duplicated into consumer)
└── scripts/
    ├── seed.py               # Seed ref data + produce 20 FIXML messages
    └── produce_trade.py      # CLI utility to produce a single custom FIXML trade

consumer/                     # Kafka consumer service
├── Dockerfile
├── requirements.txt
├── main.py                   # Entrypoint; starts KafkaConsumerThread
├── consumer.py               # KafkaConsumerThread (confluent-kafka poll loop)
├── parser.py                 # FIXML parsing with xml.etree.ElementTree
├── database.py               # SQLAlchemy sync engine + session factory (separate from API)
└── models/                   # SQLAlchemy models (shared schema, separate package)
    └── (symlinked or duplicated from api/models — see note below)

ui/                           # React-Admin frontend
├── Dockerfile
├── package.json
├── vite.config.ts
├── index.html
└── src/
    ├── main.tsx
    ├── App.tsx               # React-Admin <Admin> root with dataProvider + routes
    ├── dataProvider.ts       # ra-data-simple-rest configured with X-Total-Count
    ├── hooks/
    │   └── usePolling.ts     # setInterval-based polling hook for auto-refresh
    ├── resources/
    │   ├── exchanges/        # List, Show, Create, Edit components
    │   ├── underlyings/
    │   ├── optionSeries/
    │   ├── accounts/
    │   ├── trades/           # List, Show, Edit; custom Book/Reject/Revalidate actions
    │   └── rawMessages/      # List, Show with XML syntax highlight
    ├── pages/
    │   ├── Dashboard.tsx     # Trade counts, Kafka status, activity feed
    │   ├── NewTrade.tsx      # Manual trade entry form
    │   ├── Settings.tsx      # Read-only Kafka configuration display
    │   └── SimulateFIXML.tsx # Textarea + Publish to Kafka form
    └── components/
        ├── KafkaStatusIndicator.tsx
        ├── ValidationErrorsList.tsx
        └── XmlViewer.tsx     # Syntax-highlighted XML display

> **App.tsx layout note**: A custom `CustomMenu` + `CustomLayout` wraps the React-Admin `<Admin>` to add the "Simulate FIXML" sidebar link via `MenuItemLink`. The `layout` prop on `<Admin>` uses the custom layout.

docker-compose.yml
.env.example
```

**Structure Decision**: Multi-service web application layout with `api/`, `consumer/`, and `ui/` as top-level directories, matching the constitution's Separation of Concerns principle. The `api/` service owns the database schema (Alembic) and shared models. The consumer accesses the same database via its own SQLAlchemy sync session for simplicity; SQLAlchemy models are duplicated between `api/models/` and `consumer/models/` to avoid a circular dependency in the Docker build context.

> **Consumer models note**: In a production system, shared models would live in a Python package. For this demo, the consumer duplicates the table definitions. Both sets must stay in sync — a tasks checklist item will enforce this.

## Complexity Tracking

*No constitution violations — section not applicable.*
