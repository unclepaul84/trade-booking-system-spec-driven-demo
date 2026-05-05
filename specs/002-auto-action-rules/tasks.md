# Tasks: Auto-Action Rules Engine

**Input**: Design documents from `specs/002-auto-action-rules/`
**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, contracts/rest-api.md ✅, quickstart.md ✅

**Total tasks**: 36
**User stories**: US1 (7 tasks), US2 (4 tasks), US3 (3 tasks), US4 (5 tasks), US5 (4 tasks)
**Parallel opportunities**: 19 tasks marked [P]

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add new dependencies required by the rules engine to existing service manifests

- [X] T001 Add `simpleeval>=1.0.0` and `defusedxml>=0.7.1` to `api/requirements.txt`
- [X] T002 Add `@monaco-editor/react@^4.6.0` to `ui/package.json` and rebuild `ui/node_modules`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: DB schema, ORM models, Pydantic schemas, and the core service logic that ALL user stories depend on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Create Alembic migration for `auto_action_rules` table (id, name UNIQUE, description, expression, action CHECK, rejection_reason, is_active, priority, created_at, updated_at; index on `is_active, priority, created_at`) in `api/alembic/versions/009_create_auto_action_rules.py`
- [X] T004 Create Alembic migration for `auto_action_audit_log` table (id, rule_id FK SET NULL, rule_name snapshot, trade_id FK, action_taken, evaluated_context JSONB, rejection_reason, fired_at; indexes on trade_id and rule_id) in `api/alembic/versions/010_create_auto_action_audit_log.py`
- [X] T005 [P] Create SQLAlchemy ORM models `AutoActionRule` and `AutoActionAuditLog` in `api/models/auto_action_rule.py`; register in `api/models/__init__.py`
- [X] T006 [P] Create Pydantic schemas `AutoActionRuleCreate`, `AutoActionRuleUpdate`, `AutoActionRuleRead`, `ExpressionValidateRequest`, `ExpressionValidateResponse`, `WhatIfTradesResponse`, `WhatIfFIXMLResponse`, `AuditLogEntryRead` in `api/schemas/auto_action_rule.py`
- [X] T007 Implement `ALLOWED_NAMES` constant, `validate_expression(expression: str) -> list[str]`, and `evaluate_rule(expression: str, context: dict) -> bool` in `api/services/auto_action_service.py` using `simpleeval.EvalWithCompoundTypes`; AST-walk to reject non-whitelisted names
- [X] T008 [P] Implement `build_trade_context(trade: Trade) -> dict` in `api/services/auto_action_service.py` deriving all 11 context fields (side, quantity, price, exchange_mic, account_ref, occ_symbol, underlying, option_type, strike, expiration, trade_date); handle None occ_symbol gracefully
- [X] T009 [P] Implement `build_context_from_fixml(fixml_xml: str) -> dict` in `api/services/auto_action_service.py` using `defusedxml.ElementTree`; reuse existing parser field-mapping logic; raise descriptive error on malformed XML
- [X] T010 Implement CRUD router with `GET /api/auto-action-rules`, `POST /api/auto-action-rules` (validate expression + unique name check), `GET /api/auto-action-rules/{id}`, `PUT /api/auto-action-rules/{id}` (re-validate expression + unique name check), `DELETE /api/auto-action-rules/{id}` (204) in `api/routers/auto_action_rules.py`
- [X] T011 Register `auto_action_rules` router on prefix `/api` in `api/main.py`

**Checkpoint**: Migrations run, ORM models importable, CRUD endpoints return correct responses, service functions importable — user story implementation can now begin

---

## Phase 3: User Story 1 — Rule Authoring and Expression Validation (Priority: P1) 🎯 MVP

**Goal**: Operations users can write a boolean expression in a Monaco editor, get instant inline validation feedback, conditionally enter a rejection reason when action is "reject", and save a named rule that appears in the list.

**Independent Test**: Create a rule with expression `side == "Buy" and underlying == "AAPL" and quantity > 50`, action `book`, submit — rule appears in list marked active. Enter `qty > 10` — validation error shown. Select action `reject` without filling rejection reason — save blocked with inline error.

### Implementation for User Story 1

- [X] T012 [P] [US1] Implement `POST /api/auto-action-rules/validate` endpoint (body: `{expression}`, response: `{valid, errors[]}`) in `api/routers/auto_action_rules.py`
- [X] T013 [US1] Create `AutoActionRuleEditor.tsx` page scaffold with React-Admin `Create`/`Edit` form containing: name TextInput, description TextInput, action SelectInput (`book`/`reject`), conditional rejection_reason TextInput (required+maxLength 500 when action=reject), priority NumberInput, is_active BooleanInput in `ui/src/pages/AutoActionRuleEditor.tsx`
- [X] T014 [P] [US1] Replace the expression field with a controlled `@monaco-editor/react` `Editor` component (`defaultLanguage="python"`, height 200px, `value`/`onChange` synced to React-Admin form state) in `ui/src/pages/AutoActionRuleEditor.tsx`
- [X] T015 [US1] Add "Validate" button below the Monaco editor that calls `POST /api/auto-action-rules/validate`, shows a green success chip on valid, or renders an inline list of error strings in red on invalid in `ui/src/pages/AutoActionRuleEditor.tsx`
- [X] T016 [P] [US1] Add a collapsible field-reference sidebar panel listing all 11 evaluation context variables with their types and example values (side: str, quantity: int, price: float, exchange_mic: str, account_ref: str, occ_symbol: str, underlying: str, option_type: str, strike: float, expiration: date, trade_date: date) in `ui/src/pages/AutoActionRuleEditor.tsx`
- [X] T017 [US1] Write unit tests for `validate_expression()` covering: valid expression, unknown variable with did-you-mean suggestion, syntax error with position, empty string, expression exceeding allowed variable set in `api/tests/test_auto_action_service.py`

**Checkpoint**: User can create a rule with Monaco editor, get inline validation feedback, and see the saved rule in the list. US1 is fully testable independently.

---

## Phase 4: User Story 5 — Rule Management (Priority: P1)

**Goal**: Operations users can see all rules in a list with action badge, toggle active/inactive without deleting, reorder by priority, and permanently delete rules.

**Independent Test**: Create two rules. Deactivate one — active badge updates in list. Reactivate it. Edit priority of rule A to be lower than rule B — rule A now shows first. Delete rule B — it disappears from the list.

### Implementation for User Story 5

- [X] T018 [P] [US5] Create `AutoActionRules.tsx` list page using React-Admin `List`+`Datagrid` showing: name, action with color chip (blue=Book, red=Reject), is_active toggle field, priority NumberField, created_at DateField; add Edit and Delete row actions in `ui/src/pages/AutoActionRules.tsx`
- [X] T019 [US5] Add quick-toggle for `is_active` in the rules list (BooleanField with `onClick` calling `PUT /api/auto-action-rules/{id}` with `{is_active: !current}`) without navigating to the editor in `ui/src/pages/AutoActionRules.tsx`
- [X] T020 [P] [US5] Add Delete confirmation dialog using React-Admin `DeleteWithConfirmButton` in `ui/src/pages/AutoActionRules.tsx`
- [X] T021 [US5] Wire priority as an editable `NumberInput` in `AutoActionRuleEditor.tsx` (already scaffolded in T013); verify that saving a lower priority number causes the rule to sort earlier in the list in `ui/src/pages/AutoActionRuleEditor.tsx`

**Checkpoint**: Full rule lifecycle works — create, view list with badges, toggle active, edit priority, delete. US1 and US5 both independently testable.

---

## Phase 5: User Story 2 — What-If Testing Against Existing Trades (Priority: P2)

**Goal**: Before activating a rule, users can run a read-only simulation against the last 50 PENDING_BOOKING trades and see a table of matches and non-matches with the evaluated field values. No trade status is changed.

**Independent Test**: With any saved rule and at least one PENDING_BOOKING trade, open the What-If panel, click "Run What-If" on Existing Trades tab — results table appears showing matched/not-matched per trade with context fields. Verify trade statuses are unchanged after the run.

### Implementation for User Story 2

- [X] T022 [P] [US2] Implement `POST /api/auto-action-rules/{id}/what-if/trades` endpoint: fetch up to `limit` (default 50, max 200) most-recent PENDING_BOOKING trades, evaluate expression against each using `evaluate_rule`, return `WhatIfTradesResponse` (rule_id, rule_name, action, total_evaluated, matched, results[]) — no DB writes in `api/routers/auto_action_rules.py`
- [X] T023 [US2] Create `WhatIfPanel.tsx` component with two-tab layout (`MUI Tabs` or React-Admin `TabbedShowLayout`): "Existing Trades" tab and "FIXML Message" tab; accept `ruleId` prop in `ui/src/components/WhatIfPanel.tsx`
- [X] T024 [US2] Implement Existing Trades tab: "Run What-If" button that calls `POST /api/auto-action-rules/{ruleId}/what-if/trades`; render results in a table with columns: trade_id (truncated UUID), matched (green ✓ / grey –), side, quantity, underlying, option_type, strike; show matched count summary in `ui/src/components/WhatIfPanel.tsx`
- [X] T025 [US2] Integrate `WhatIfPanel` below the expression editor in `AutoActionRuleEditor.tsx` (render only when editing an existing rule, i.e., `ruleId` is available) in `ui/src/pages/AutoActionRuleEditor.tsx`

**Checkpoint**: What-if against existing trades works end-to-end. US2 independently testable without US3 or US4.

---

## Phase 6: User Story 3 — What-If Testing Against a FIXML Message (Priority: P2)

**Goal**: Users can paste raw FIXML XML into the FIXML tab and see the parsed context fields plus a match/no-match result for the rule. No trade is created.

**Independent Test**: Paste valid FIXML for a buy trade into the FIXML tab of any saved rule's editor, click "Run What-If" — context fields display (side, quantity, underlying, etc.) and matched result shown. Paste malformed XML — parse error message shown, no crash.

### Implementation for User Story 3

- [X] T026 [P] [US3] Implement `POST /api/auto-action-rules/{id}/what-if/fixml` endpoint: parse body `{fixml_xml}` with `build_context_from_fixml()`, evaluate expression, return `WhatIfFIXMLResponse` (rule_id, rule_name, action, matched, context); return 400 on parse error in `api/routers/auto_action_rules.py`
- [X] T027 [US3] Implement FIXML Message tab in `WhatIfPanel.tsx`: multi-line textarea for FIXML input, "Run What-If" button calling `POST /api/auto-action-rules/{ruleId}/what-if/fixml`, display parsed context as a key-value table and matched result chip, show parse error inline on 400 response in `ui/src/components/WhatIfPanel.tsx`
- [X] T028 [US3] Write unit tests for `build_context_from_fixml()` covering: valid two-sided FIXML (all fields extracted), malformed XML (ParseError raised), FIXML missing optional fields (None defaults set) in `api/tests/test_auto_action_fixml.py`

**Checkpoint**: Both what-if modes (trades + FIXML) work. US2 and US3 independently testable.

---

## Phase 7: User Story 4 — Automated Trade Action on Arrival (Priority: P3)

**Goal**: When any trade enters PENDING_BOOKING (via Kafka consumer or API revalidation), all active rules are evaluated in priority order; the first matching rule automatically books or rejects the trade; a persistent audit log entry is written; bad rules are silently skipped; evaluation aborts after 2 seconds.

**Independent Test**: With one active reject rule (priority 5) and one active book rule (priority 10), produce a FIXML trade matching only the reject rule — trade appears as REJECTED with the rule's rejection_reason. Produce a trade matching neither rule — trade stays PENDING_BOOKING. Check audit-log endpoint for the firing record.

### Implementation for User Story 4

- [X] T029 [US4] Implement `write_audit_log(rule, trade_id, action_taken, context, db)` helper in `api/services/auto_action_service.py` that inserts one `AutoActionAuditLog` row with rule_id, rule_name snapshot, trade_id, action_taken, evaluated_context JSONB, rejection_reason snapshot, fired_at
- [X] T030 [US4] Implement `maybe_auto_action(trade: Trade, db: AsyncSession) -> None` in `api/services/auto_action_service.py`: query active rules ordered by `(priority ASC, created_at ASC)`, build context, iterate with `asyncio.wait_for(2s)` timeout, call `book_trade`/`reject_trade` on first match, call `write_audit_log`, silently continue on per-rule exceptions; log timeout to logger.warning
- [X] T031 [P] [US4] Implement `GET /api/auto-action-rules/audit-log` endpoint with optional `trade_id` and `rule_id` query filters, `limit` (default 100, max 500), ordered by `fired_at DESC`, returning `list[AuditLogEntryRead]` in `api/routers/auto_action_rules.py`
- [X] T032 [US4] Call `await maybe_auto_action(trade, db)` in `api/services/trade_service.py` inside `revalidate_trade()` immediately after `obj.status` is set to `"PENDING_BOOKING"` (before commit)
- [X] T033 [US4] Implement synchronous `maybe_auto_action_sync(trade_id, session)` wrapper in `api/services/auto_action_service.py` (calls evaluate+act using the sync SQLAlchemy session); call it from `consumer/main.py` in `process_message()` after the trade is committed with `status == "PENDING_BOOKING"`

**Checkpoint**: Incoming trades are auto-booked or auto-rejected by matching rules. Audit log entries are written. Timeout and error handling work. US4 independently testable.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: UI navigation, trade detail audit entries, and end-to-end smoke test

- [X] T034 [P] Add `AutoActionRules` list resource to `ui/src/App.tsx`: register route `/auto-action-rules` pointing to `AutoActionRules` and `AutoActionRuleEditor`; add "Auto-Action Rules" item to the sidebar menu with a relevant icon (e.g., `RuleIcon`) in `ui/src/App.tsx`
- [X] T035 [P] Add an "Auto-Action History" expandable section to the trade detail page (`TradeShow.tsx`) that calls `GET /api/auto-action-rules/audit-log?trade_id={id}` and renders a compact list of audit entries (fired_at, rule_name, action taken) for that trade in `ui/src/resources/trades/TradeShow.tsx`
- [X] T036 Rebuild Docker images (`docker compose up --build -d`) and run end-to-end smoke test per `specs/002-auto-action-rules/quickstart.md`: create book rule, create reject rule, validate expressions, run what-if (trades + FIXML), produce matching FIXML message, verify auto-action fires and audit log entry written

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies — start immediately; T001 and T002 can run in parallel
- **Phase 2 (Foundational)**: Depends on Phase 1 — BLOCKS all user story phases
  - T003 and T004 are sequential (migration order matters)
  - T005, T006, T008, T009 can run in parallel after T003 completes
  - T007 depends on T005 (needs ORM models imported)
  - T010 depends on T005, T006, T007, T008, T009
  - T011 depends on T010
- **Phase 3 (US1)**: Depends on Phase 2 complete
- **Phase 4 (US5)**: Depends on Phase 2 complete — can run in parallel with Phase 3
- **Phase 5 (US2)**: Depends on Phase 2 complete — can run in parallel with Phases 3 and 4
- **Phase 6 (US3)**: Depends on Phase 2 complete — can run in parallel with Phases 3, 4, and 5
- **Phase 7 (US4)**: Depends on Phase 2 complete — benefits from Phases 3–6 being done but independently testable
- **Final Phase**: Depends on all desired phases complete

### User Story Dependencies

| Story | Priority | Depends On | Can Parallelize With |
|---|---|---|---|
| US1 (Rule Authoring) | P1 | Phase 2 | US5, US2, US3 |
| US5 (Rule Management) | P1 | Phase 2 | US1, US2, US3 |
| US2 (What-If Trades) | P2 | Phase 2 | US1, US5, US3 |
| US3 (What-If FIXML) | P2 | Phase 2 | US1, US5, US2 |
| US4 (Auto-Action) | P3 | Phase 2 | US1, US5 (recommended to complete first) |

### Within Each Phase

- Backend endpoint before corresponding UI tasks
- Models before services before routers
- Core implementation (evaluate_rule, build_trade_context) before integration (maybe_auto_action)

---

## Parallel Execution Examples

### Example: Two-Developer Sprint on Phase 2

```
Dev A: T003 → T004 → T007 → T010 → T011
Dev B:         T005 + T006 + T008 + T009 (all parallel after T003)
```

### Example: Full-Team Sprint on US1 + US5 (both P1)

```
Dev A (backend): T012 (validate endpoint) — parallel with Dev B
Dev B (UI/US1):  T013 → T014 → T015 → T016 → T017
Dev C (UI/US5):  T018 → T019 → T020 → T021
```

### Example: US2 + US3 in Parallel (both P2)

```
Dev A: T022 (what-if/trades endpoint) → T023 (WhatIfPanel scaffold) → T024 (Existing Trades tab) → T025 (integrate)
Dev B: T026 (what-if/fixml endpoint) → T027 (FIXML tab) → T028 (unit tests)
```

---

## Implementation Strategy

### MVP Scope (minimum to deliver P1 value)

Complete **Phases 1–3** plus **Phase 4** (US1 + US5):

1. Rules can be created, listed, edited, toggled, and deleted
2. Expression authoring works with Monaco editor and inline validation
3. Action badge distinguishes Book from Reject rules
4. Conditional rejection_reason field enforced for reject rules

**This alone delivers FR-001 through FR-005, FR-011–FR-014, FR-017, FR-020** and all P1 user story acceptance criteria — without any trade automation running.

### Incremental Delivery

| Increment | Phases | Stories Delivered | FRs Covered |
|---|---|---|---|
| 1 (MVP) | 1–4 | US1, US5 | FR-001–005, FR-011–014, FR-017, FR-020 |
| 2 | + Phase 5 | + US2 | + FR-006 |
| 3 | + Phase 6 | + US3 | + FR-007, FR-015 |
| 4 (Full) | + Phase 7 + Final | + US4, audit log | + FR-008–010, FR-016, FR-018–019 |
