---
task: TASK-52
complexity: simple
status: completed
specs: [docs/specs/stamp.spec.md, docs/specs/conventions.spec.md]
---

# Plan: dry run for stamp

## 0. Hand-off

- Triage note: `docs/tasks/TASK-52.triage.md`
- Hand-off: `docs/tasks/TASK-52.handoff.md`
- Specs read: `docs/specs/stamp.spec.md`, `docs/specs/conventions.spec.md`
- Why this design: the option only skips the write that the command already makes

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A dry run prints the planned names and changes no file | STM-B1, STM-AC1 |

## 2. Phases

### Phase 1: Dry run

Goal: let a person see what `stamp` would change
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `tests/test_stamp.py` | STM-AC1 | A dry run lists the files and writes none | ✓ 2026-12-01 |
| 1.2 | code | R1 | `src/stamper/cli.py` |  | Add `--dry-run`, which prints the names and skips the write | ✓ 2026-12-01 |

## 3. Verification

- `pytest tests/test_stamp.py`
- `ruff check src tests`

| Criterion | Proving test | Command |
|---|---|---|
| AC 1 | `tests/test_stamp.py` | `pytest tests/test_stamp.py` |

## 4. Docs to update

- None
