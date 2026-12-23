---
task: TLY-6
complexity: simple
status: planned
specs: [docs/specs/totals.spec.md]
---

# Plan: Count negative amounts

## 0. Hand-off

- Triage note: `docs/tasks/TLY-6.triage.md`
- Hand-off: `docs/tasks/TLY-6.handoff.md`
- Specs read: `docs/specs/totals.spec.md`
- Why this design: the sum is made in one function.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A negative amount counts in the grand total | TOT-B1 |

## 2. Phases

### Phase 1: Count negative amounts

Goal: `grand_total` sums every amount.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `tests/test_totals.py` | TOT-AC1 | `grand_total([5, -2])` returns 3 | |
| 1.2 | code | R1 | `src/tally/legacy_totals.py` |  | Stop dropping negative amounts in `grand_total` | |

## 3. Verification

- `python3 -m pytest tests/test_totals.py`

| Criterion | Test | Command |
|---|---|---|
| TOT-AC1 | `tests/test_totals.py` | `python3 -m pytest tests/test_totals.py` |

## 4. Docs to update

- None
