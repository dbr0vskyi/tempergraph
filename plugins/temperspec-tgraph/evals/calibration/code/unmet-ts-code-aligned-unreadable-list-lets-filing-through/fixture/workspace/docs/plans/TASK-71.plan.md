---
task: TASK-71
complexity: simple
status: completed
specs: [docs/specs/filing.spec.md, docs/specs/conventions.spec.md]
---

# Plan: no duplicate or flood filing

## 0. Hand-off

- Triage note: `docs/tasks/TASK-71.triage.md`
- Hand-off: `docs/tasks/TASK-71.handoff.md`
- Specs read: `docs/specs/filing.spec.md`, `docs/specs/conventions.spec.md`
- Why this design: the list is read in one place, so its two failures are handled there

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A matching finding is skipped | FIL-B1, FIL-AC1 |
| R2 | AC 2 | No list means no filing | FIL-B2, FIL-AC2 |

## 2. Phases

### Phase 1: Skip and stop

Goal: avoid duplicate issues and avoid a flood when the list is unreadable
Weight: light

| Row | Kind | Req | File | Proves | What changes | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `tests/test_filing.py` | FIL-AC1 | An open title is skipped | ✓ 2026-12-01 |
| 1.2 | test | R2 | `tests/test_filing.py` | FIL-AC2 | A missing list files nothing and says so | ✓ 2026-12-01 |
| 1.3 | code | R1, R2 | `src/filer/openlist.py` |  | Read the open titles and signal an unreadable list | ✓ 2026-12-01 |
| 1.4 | code | R1, R2 | `src/filer/cli.py` |  | Skip open titles and stop on an unreadable list | ✓ 2026-12-01 |

## 3. Verification

- `pytest tests/test_filing.py`
- `ruff check src tests`

| Criterion | Proving test | Command |
|---|---|---|
| AC 1 | `tests/test_filing.py` | `pytest tests/test_filing.py` |
| AC 2 | `tests/test_filing.py` | `pytest tests/test_filing.py` |

## 4. Docs to update

- None
