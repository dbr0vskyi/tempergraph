---
task: TASK-44
complexity: simple
status: completed
specs: [docs/specs/summary.spec.md, docs/specs/conventions.spec.md]
---

# Plan: records, not rows

## 0. Hand-off

- Triage note: `docs/tasks/TASK-44.triage.md`
- Hand-off: `docs/tasks/TASK-44.handoff.md`
- Specs read: `docs/specs/summary.spec.md`, `docs/specs/conventions.spec.md`
- Why this design: the word is printed in one place, and the test that pinned it moves with it

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The summary names the number of records with the word `records` | SUM-B1, SUM-AC1 |

## 2. Phases

### Phase 1: One word

Goal: use one word for the same thing in the summary line
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `tests/test_summary.py` | SUM-AC1 | The summary says the right number and the word `records` | ✓ 2026-12-01 |
| 1.2 | code | R1 | `src/countr/cli.py` |  | Print `<n> records` | ✓ 2026-12-01 |

## 3. Verification

- `pytest tests/test_summary.py`
- `ruff check src tests`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `tests/test_summary.py` | `pytest tests/test_summary.py` |

## 4. Docs to update

- None
