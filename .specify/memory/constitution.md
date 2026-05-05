<!--
SYNC IMPACT REPORT
==================
Version change: 1.0.0 → 1.1.0 (new principle added)
Added sections: Principle VI — React-Admin UI Design Conformance
Removed sections: N/A
Modified principles: None
Templates requiring updates:
  ✅ plan-template.md — No changes required; UI tasks now implicitly governed by P.VI
  ✅ spec-template.md — No changes required; acceptance criteria should reference P.VI
  ✅ tasks-template.md — No changes required; UI task category covers React-Admin conformance
Follow-up TODOs: None
-->

# US Listed Options Trade Booking System Constitution

## Core Principles

### I. Containerization-First

Every service — backend API, Kafka consumer, database, message broker, and UI — MUST be runnable
via a single `docker compose up` with no manual installation steps on the host beyond Docker Desktop.

- All services are defined in `docker-compose.yml` at the repository root.
- No feature is considered complete until it runs correctly inside its Docker container.
- Environment-specific configuration MUST be injected via environment variables; no hardcoded
  host addresses, ports, or credentials in application code.
- Local development MAY use `docker compose up --build`; hot-reload is acceptable for the UI
  service only.

### II. Spec-Driven Development

No code is written without a corresponding specification. The sequence is always:
**PRD → spec → plan → tasks → implementation**.

- Feature work MUST begin from a spec in `/specs/[###-feature-name]/spec.md`.
- Implementation MUST NOT outrun the spec; if a new requirement is discovered during
  implementation, update the spec first.
- The PRD (`PRD.md` at the repository root) is the authoritative source of truth for
  product requirements; the spec translates PRD sections into implementable user stories.

### III. Validation at Boundaries

All data entering the system MUST be validated at the point of entry before any processing occurs.

- Inbound Kafka FIXML messages MUST be validated for XML well-formedness before field extraction.
- Extracted trade fields MUST be validated against reference data and accounts before the trade
  record is persisted with a non-error status.
- REST API endpoints MUST validate request payloads and return structured error responses
  (HTTP 4xx with JSON error detail) for invalid input.
- Validation MUST be implemented as a discrete, independently testable layer — not mixed
  into persistence or business logic.

### IV. Separation of Concerns

The codebase MUST maintain a clean separation between its four runtime layers:

- **Kafka Consumer** (`consumer/`): message ingestion, FIXML parsing, raw storage, and
  dispatching to the validation layer. It has no direct UI dependency.
- **Backend API** (`api/`): RESTful HTTP interface and WebSocket push. It has no direct Kafka
  dependency; it reads/writes only to the database.
- **Database** (PostgreSQL): the single source of truth. No service-to-service direct calls;
  all shared state flows through the database.
- **Frontend UI** (`ui/`): React-Admin SPA. It interacts exclusively with the Backend API via
  HTTP/WebSocket; it has no direct database or Kafka access.

Cross-layer shortcuts (e.g., the consumer calling the API, or the UI calling the database) are
PROHIBITED without an approved amendment.

### V. Simplicity (Demo Scope)

This is a demonstration system. YAGNI (You Aren't Gonna Need It) applies strictly.

- Implement only what is listed in the PRD. Do not anticipate future requirements.
- Prefer straightforward, readable Python over clever abstractions.
- A working demo with obvious code is worth more than an elegant system that is hard to follow.
- Performance optimizations are out of scope; correctness and clarity take precedence.

### VI. React-Admin UI Design Conformance

All frontend UI MUST follow React-Admin design patterns and the underlying Material UI (MUI)
component library. This ensures visual consistency and avoids maintaining a parallel design system.

- All new pages and components MUST use React-Admin primitives (`List`, `Datagrid`, `Show`,
  `Edit`, `Create`, `TopToolbar`, `Button`, etc.) where a matching primitive exists.
- When React-Admin primitives are insufficient, use MUI components (`Box`, `Paper`, `Table`,
  `Chip`, `Dialog`, `TextField`, `Select`, `Switch`, `IconButton`, `Tooltip`, etc.) directly.
- Icons MUST come from `@mui/icons-material`. Emoji or custom SVG icons are PROHIBITED in
  toolbar buttons, menu items, and action controls.
- Inline `style={{}}` props and custom CSS are PROHIBITED when an equivalent MUI `sx` prop,
  MUI component, or React-Admin styling hook achieves the same result.
- Navigation items added to the application shell (AppBar, sidebar menu, settings dropdown)
  MUST use React-Admin or MUI layout components (`Menu.Item`, `AppBar`, MUI `Menu`/`MenuItem`).
- Custom styling using raw HTML elements (`<button>`, `<table>`, `<div>` for layout) is
  PROHIBITED in new UI code. Existing violations MUST be migrated before the affected
  feature spec is considered complete.

## Technology Stack

This stack is fixed for the lifetime of this demo. Amendments require a Major version bump.

| Layer | Technology | Notes |
|---|---|---|
| **Backend API** | Python 3.12, FastAPI | Async ASGI; Uvicorn as server |
| **Kafka Consumer** | Python 3.12, confluent-kafka-python | Single consumer group; runs as a separate process |
| **FIXML Parsing** | Python `lxml` or `xml.etree.ElementTree` | Standard library preferred for simplicity |
| **Database ORM** | SQLAlchemy 2.x + Alembic | Async sessions; Alembic for migrations |
| **Database** | PostgreSQL 16 (Alpine) | Via Docker Compose |
| **Message Broker** | Apache Kafka (Confluent cp-kafka 7.6) + ZooKeeper | Via Docker Compose |
| **Frontend UI** | React 18 + React-Admin 5.x | TypeScript; Vite build |
| **Real-time Push** | Python `websockets` (backend) + React-Admin's built-in `<Realtime>` or native WebSocket | Pushed on new trade/message events |
| **Containerization** | Docker + Docker Compose v2 | All services containerized |
| **Seed Script** | Python script (`scripts/seed.py`) | Populates ref data and produces sample FIXML to Kafka |

**Language versions MUST match what is declared in each service's `Dockerfile`.**

No additional runtime languages (Node.js for backend, Java, Go, etc.) are permitted without
a constitution amendment.

## Development Workflow

- **Project layout**:
  ```
  api/          # FastAPI backend
  consumer/     # Kafka consumer process
  ui/           # React-Admin frontend
  scripts/      # Seed and utility scripts
  docker-compose.yml
  PRD.md
  specs/        # Feature specifications (created by /speckit.specify)
  ```
- **Database migrations**: MUST use Alembic. Schema changes require a new migration script;
  direct DDL against the database is prohibited.
- **Environment variables**: defined in `.env.example`; never committed with real secrets.
- **Branching**: feature branches named `###-short-description` (e.g., `001-kafka-consumer`).
  `main` is always in a working, `docker compose up`-runnable state.
- **Testing** (demo-appropriate scope): unit tests for validation logic and FIXML parsing are
  REQUIRED. Integration/end-to-end tests are OPTIONAL but encouraged for the Kafka→DB pipeline.
  Use `pytest` for all Python tests.

## Governance

- This constitution supersedes any conflicting convention in individual service READMEs or code
  comments.
- Amendments MUST be proposed as a PR with a description of why the change is needed and what
  impact it has on existing code.
- Version bumping rules:
  - **MAJOR**: removal or redefinition of a principle, or a mandatory stack change.
  - **MINOR**: new principle, new mandatory technology, or new required section.
  - **PATCH**: wording clarification, typo fix, non-semantic refinement.
- All implementation PRs MUST include a one-line "Constitution Check" comment confirming
  no principles are violated.

**Version**: 1.1.0 | **Ratified**: 2026-05-04 | **Last Amended**: 2026-05-05
