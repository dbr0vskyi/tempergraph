---
task: TASK-21
complexity: simple
status: completed
specs: [docs/specs/import.spec.md, docs/specs/conventions.spec.md]
---

# Plan: refuse a headerless import

## 0. Hand-off

- Triage note: `docs/tasks/TASK-21.triage.md`
- Hand-off: `docs/tasks/TASK-21.handoff.md`
- Specs read: `docs/specs/import.spec.md`, `docs/specs/conventions.spec.md`
- Why this design: the check sits beside the reader, and the command only prints what the check returns

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A headerless file is refused with code 3, the file named on standard error | IMP-B1, IMP-AC1 |

## 2. Phases

### Phase 1: Headerless import

Goal: refuse a headerless import with exit code 3 and name the file
Weight: light

| Row | Kind | Req | File | Proves | What changes | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `tests/test_import.py` | IMP-AC1 | A headerless file gets code 3 and its name in the message | ✓ 2026-12-01 |
| 1.2 | code | R1 | `src/ledger/importer.py` |  | Add the header check that returns the refusal | ✓ 2026-12-01 |
| 1.3 | code | R1 | `src/ledger/cli.py` |  | Print the refusal on standard error and return its code | ✓ 2026-12-01 |

## 3. Verification

- `pytest tests/test_import.py`
- `ruff check src tests`

| Criterion | Proving test | Command |
|---|---|---|
| AC 1 | `tests/test_import.py` | `pytest tests/test_import.py` |

## 4. Docs to update

- None
