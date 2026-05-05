# Feature Specification: Auto-Action Rules Engine

**Feature Branch**: `002-auto-action-rules`
**Created**: 2026-05-05
**Status**: Draft
**Input**: User description: "Create a rules engine allowing operations users to define boolean conditions to automatically book or reject trades, with a UI for authoring, validating, and what-if testing rules"

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Rule Authoring and Expression Validation (Priority: P1)

An operations user wants to define a new auto-action rule that automatically books all Buy trades in a specific underlying with a quantity above a threshold. They open the rule editor, enter a name, select "book" as the action, type in a boolean expression using trade fields, and immediately get feedback that the expression is valid before saving.

**Why this priority**: This is the foundation of the feature. Without the ability to author and validate rules, no automation is possible. Delivering this alone provides immediate value by letting users create and manage rules — even before automation runs.

**Independent Test**: Create a rule with expression `side == "Buy" and underlying == "AAPL" and quantity > 50`, set action to "book", and save. The rule should appear in the rules list marked active. Can be fully tested through the UI rule editor without running any trade automation.

**Acceptance Scenarios**:

1. **Given** the user is on the rule editor page, **When** they type a valid expression into the expression field and click "Validate", **Then** the system shows a success indicator with no errors.
2. **Given** the user types an expression with an unknown field (e.g., `qty > 10`), **When** validation runs, **Then** the system shows an inline error: `Unknown variable 'qty' — did you mean 'quantity'?`.
3. **Given** the user types a syntactically broken expression (e.g., `side ==`), **When** validation runs, **Then** the system shows a syntax error message identifying the problem location.
4. **Given** the user selects "reject" as the action, **When** they try to save without a rejection reason, **Then** the system prevents saving and highlights the required field.
5. **Given** the user fills all required fields correctly, **When** they save, **Then** the rule appears in the rules list with correct action badge (Book or Reject) and is marked active.

---

### User Story 2 — What-If Testing Against Existing Trades (Priority: P2)

Before activating a new rule, an operations user wants to see which of the last 50 `PENDING_BOOKING` trades would have been matched by the expression — without actually booking or rejecting any of them. They open the what-if panel on a rule editor, switch to the "Existing Trades" tab, and see a table of matches and non-matches with the evaluated field values for each trade.

**Why this priority**: Gives users confidence before going live. Activating a poorly-written rule could mis-book or incorrectly reject real trades, so testing is critical to safe adoption.

**Independent Test**: With at least one saved rule, open its editor and run what-if against existing trades. A results table showing matched/non-matched trades with their context is returned. No trade statuses change.

**Acceptance Scenarios**:

1. **Given** a saved rule exists and PENDING_BOOKING trades exist, **When** the user clicks "Run What-If" on the Existing Trades tab, **Then** the system returns a table listing up to 50 trades, each flagged as matched or not-matched, with the evaluated context shown.
2. **Given** no PENDING_BOOKING trades exist, **When** the user runs what-if, **Then** the system shows a message indicating there are no trades to evaluate.
3. **Given** a what-if run completes, **When** the user reviews results, **Then** no trade status is changed — this is a read-only simulation.

---

### User Story 3 — What-If Testing Against a FIXML Message (Priority: P2)

An operations user has received a sample FIXML message and wants to know whether a given rule would fire for it. They paste the raw FIXML into the what-if panel's FIXML tab and the system parses it, displays the extracted trade context fields, and shows whether the rule expression matched.

**Why this priority**: Same importance as P2 (existing trades) — allows pre-production validation against real message formats before the system goes live.

**Independent Test**: Paste a valid FIXML string into the FIXML tab of the what-if panel for any saved rule. The system parses the message, displays context fields (side, quantity, underlying, etc.), and shows a match/no-match result. No trade is created.

**Acceptance Scenarios**:

1. **Given** a valid FIXML XML string is pasted, **When** the user clicks "Run What-If", **Then** the system parses the message, displays the extracted context fields, and shows whether the rule matched.
2. **Given** an invalid or malformed XML string is pasted, **When** the user clicks "Run What-If", **Then** the system shows a parse error message and does not crash.
3. **Given** the FIXML is valid but missing fields referenced by the expression, **When** the rule is evaluated, **Then** the system treats missing fields as their zero/empty default and reports the match result accordingly.

---

### User Story 4 — Automated Trade Action on Arrival (Priority: P3)

When a new trade arrives in `PENDING_BOOKING` status (either via FIXML ingestion or API submission), the system automatically evaluates all active rules in priority order. If the first matching rule is a book rule, the trade is booked. If the first matching rule is a reject rule, the trade is rejected with the rule's configured reason. If no rule matches, the trade stays in `PENDING_BOOKING`.

**Why this priority**: The actual automation is the end goal, but it depends on P1 (rules must exist and be valid) and is more safely activated after P2/P3 what-if validation by users.

**Independent Test**: With one active book rule and one active reject rule (different priorities), submit a trade that matches only the reject rule. The trade should be automatically moved to a rejected state with the rule's rejection reason recorded. Submit a trade that matches neither rule — it must remain in PENDING_BOOKING.

**Acceptance Scenarios**:

1. **Given** an active book rule exists that matches the trade's fields, **When** a trade enters PENDING_BOOKING, **Then** the trade is automatically booked without any manual action.
2. **Given** an active reject rule exists that matches the trade's fields, **When** a trade enters PENDING_BOOKING, **Then** the trade is automatically rejected and the rejection reason from the rule is stored on the trade.
3. **Given** both a reject rule (priority 1) and a book rule (priority 2) match the same trade, **When** the trade enters PENDING_BOOKING, **Then** only the reject rule fires (first match wins) and the trade is rejected.
4. **Given** no active rule matches the trade's fields, **When** the trade enters PENDING_BOOKING, **Then** the trade remains in PENDING_BOOKING unchanged.
5. **Given** a rule expression contains an error, **When** that rule is evaluated against an incoming trade, **Then** the error is silently skipped and the next rule is evaluated — the booking pipeline is not interrupted.

---

### User Story 5 — Rule Management (Priority: P1)

An operations user needs to see all configured rules, enable or disable individual rules without deleting them, adjust evaluation priority ordering, and delete rules no longer needed.

**Why this priority**: Lifecycle management is essential for day-to-day operations. Disabling a rule without deleting it allows safe pausing during market hours without losing configuration.

**Independent Test**: Create two rules. Deactivate one; verify the active flag changes in the list. Reactivate it. Change priorities so they swap order. Delete one rule; verify it disappears from the list.

**Acceptance Scenarios**:

1. **Given** multiple rules exist, **When** the user views the rules list, **Then** each rule shows its name, action badge (Book/Reject), active status, and priority.
2. **Given** a rule is active, **When** the user toggles it to inactive, **Then** the rule is disabled and will not be evaluated for incoming trades until re-enabled.
3. **Given** two rules exist, **When** the user edits a rule's priority to be lower than the other, **Then** it is evaluated first when a trade arrives.
4. **Given** a rule exists, **When** the user deletes it, **Then** it is permanently removed and no longer evaluated.

---

### Edge Cases

- What happens when a rule expression references a field that is null/missing on the trade? *(silently treated as `None`/empty; evaluation continues without crashing)*
- What if two rules have the same priority value? *(evaluation order among equal priorities is deterministic — e.g., ordered by creation time ascending)*
- What if the rules table has no active rules? *(no action is taken; trade remains in PENDING_BOOKING)*
- What if a really long expression is submitted? *(enforced max length at input to prevent abuse)*
- What happens if the database is unavailable when automation triggers? *(trade remains in PENDING_BOOKING; no partial state change)*

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Operations users MUST be able to create, view, update, and delete auto-action rules through a management UI.
- **FR-002**: Each rule MUST have a name, a boolean expression, an action (`book` or `reject`), and an active/inactive state.
- **FR-003**: Rules with action `reject` MUST require a non-empty rejection reason (max 500 characters).
- **FR-004**: The system MUST validate rule expressions for syntax correctness and allowed field references before saving.
- **FR-005**: Expression validation MUST identify and clearly report: syntax errors, references to undefined variables, and empty expressions.
- **FR-006**: The system MUST expose a what-if testing capability that evaluates a rule against up to 50 recent PENDING_BOOKING trades without changing any trade state.
- **FR-007**: The system MUST expose a what-if testing capability that evaluates a rule against a user-supplied FIXML message, returning the parsed context and match result.
- **FR-008**: When a trade enters PENDING_BOOKING status, the system MUST automatically evaluate all active rules in ascending priority order and execute the action of the first matching rule.
- **FR-009**: The first matching rule wins — no more than one action is taken per trade per evaluation cycle.
- **FR-010**: A failing or error-throwing rule expression MUST be silently skipped so that a bad rule cannot block the booking pipeline.
- **FR-011**: Operations users MUST be able to enable or disable individual rules without deleting them.
- **FR-012**: Operations users MUST be able to set and modify the priority (numeric) of each rule.
- **FR-013**: The rule expression editor MUST provide inline validation feedback with descriptive error messages.
- **FR-014**: The rules list MUST display each rule's action type visually (e.g., distinct badge for Book vs Reject).
- **FR-015**: FIXML input submitted to the what-if endpoint MUST be parsed safely, preventing XML external entity (XXE) injection attacks.
- **FR-016**: Every time a rule fires and triggers an action, the system MUST create a persistent audit log entry recording the rule identifier, trade identifier, action taken, evaluated context snapshot, and timestamp.
- **FR-017**: Rule names MUST be unique across the system; attempting to save a rule with a duplicate name MUST be rejected with a descriptive error.
- **FR-018**: If the book or reject operation fails after a matching rule is selected, the system MUST log the failure and leave the trade in PENDING_BOOKING — no automatic retry is performed.
- **FR-019**: Auto-action rule evaluation for a single trade MUST complete within 2 seconds; if the timeout is exceeded, evaluation is abandoned, the trade remains in PENDING_BOOKING, and the timeout is logged.
- **FR-020**: All operations users with system access MUST be able to create, edit, and delete rules — no separate role distinction is required.

### Key Entities

- **AutoActionRule**: A named (unique), prioritized rule with a boolean expression, an action (`book` or `reject`), an optional rejection reason, and an active flag.
- **TradeContext**: The evaluated snapshot of a trade's fields (side, quantity, price, exchange_mic, account_ref, occ_symbol, underlying, option_type, strike, expiration, trade_date) exposed to rule expressions.
- **WhatIfResult**: A read-only simulation result showing which trades matched a given rule and the context evaluated for each, without modifying any trade.
- **AutoActionAuditLog**: An immutable record created whenever a rule fires, capturing the rule identifier, trade identifier, action taken, evaluated context snapshot, and timestamp.

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Operations users can create and save a new auto-action rule in under 2 minutes, including expression authoring and validation.
- **SC-002**: Expression validation feedback is returned within 1 second of a user submitting an expression.
- **SC-003**: What-if evaluation against 50 trades completes and returns results within 5 seconds.
- **SC-004**: 100% of trades entering PENDING_BOOKING are evaluated against active rules without manual intervention.
- **SC-005**: A rule evaluation error for one rule does not prevent remaining rules from being evaluated for the same trade.
- **SC-006**: No trade status is changed as a side effect of running a what-if simulation.
- **SC-007**: Rules can be enabled or disabled in a single user action with immediate effect on subsequent trade arrivals.
- **SC-008**: The rejection reason is always stored on the rejected trade record when an auto-reject rule fires.
- **SC-009**: Every automated rule firing produces a persistent audit log entry visible to operations users.
- **SC-010**: Auto-action evaluation completes within 2 seconds per trade under normal operating conditions.
- **SC-011**: A duplicate rule name is rejected at save time with a clear error message, never silently overwriting an existing rule.

---

## Clarifications

### Session 2026-05-05

- Q: When a rule fires, what level of audit trail should be maintained? → A: A dedicated audit log entry per rule firing capturing rule_id, trade_id, action taken, evaluated context snapshot, and timestamp.
- Q: Can all operations users create, edit, and delete rules, or is there a read-only vs. admin distinction? → A: All operations users have full create/edit/delete access to rules — no role distinction beyond existing system access controls.
- Q: Must rule names be unique within the system? → A: Yes, rule names must be unique; duplicate names are rejected at save time.
- Q: If the book/reject operation itself fails after a rule matches, what should the system do? → A: Log the error and leave the trade in PENDING_BOOKING — no automatic retry.
- Q: Is there a maximum allowed time for auto-action evaluation before it is considered timed out and skipped? → A: Auto-action evaluation must complete within 2 seconds per trade; if exceeded, the trade is left in PENDING_BOOKING and the timeout is logged.

---

## Assumptions

- Operations users have access to the trade booking administration UI — no new authentication mechanism is introduced.
- The existing trade status lifecycle (`PENDING_BOOKING` → `BOOKED` / `REJECTED`) is already implemented and the auto-action rules engine plugs into that existing pipeline.
- A "what-if" run is always read-only; no mechanism exists to auto-apply what-if results in bulk.
- Rules are evaluated against trades at the point of ingestion (consumer path) and at re-validation time; rules are not retroactively applied to trades already past PENDING_BOOKING.
- Mobile support for the rules management UI is out of scope.
- Rule expression syntax follows Python-like boolean logic; no special DSL documentation is required beyond the field reference sidebar in the editor.
- Two rules with equal priority values are broken by creation time (ascending) to ensure deterministic evaluation order.
- All operations users have equivalent access to rule management — no separate admin role is required beyond existing system authentication.
- Audit log entries are immutable; they cannot be edited or deleted through the UI.
- If rule evaluation times out (exceeds 2 seconds) the failure is logged but the trade booking pipeline continues unaffected.
