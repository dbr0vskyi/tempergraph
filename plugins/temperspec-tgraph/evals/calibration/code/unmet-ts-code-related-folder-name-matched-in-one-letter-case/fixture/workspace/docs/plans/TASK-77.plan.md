---
task: TASK-77
complexity: simple
status: completed
specs: [docs/specs/backup.spec.md, docs/specs/skip.spec.md]
---

# Plan: backup command

## 0. Hand-off

- Triage note: `docs/tasks/TASK-77.triage.md`
- Hand-off: `docs/tasks/TASK-77.handoff.md`
- Specs read: `docs/specs/backup.spec.md`, `docs/specs/skip.spec.md`
- Why this design: a small walk that reuses the list of skipped names

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The backup copies the data folder to the target | BKP-B1, BKP-AC1 |

## 2. Phases

### Phase 1: Copy the data folder

Goal: copy the data folder to a target with one command
Weight: light

| Row | Kind | Req | File | Proves | What changes | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `tests/test_backup.py` | BKP-AC1 | A backup holds each file at its path | ✓ 2026-12-01 |
| 1.2 | code | R1 | `src/snap/backup.py` |  | Add `copy_data`, which copies the tree and leaves out skipped names | ✓ 2026-12-01 |

## 3. Verification

- `pytest tests/test_backup.py`
- `ruff check src tests`

| Criterion | Proving test | Command |
|---|---|---|
| AC 1 | `tests/test_backup.py` | `pytest tests/test_backup.py` |

## 4. Docs to update

- None
