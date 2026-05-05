# Research: Auto-Action Rules Engine

**Branch**: `002-auto-action-rules` | **Phase**: 0 | **Date**: 2026-05-05

No architecture unknowns remain — the PRD and constitution fully specify all technology choices.
This document records the decision rationale and version pinning for implementation.

---

## Decision 1: Expression Evaluation Library

**Decision**: Use `simpleeval` (Python)

**Rationale**: Parses Python-subset AST, restricts to safe operations (comparisons, boolean
logic, string/list membership, arithmetic). No `import`, `exec`, or attribute traversal.
The `EvalWithCompoundTypes` class supports `in` expressions natively (e.g.,
`side in ["Buy", "Buy to Open"]`).

**Version**: `simpleeval>=1.0.0` (latest stable at planning time)

**Alternatives considered**:
- Raw `eval()` — prohibited (arbitrary code execution)
- `rule-engine` — heavier dependency, less Pythonic syntax for ops users
- `pyparsing` custom DSL — unnecessary complexity given simpleeval already covers the domain
- JSONLogic — not code-like enough; operations users expect Python-like expressions

**Integration note**: Use `EvalWithCompoundTypes` (not the base `SimpleEval`) to support
list literals and `in` expression correctly. Validate via AST walk before any evaluation to
whitelist only allowed variable names.

---

## Decision 2: FIXML Parsing (What-If Endpoint)

**Decision**: Use `defusedxml` for the what-if FIXML parsing endpoint

**Rationale**: The constitution lists `lxml` or `xml.etree.ElementTree` for the consumer;
the what-if endpoint receives user-supplied XML from the UI, making it a higher-risk attack
surface for XXE. `defusedxml` wraps the standard library parser with XXE/billion-laughs
defenses and requires no C extensions.

The existing consumer's `parser.py` already uses `xml.etree.ElementTree` for trusted Kafka
messages — this is acceptable per the constitution. Only the new user-facing what-if endpoint
needs `defusedxml`.

**Version**: `defusedxml>=0.7.1`

**Alternatives considered**:
- `lxml` — constitution-listed but heavier; C extension adds complexity in Alpine containers
- `xml.etree.ElementTree` — insufficient for user-facing input (XXE-vulnerable)

---

## Decision 3: Monaco Editor (UI)

**Decision**: Use `@monaco-editor/react` v4.x for the expression editor

**Rationale**: React 18 compatible. Provides syntax highlighting, bracket matching, and
inline error decoration via Monaco's `editor.setModelMarkers()` API. Already the PRD's
specified choice. No bundler plugin required — Vite handles the worker files with the
`monaco-editor` vite plugin or by copying workers to public/.

**Version**: `@monaco-editor/react@^4.6.0`

**Best practice**: Configure Monaco with `defaultLanguage="python"` for optimal keyword
highlighting. Use controlled mode (`value` + `onChange`) rather than uncontrolled to
keep expression state in React.

**Alternatives considered**:
- CodeMirror 6 — equally capable, but @monaco-editor/react is specified in the PRD
- Plain `<textarea>` — insufficient UX for expression authoring

---

## Decision 4: Audit Log Storage

**Decision**: New table `auto_action_audit_log` in PostgreSQL (migration 010)

**Rationale**: Immutable append-only table. Stores rule_id, trade_id, action taken,
evaluated context snapshot (JSONB), and timestamp. Query via new GET endpoint and surfaced
in the UI on the trade detail page.

**Alternatives considered**:
- Application log only — not queryable; insufficient for audit purposes
- Storing matched rule name on the trade record only — loses context snapshot; spec requires
  full audit trail (FR-016)

---

## Decision 5: Consumer Integration Pattern

**Decision**: Consumer calls `auto_action_service` directly (synchronous sync session)

**Rationale**: The consumer already uses a synchronous SQLAlchemy session (see `consumer/main.py`
and `consumer/database.py`). The `auto_action_service.py` will be placed in `api/services/`
but its core functions (`evaluate_rule`, `build_trade_context`) are pure Python and work
with any session type. A thin sync wrapper in the consumer will call evaluate + act in the
same DB session used to store the trade.

The consumer **cannot** call the FastAPI HTTP API (cross-layer shortcut prohibited by IV.
Separation of Concerns). Shared logic via importable Python module is the correct pattern.

**Alternative rejected**: Consumer calling REST API — violates constitution principle IV.

---

## Summary: No NEEDS CLARIFICATION Items

All technology choices are resolved. Implementation can proceed directly to Phase 1 design.
