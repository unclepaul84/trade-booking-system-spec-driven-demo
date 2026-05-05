# Implementation Plan: Auto-Action Rules Engine

**Branch**: `002-auto-action-rules` | **Date**: 2026-05-05 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `specs/002-auto-action-rules/spec.md`

## Summary

A rules engine that lets operations users define prioritized boolean expressions to automatically book or reject trades entering `PENDING_BOOKING` status. Implemented as new tables (`auto_action_rules`, `auto_action_audit_log`), a `auto_action_service.py` using `simpleeval` for safe expression evaluation, a FastAPI router at `/api/auto-action-rules`, and a React-Admin UI with Monaco editor and what-if testing panel. Integrated into both the Kafka consumer path and the API re-validation path.

## Technical Context

**Language/Version**: Python 3.12 (backend), TypeScript + React 18 (UI)
**Primary Dependencies**: FastAPI, SQLAlchemy 2.x, Alembic, simpleeval>=1.0.0, defusedxml>=0.7.1, @monaco-editor/react@^4.6.0
**Storage**: PostgreSQL 16 — two new tables: `auto_action_rules`, `auto_action_audit_log`
**Testing**: pytest (unit tests for expression evaluation, context building, FIXML parsing)
**Target Platform**: Linux server (Docker container — existing `api` and `consumer` services)
**Project Type**: Web service extension (adds to existing FastAPI + React-Admin application)
**Performance Goals**: Rule evaluation < 2s per trade; what-if against 50 trades < 5s; expression validation < 1s
**Constraints**: Rule evaluation errors MUST NOT interrupt the booking pipeline; no new Docker service
**Scale/Scope**: Demo scope — YAGNI applies; no pagination on rules list (rules count expected to be small)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Assessment |
|---|---|---|
| I. Containerization-First | ✅ PASS | All new code in existing `api/` and `consumer/` Docker services; no new container needed |
| II. Spec-Driven | ✅ PASS | PRD → spec → plan → tasks sequence followed |
| III. Validation at Boundaries | ✅ PASS | Expressions validated at API before save; user-supplied FIXML parsed with defusedxml (XXE-safe) |
| IV. Separation of Concerns | ✅ PASS | Business logic in `api/services/auto_action_service.py`; consumer imports shared Python module (no cross-HTTP call); UI calls API only |
| V. Simplicity | ✅ PASS | Unified `auto_action_rules` table (not split book/reject); simpleeval prevents DSL complexity; no extra layers |

**Post-Design Re-check**: ✅ All principles hold after Phase 1 design. No violations.

## Project Structure

### Documentation (this feature)

```text
specs/002-auto-action-rules/
├── plan.md              # This file
├── research.md          # Phase 0 — technology decisions
├── data-model.md        # Phase 1 — table schemas and evaluation context
├── quickstart.md        # Phase 1 — how to run and test
├── contracts/
│   └── rest-api.md      # Phase 1 — full REST API contract
└── tasks.md             # Phase 2 — created by /speckit.tasks (not yet)
```

### Source Code Changes

```text
api/
├── alembic/versions/
│   ├── 009_create_auto_action_rules.py       # NEW migration
│   └── 010_create_auto_action_audit_log.py   # NEW migration
├── models/
│   └── auto_action_rule.py                   # NEW — ORM models for both tables
├── schemas/
│   └── auto_action_rule.py                   # NEW — Pydantic request/response schemas
├── services/
│   └── auto_action_service.py                # NEW — evaluate_rule, build_trade_context,
│                                             #        build_context_from_fixml, maybe_auto_action
├── routers/
│   └── auto_action_rules.py                  # NEW — CRUD + validate + what-if + audit-log
├── main.py                                   # MODIFY — register new router
├── services/
│   └── trade_service.py                      # MODIFY — call maybe_auto_action after revalidate
└── requirements.txt                          # MODIFY — add simpleeval, defusedxml

consumer/
└── main.py                                   # MODIFY — call maybe_auto_action_sync after
                                              #          trade status becomes PENDING_BOOKING

ui/src/
├── pages/
│   ├── AutoActionRules.tsx                   # NEW — rules list page
│   └── AutoActionRuleEditor.tsx              # NEW — rule create/edit with Monaco + what-if
├── components/
│   └── WhatIfPanel.tsx                       # NEW — two-tab what-if testing panel
├── App.tsx                                   # MODIFY — add route + menu item
└── (package.json)                            # MODIFY — add @monaco-editor/react
```

**Structure Decision**: Option 2 (existing web application layout — `api/` backend + `ui/` frontend). No new top-level directories created.

## Complexity Tracking

No constitution violations. No entry required.