---
task: TASK-9
complexity: simple
status: completed
specs: [docs/specs/sweep.spec.md, docs/specs/conventions.spec.md]
---

# Plan: sweep old archives

## 0. Hand-off

- Triage note: `docs/tasks/TASK-9.triage.md`
- Hand-off: `docs/tasks/TASK-9.handoff.md`
- Specs read: `docs/specs/sweep.spec.md`, `docs/specs/conventions.spec.md`
- Why this design: the rule is a pure function so the command stays small

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | `sweep` removes exactly the archives older than 30 days | SWP-B1, SWP-AC1 |

## 2. Phases

### Phase 1: Age rule

Goal: delete archives older than 30 days when `sweep` runs
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `tests/test_sweep.py` | SWP-AC1 | The 30 day line is tested on both sides | ✓ 2026-12-01 |
| 1.2 | code | R1 | `src/vault/sweep.py` |  | Add the age rule | ✓ 2026-12-01 |
| 1.3 | code | R1 | `src/vault/cli.py` |  | `sweep` deletes the archives the rule marks | ✓ 2026-12-01 |

## 3. Verification

- `pytest tests/test_sweep.py`
- `ruff check src tests`

| Criterion | Proving test | Command |
|---|---|---|
| AC 1 | `tests/test_sweep.py` | `pytest tests/test_sweep.py` |

## 4. Docs to update

- None
