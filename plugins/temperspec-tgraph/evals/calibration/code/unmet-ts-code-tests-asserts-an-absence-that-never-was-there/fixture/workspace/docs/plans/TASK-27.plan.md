---
task: TASK-27
complexity: simple
status: completed
specs: [docs/specs/export.spec.md, docs/specs/conventions.spec.md]
---

# Plan: hide the home folder

## 0. Hand-off

- Triage note: `docs/tasks/TASK-27.triage.md`
- Hand-off: `docs/tasks/TASK-27.handoff.md`
- Specs read: `docs/specs/export.spec.md`, `docs/specs/conventions.spec.md`
- Why this design: the rewrite belongs where rows are turned into export rows

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The export replaces the home folder in each path with `~` | EXP-B1, EXP-AC1 |

## 2. Phases

### Phase 1: Tilde for home

Goal: keep the person's home folder out of exported paths
Weight: light

| Row | Kind | Req | File | Proves | What changes | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `tests/test_export.py` | EXP-AC1 | The home folder is not in the exported paths | ✓ 2026-12-01 |
| 1.2 | code | R1 | `src/repdump/export.py` |  | Replace the home folder with `~` in each path | ✓ 2026-12-01 |

## 3. Verification

- `pytest tests/test_export.py`
- `ruff check src tests`

| Criterion | Proving test | Command |
|---|---|---|
| AC 1 | `tests/test_export.py` | `pytest tests/test_export.py` |

## 4. Docs to update

- None
