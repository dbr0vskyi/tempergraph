---
task: TASK-65
complexity: simple
status: completed
specs: [docs/specs/list.spec.md, docs/specs/conventions.spec.md]
---

# Plan: newest entries first

## 0. Hand-off

- Triage note: `docs/tasks/TASK-65.triage.md`
- Hand-off: `docs/tasks/TASK-65.handoff.md`
- Specs read: `docs/specs/list.spec.md`, `docs/specs/conventions.spec.md`
- Why this design: the order is one function, and the command prints its result

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | Dated entries are printed newest first | LST-B1, LST-B2, LST-AC1 |

## 2. Phases

### Phase 1: Order

Goal: show the newest entries first
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `tests/test_list.py` | LST-AC1 | Dated entries are printed newest first | ✓ 2026-12-01 |
| 1.2 | code | R1 | `src/entries/order.py` |  | Order the entries newest first | ✓ 2026-12-01 |
| 1.3 | code | R1 | `src/entries/cli.py` |  | `list` prints the entries in that order | ✓ 2026-12-01 |

## 3. Verification

- `pytest tests/test_list.py`
- `ruff check src tests`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `tests/test_list.py` | `pytest tests/test_list.py` |

## 4. Docs to update

- None
