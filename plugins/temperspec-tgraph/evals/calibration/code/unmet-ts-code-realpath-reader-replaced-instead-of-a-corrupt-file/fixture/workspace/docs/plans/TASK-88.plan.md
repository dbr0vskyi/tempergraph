---
task: TASK-88
complexity: simple
status: completed
specs: [docs/specs/checkpoint.spec.md, docs/specs/conventions.spec.md]
---

# Plan: refuse a corrupt checkpoint

## 0. Hand-off

- Triage note: `docs/tasks/TASK-88.triage.md`
- Hand-off: `docs/tasks/TASK-88.handoff.md`
- Specs read: `docs/specs/checkpoint.spec.md`, `docs/specs/conventions.spec.md`
- Why this design: the reader raises one error and the command maps it to its code

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A corrupt checkpoint is refused with code 4 and its name | CKP-B1, CKP-AC1 |

## 2. Phases

### Phase 1: Refusal

Goal: refuse a corrupt checkpoint cleanly
Weight: light

| Row | Kind | Req | File | Proves | What changes | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `tests/test_resume.py` | CKP-AC1 | A corrupt checkpoint ends the resume with code 4 and its name | ✓ 2026-12-01 |
| 1.2 | code | R1 | `src/runner/checkpoint.py` |  | Raise `Corrupt` for a file that is not valid JSON | ✓ 2026-12-01 |
| 1.3 | code | R1 | `src/runner/cli.py` |  | `resume` prints the refusal and returns 4 | ✓ 2026-12-01 |

## 3. Verification

- `pytest tests/test_resume.py`
- `ruff check src tests`

| Criterion | Proving test | Command |
|---|---|---|
| AC 1 | `tests/test_resume.py` | `pytest tests/test_resume.py` |

## 4. Docs to update

- None
