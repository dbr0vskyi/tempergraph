---
task: TASK-33
complexity: simple
status: completed
specs: [docs/specs/resume.spec.md, docs/specs/conventions.spec.md]
---

# Plan: status right after resume

## 0. Hand-off

- Triage note: `docs/tasks/TASK-33.triage.md`
- Hand-off: `docs/tasks/TASK-33.handoff.md`
- Specs read: `docs/specs/resume.spec.md`, `docs/specs/conventions.spec.md`
- Why this design: the store owns the state, and the command only calls it

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | `resume` records the job as running before it returns | RSM-B1, RSM-AC1 |

## 2. Phases

### Phase 1: Resume records running

Goal: report a resumed job as running right after `resume`
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `tests/test_resume.py` | RSM-AC1 | A resumed job reads as running through `status` | ✓ 2026-12-01 |
| 1.2 | code | R1 | `src/jobq/store.py` |  | Add `mark_resumed`, which records the job as running | ✓ 2026-12-01 |
| 1.3 | code | R1 | `src/jobq/cli.py` |  | `resume` calls `mark_resumed` and returns 1 for a job that is not paused | ✓ 2026-12-01 |

## 3. Verification

- `pytest tests/test_resume.py`
- `ruff check src tests`

| Criterion | Proving test | Command |
|---|---|---|
| AC 1 | `tests/test_resume.py` | `pytest tests/test_resume.py` |

## 4. Docs to update

- None
