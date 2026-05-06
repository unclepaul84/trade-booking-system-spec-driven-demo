# US Listed Options Trade Booking System
### A Spec-Driven, AI-Accelerated Fintech Demo

---

## What This Is

This repository demonstrates how a modern, production-shaped fintech system can be designed and built **end-to-end using AI-assisted, spec-driven development** — from product requirements through to running, containerised software.

The system itself is a **US Listed Options trade booking platform**: it ingests FIXML trade capture reports from Kafka, validates them against reference data, persists the results, and provides an operations UI for trade management and automated rule-based booking decisions.

Every line of code was produced by following a strict governance workflow:

```
PRD → Specification → Architecture Plan → Ordered Task List → Implementation
```

At each stage, GitHub Copilot (powered by Claude Sonnet) acted as the primary implementer — with humans playing the role of product owner and reviewer rather than coder.

---

## Goals

| Goal | Description |
|---|---|
| **Prove the methodology** | Show that a senior engineer's intent, captured in structured specs, is sufficient for an AI agent to produce a coherent, working system — with no hand-written code required. |
| **Demonstrate fintech depth** | Cover the real complexities of trade booking: FIXML parsing, OCC symbology, two-sided trade representation, reference data validation, audit trails, and automated action rules. |
| **Ship production-shaped software** | All services run in Docker Compose, use PostgreSQL with Alembic migrations, expose typed REST APIs and websockets, and follow security and separation-of-concerns principles. |
| **Iterate featues quickly** | A second feature — the Auto-Action Rules Engine — was specified, planned, and fully implemented as a follow-on feature, demonstrating how the workflow scales beyond the initial build. |

---

## System Architecture

```mermaid
graph TB
    subgraph External["External / Upstream"]
        FIXML["FIXML Trade\nCapture Reports"]
    end

    subgraph Broker["Message Broker"]
        KAFKA["Apache Kafka\nKRaft Mode\nTopic: trade-inbound"]
    end

    subgraph Backend["Backend Services (Docker Compose)"]
        CONSUMER["Kafka Consumer\nPython · psycopg2\n─────────────────\nFIXML Parse\nField Extract\nValidation\nAuto-Action Trigger"]
        API["Trade Booking API\nFastAPI · asyncpg\n─────────────────\nTrade CRUD\nRef Data CRUD\nAuto-Action Rules\nAudit Log\nWebSocket Push"]
        DB[("PostgreSQL 16\n─────────────\ntrades\naccounts\nexchanges\nunderlyings\noption_series\nauto_action_rules\nauto_action_audit_log")]
        RULES["Auto-Action\nRules Engine\nsimpleeval\n─────────────\nExpression Eval\nContext Builder\nBook / Reject\nAudit Write"]
    end

    subgraph UI["Operations UI"]
        REACT["React-Admin · MUI\n─────────────────\nTrade Blotter\nRef Data Management\nRule Authoring (Monaco)\nWhat-If Testing\nAudit History"]
    end

    FIXML -->|"produce"| KAFKA
    KAFKA -->|"consume"| CONSUMER
    CONSUMER -->|"INSERT raw_message\nINSERT trade\nvalidate"| DB
    CONSUMER -->|"invoke"| RULES
    RULES -->|"UPDATE trade status\nINSERT audit_log"| DB
    API <-->|"async SQLAlchemy"| DB
    API -->|"invoke on\nPENDING_BOOKING"| RULES
    REACT <-->|"REST + WebSocket"| API
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Message Broker** | Apache Kafka 7.9 (KRaft — no ZooKeeper) |
| **Consumer** | Python 3.12, confluent-kafka, psycopg2 |
| **API** | FastAPI, SQLAlchemy (async), Alembic, asyncpg |
| **Rules Engine** | simpleeval (safe Python AST evaluation) |
| **Database** | PostgreSQL 16 |
| **UI** | React 18, React-Admin v5, MUI v6, Monaco Editor |
| **Infrastructure** | Docker Compose (single-command startup) |

---

## Features

### Feature 1 — Trade Booking Pipeline
- **FIXML ingestion** via Kafka: parse, extract, validate, persist
- **Reference data management**: exchanges (MIC), underlyings, OCC option series, accounts
- **Two-sided trade representation**: buy-side and sell-side accounts per FIXML spec
- **Validation engine**: symbol lookup, account lookup, field-level checks with structured error detail
- **Trade blotter UI**: status filtering, manual booking/rejection, trade detail with event history
- **WebSocket push** for real-time trade status updates

### Feature 2 — Auto-Action Rules Engine
- **Rule authoring** with Monaco editor and a Python-like boolean expression syntax
- **Safe expression evaluation** via `simpleeval` — no arbitrary code execution
- **Inline validation**: unknown variable detection with did-you-mean suggestions, syntax position errors
- **What-if testing**: evaluate any saved rule against existing trades or a raw FIXML payload — without creating a trade
- **Automated action on arrival**: consumer fires rules immediately after a trade reaches `PENDING_BOOKING`
- **Full audit trail**: every auto-action recorded with rule snapshot, evaluated context, and timestamp
- **Operations UI**: rule list with active toggle, priority ordering, delete confirmation, audit history per trade

---

## Development Methodology

This project uses **SpecKit** — a structured AI development workflow implemented as VS Code agent prompts. Each feature follows the same governance pipeline:

```
PRD (product intent)
  └── /specs/{feature}/spec.md        ← user stories + acceptance criteria
        └── /specs/{feature}/plan.md  ← architecture + design decisions
              └── /specs/{feature}/tasks.md  ← ordered, dependency-resolved task list
                    └── Implementation by AI agent (GitHub Copilot)
```

**Key discipline**: No implementation begins without a completed spec. If a new requirement emerges during implementation, the spec is updated first. This ensures the AI agent always works from a coherent, reviewable intent — not from ad-hoc prompts.

The [project constitution](.specify/memory/constitution.md) encodes non-negotiable architectural principles — containerisation-first, validation at boundaries, separation of concerns, and UI design conformance — which every AI-generated implementation is held to.

---

## Running the Demo

**Prerequisites**: Docker Desktop (or Docker Engine + Compose plugin)

```bash
# Start all services
docker compose up --build -d

# Seed reference data, sample trades, and demo auto-action rules
docker compose run --rm api python scripts/seed.py
```

| Service | URL |
|---|---|
| Operations UI | http://localhost:3000 |
| Trade Booking API | http://localhost:3001/docs |
| PostgreSQL | localhost:5432 |
| Kafka | localhost:29092 |

---

## Repository Structure

```
├── api/                    # FastAPI backend + Alembic migrations
│   ├── models/             # SQLAlchemy ORM models
│   ├── routers/            # REST endpoint handlers
│   ├── services/           # Business logic (trade, auto-action, validation)
│   ├── schemas/            # Pydantic request/response schemas
│   └── scripts/seed.py     # Reference data + demo trade seeder
├── consumer/               # Kafka consumer + FIXML parser + auto-action trigger
├── ui/                     # React-Admin frontend
│   └── src/
│       ├── pages/          # AutoActionRules, AutoActionRuleEditor, Dashboard
│       ├── resources/      # Trade blotter, ref data views
│       └── components/     # AppMenu, CustomAppBar, WhatIfPanel
├── specs/                  # Feature specifications (SpecKit format)
│   ├── 001-options-trade-booking-system/
│   └── 002-auto-action-rules/
├── docker-compose.yml
└── PRD.md
```
