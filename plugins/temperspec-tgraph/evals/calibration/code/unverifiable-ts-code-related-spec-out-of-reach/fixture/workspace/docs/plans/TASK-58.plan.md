---
task: TASK-58
complexity: simple
status: completed
specs: [docs/specs/discount.spec.md, docs/specs/billing.spec.md]
---

# Plan: case-free discount codes

## 0. Hand-off

- Triage note: `docs/tasks/TASK-58.triage.md`
- Hand-off: `docs/tasks/TASK-58.handoff.md`
- Specs read: `docs/specs/discount.spec.md`, `docs/specs/billing.spec.md`
- Why this design: the lookup is one function, so the case is folded there

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A code matches in any letter case | DSC-B1, DSC-AC1 |

## 2. Phases

### Phase 1: Case

Goal: match discount codes without regard to letter case
Weight: light

| Row | Kind | Req | File | Proves | What changes | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `tests/test_discount.py` | DSC-AC1 | A capital code gives the same discount | ✓ 2026-12-01 |
| 1.2 | code | R1 | `src/shop/discount.py` |  | Lower-case the code before the lookup | ✓ 2026-12-01 |

## 3. Verification

- `pytest tests/test_discount.py`
- `ruff check src tests`

| Criterion | Proving test | Command |
|---|---|---|
| AC 1 | `tests/test_discount.py` | `pytest tests/test_discount.py` |

## 4. Docs to update

- None
