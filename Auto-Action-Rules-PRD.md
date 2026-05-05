# Auto-Action Rules Engine — PRD

## Overview

A rules engine for the trade booking API that allows operations users to define boolean conditions (using a code-like expression syntax) to automatically **book or reject** trades that match configured criteria. Each rule specifies both a match expression and the action to take (`book` or `reject`). Includes a UI for authoring, validating, and what-if testing rules.

---

## Core Technology Choice: `simpleeval`

Use the [`simpleeval`](https://github.com/danthedeckie/simpleeval) library for expression evaluation. It parses expressions as Python AST but restricts execution to safe operations (comparisons, boolean logic, string methods, arithmetic) — no arbitrary code execution.

Expression syntax users would write:

```python
side == "Buy" and quantity > 100 and underlying == "AAPL"
(side in ["Buy to Open", "Buy"]) and exchange_mic == "XNAS" and price < 5.0
option_type == "C" and strike > 200.0 and quantity >= 10
```

**Why not alternatives:**
- Raw `eval()` — obvious security risk
- JSONLogic — not code-like enough for the requirement
- `rule-engine` lib — heavier, less Pythonic syntax
- `pyparsing` custom DSL — unnecessary complexity since `simpleeval` already does the job

---

## Data Model

New table `auto_action_rules`:

```python
class AutoActionRule(Base):
    __tablename__ = "auto_action_rules"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    expression = Column(Text, nullable=False)   # the user's script
    action = Column(String(10), nullable=False)  # "book" or "reject"
    rejection_reason = Column(Text, nullable=True)  # required when action == "reject"
    is_active = Column(Boolean, nullable=False, default=True)
    priority = Column(Integer, nullable=False, default=0)  # lower = evaluated first
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
```

`action` must be one of `"book"` or `"reject"`. When `action == "reject"`, `rejection_reason` must be a non-empty string — it is recorded on the trade as the rejection reason.

---

## Evaluation Context

The trade context exposed to rule expressions — derived from the `Trade` model fields plus computed helpers:

| Variable | Source |
|---|---|
| `side` | `trade.side` |
| `quantity` | `trade.quantity` |
| `price` | `float(trade.price)` |
| `exchange_mic` | `trade.exchange_mic` |
| `account_ref` | `trade.account_ref` |
| `occ_symbol` | `trade.occ_symbol` |
| `underlying` | First 6 chars of OCC symbol, stripped |
| `option_type` | `"C"` or `"P"` from OCC symbol char at index 12 |
| `strike` | Float from OCC symbol last 8 digits / 1000 |
| `expiration` | `date` object from OCC symbol chars 6–12 |
| `trade_date` | `trade.trade_date` |

---

## New API Service: `api/services/auto_action_service.py`

Key functions:

```python
ALLOWED_NAMES = {"side", "quantity", "price", "exchange_mic", "account_ref",
                 "occ_symbol", "underlying", "option_type", "strike",
                 "expiration", "trade_date"}

def validate_expression(expression: str) -> list[str]:
    """Syntax + semantic check — no DB needed."""
    # 1. Parse with simpleeval, detect syntax errors
    # 2. Walk the AST, reject any Name nodes not in ALLOWED_NAMES
    # 3. Run against a dummy context with all fields present
    # Returns list of error strings, empty = valid

def evaluate_rule(expression: str, trade_context: dict) -> bool:
    """Evaluate a rule expression against a trade context dict."""
    s = EvalWithCompoundTypes(names=trade_context)
    return bool(s.eval(expression))

def build_trade_context(trade: Trade) -> dict:
    """Build the evaluation context dict from a Trade ORM object."""
    ...

def build_context_from_fixml(fixml_xml: str) -> dict:
    """Parse FIXML and build context dict without touching the DB."""
    ...
```

---

## API Endpoints: `api/routers/auto_action_rules.py`

```
GET    /auto-action-rules                          # list all rules
POST   /auto-action-rules                          # create (validates expression; action required)
GET    /auto-action-rules/{id}                     # get one
PUT    /auto-action-rules/{id}                     # update (re-validates expression)
DELETE /auto-action-rules/{id}                     # delete

POST   /auto-action-rules/validate                 # { expression } → { valid, errors[] }
POST   /auto-action-rules/{id}/what-if/trades      # test against last N PENDING_BOOKING trades
POST   /auto-action-rules/{id}/what-if/fixml       # { fixml_xml } → match result + parsed context
```

### What-If Response Shape (trades endpoint)

```json
{
  "rule_id": "...",
  "action": "reject",
  "total_evaluated": 50,
  "matched": 12,
  "results": [
    { "trade_id": "...", "matched": true,  "context": {...} },
    { "trade_id": "...", "matched": false, "context": {...} }
  ]
}
```

---

## Auto-Action Integration

In `api/services/trade_service.py`, after a trade reaches `PENDING_BOOKING` (both from the consumer path and after re-validation), run the auto-action check:

```python
async def maybe_auto_action(trade: Trade, db: AsyncSession) -> None:
    """Evaluate active rules in priority order; execute action on first match."""
    rules = await db.execute(
        select(AutoActionRule)
        .where(AutoActionRule.is_active == True)
        .order_by(AutoActionRule.priority)
    )
    context = build_trade_context(trade)
    for rule in rules.scalars():
        try:
            if evaluate_rule(rule.expression, context):
                if rule.action == "book":
                    await book_trade(trade.id, db)
                elif rule.action == "reject":
                    await reject_trade(trade.id, rule.rejection_reason or "Auto-rejected by rule", db)
                return  # first match wins; no further rules evaluated
        except Exception:
            continue  # bad rule shouldn't block the booking pipeline
```

Rules are evaluated in ascending `priority` order. **First match wins** — only one action is taken per trade regardless of how many rules match. This applies on both the consumer path (after trade creation) and the API re-validation path.

---

## UI Components

| Component | Purpose |
|---|---|
| `pages/AutoActionRules.tsx` | List of rules with action badge (Book / Reject), toggle active/inactive, priority ordering |
| `pages/AutoActionRuleEditor.tsx` | Rule form with action selector, Monaco editor, field reference sidebar, inline Validate button |
| `components/WhatIfPanel.tsx` | Two-tab panel: Existing Trades and FIXML Message what-if testing |

### AutoActionRuleEditor

- **Action selector**: `SelectInput` with choices `book` and `reject`; when `reject` is selected, a required `rejection_reason` text field appears
- **Monaco editor** (`@monaco-editor/react`) for the expression field — syntax highlighting, bracket matching, configured for a minimal Python-like language
- Field reference sidebar showing all available variables with types
- "Validate" button → hits `POST /auto-action-rules/validate` and shows inline errors

### WhatIfPanel Tabs

- **Existing Trades**: Run against last N `PENDING_BOOKING` trades; table shows match/no-match per trade with the evaluated context
- **FIXML Message**: Textarea for raw FIXML XML; parses the message, evaluates the rule, shows extracted context dict and match result

---

## Expression Validation UX

Validation should trigger on blur, debounced ~500ms, showing inline errors beneath the editor:

| Error Type | Example Message |
|---|---|
| Syntax error | `SyntaxError at position 12: unexpected token` |
| Unknown field | `Unknown variable 'qty' — did you mean 'quantity'?` |
| Type mismatch | `Cannot compare str to int at 'quantity == "100"'` |
| Empty expression | `Expression cannot be empty` |

---

## Files to Create / Modify

| Action | File |
|---|---|
| New migration | `api/alembic/versions/009_create_auto_action_rules.py` |
| New model | `api/models/auto_action_rule.py` |
| New schema | `api/schemas/auto_action_rule.py` |
| New service | `api/services/auto_action_service.py` |
| New router | `api/routers/auto_action_rules.py` |
| Modify | `api/main.py` — register router |
| Modify | `api/services/trade_service.py` — call `maybe_auto_action` post-validation |
| Modify | `consumer/main.py` — call `maybe_auto_action` after trade creation |
| New UI page | `ui/src/pages/AutoActionRules.tsx` |
| New UI page | `ui/src/pages/AutoActionRuleEditor.tsx` |
| New UI component | `ui/src/components/WhatIfPanel.tsx` |
| Add dependency | `api/requirements.txt` — add `simpleeval` |
| Add dependency | `ui/package.json` — add `@monaco-editor/react` |

---

## Security Considerations

- `simpleeval` prevents `import`, `exec`, `__class__`, and attribute traversal attacks
- Whitelist `ALLOWED_NAMES` strictly — reject any AST `Name` node not in the allowed set before evaluation
- The what-if/fixml endpoint receives XML — parse with `defusedxml` (swap out `xml.etree.ElementTree`) to prevent XXE injection
- Never store or log raw expression evaluation results with user PII — only persist `matched: bool`
- `rejection_reason` is user-supplied text that is written directly to the trade record; enforce a maximum length (e.g. 500 chars) at the API schema layer to prevent oversized data being stored or surfaced in UI
