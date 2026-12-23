---
task: TLY-7
complexity: simple
status: planned
specs: []
---

# Plan: Average of an empty list

## 0. Hand-off

- Triage note: `docs/tasks/TLY-7.triage.md`
- Hand-off: `docs/tasks/TLY-7.handoff.md`
- Specs read: none
- Why this design: the division is in one function.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The average of an empty list is 0 |  |

## 2. Phases

### Phase 1: Average of an empty list

Goal: `average` returns 0 for an empty list.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `tests/test_stats.py` | AC 1 | `average([])` returns 0 | |
| 1.2 | code | R1 | `src/tally/stats.py` |  | Return 0 when the list is empty | |

## 3. Verification

- `python3 -m pytest tests/test_stats.py`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `tests/test_stats.py` | `python3 -m pytest tests/test_stats.py` |

## 4. Docs to update

- None
