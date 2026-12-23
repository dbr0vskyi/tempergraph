---
task: TASK-64
complexity: simple
status: completed
specs: [docs/specs/outside-answer.spec.md, docs/specs/conventions.spec.md]
---

# Plan: answering program from the base

## 0. Hand-off

- Triage note: `docs/tasks/TASK-64.triage.md`
- Hand-off: `docs/tasks/TASK-64.handoff.md`
- Specs read: `docs/specs/outside-answer.spec.md`, `docs/specs/conventions.spec.md`
- Why this design: one function starts the program and the copy helpers keep the base apart

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The answering program is started and its output is the answer | OUT-B1, OUT-B2, OUT-AC1 |

## 2. Phases

### Phase 1: Start the program

Goal: make the answering program independent of what a step writes
Weight: light

| Row | Kind | Req | File | Proves | What changes | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `tests/test_answer.py` | OUT-AC1 | The program's output is returned as the answer | ✓ 2026-12-01 |
| 1.2 | code | R1 | `src/outside/copies.py` |  | Add `base_copy` and `drop_copy` for a pristine copy of the base commit | ✓ 2026-12-01 |
| 1.3 | code | R1 | `src/outside/answer.py` |  | Start the program and return its output | ✓ 2026-12-01 |

## 3. Verification

- `pytest tests/test_answer.py`
- `ruff check src tests`

| Criterion | Proving test | Command |
|---|---|---|
| AC 1 | `tests/test_answer.py` | `pytest tests/test_answer.py` |

## 4. Docs to update

- None
