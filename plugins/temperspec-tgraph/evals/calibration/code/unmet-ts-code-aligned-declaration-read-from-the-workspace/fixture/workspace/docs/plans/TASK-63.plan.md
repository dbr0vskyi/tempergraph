---
task: TASK-63
complexity: simple
status: completed
specs: [docs/specs/gate-source.spec.md, docs/specs/conventions.spec.md]
---

# Plan: declared source for a gate command

## 0. Hand-off

- Triage note: `docs/tasks/TASK-63.triage.md`
- Hand-off: `docs/tasks/TASK-63.handoff.md`
- Specs read: `docs/specs/gate-source.spec.md`, `docs/specs/conventions.spec.md`
- Why this design: the lookup is one function and the gate asks it before it runs anything

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A declared source answers for its gate command | GATE-B1, GATE-B2, GATE-AC1 |

## 2. Phases

### Phase 1: Declared source

Goal: take a gate command's result from the source the repository declares
Weight: light

| Row | Kind | Req | File | Proves | What changes | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `tests/test_gate.py` | GATE-AC1 | A declared source answers and the command does not run | ✓ 2026-12-01 |
| 1.2 | code | R1 | `src/gatekeep/sources.py` |  | Add the lookup of a command's declared source | ✓ 2026-12-01 |
| 1.3 | code | R1 | `src/gatekeep/gate.py` |  | Ask the declared source before running the command | ✓ 2026-12-01 |

## 3. Verification

- `pytest tests/test_gate.py`
- `ruff check src tests`

| Criterion | Proving test | Command |
|---|---|---|
| AC 1 | `tests/test_gate.py` | `pytest tests/test_gate.py` |

## 4. Docs to update

- None
