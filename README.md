# US Listed Options Trade Booking System

A demo of **spec-driven, AI-accelerated development** — a fully working fintech system built end-to-end without hand-written code, using GitHub Copilot (Claude Sonnet) as the primary implementer.

---

## What It Does

Ingests FIXML trade capture reports from Kafka, validates them against reference data, persists trades to PostgreSQL, and provides an operations UI for trade management with an automated rule-based booking engine.

```mermaid
graph LR
    FIXML["FIXML\nTrade Reports"] -->|produce| KAFKA["Kafka"]
    KAFKA -->|consume| CONSUMER["Consumer\nParse · Validate"]
    CONSUMER --> DB[("PostgreSQL")]
    CONSUMER --> RULES["Rules Engine\nsimpleeval"]
    RULES --> DB
    API["FastAPI"] <--> DB
    API --> RULES
    UI["React-Admin UI"] <-->|REST + WebSocket| API
```

## Tech Stack

| Layer | Technology |
|---|---|
| Message Broker | Apache Kafka (KRaft) |
| Consumer | Python 3.12, confluent-kafka |
| API | FastAPI, SQLAlchemy (async), Alembic |
| Rules Engine | simpleeval (safe Python AST evaluation) |
| Database | PostgreSQL 16 |
| UI | React 18, React-Admin, Monaco Editor |
| Infrastructure | Docker Compose |

---

## Running the Demo

**Prerequisites**: Docker Engine + Compose plugin

```bash
docker compose up --build -d
docker compose run --rm api python scripts/seed.py
```

| Service | URL |
|---|---|
| Operations UI | http://localhost:3000 |
| API Docs | http://localhost:3001/docs |

---

## How It Was Built

Each feature follows the same pipeline using **SpecKit** VS Code agent prompts:

```
PRD → spec.md → plan.md → tasks.md → AI implementation
```

No implementation begins without a completed spec. See `specs/` for all design artifacts.
