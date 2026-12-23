---
task: TASK-14
complexity: simple
status: completed
specs: [docs/specs/access.spec.md, docs/specs/conventions.spec.md]
---

# Plan: close the export page

## 0. Hand-off

- Triage note: `docs/tasks/TASK-14.triage.md`
- Hand-off: `docs/tasks/TASK-14.handoff.md`
- Specs read: `docs/specs/access.spec.md`, `docs/specs/conventions.spec.md`
- Why this design: the guard is one function that the handler calls first

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A tokenless request for `/export` gets status 401 | ACC-B1, ACC-AC1 |

## 2. Phases

### Phase 1: Token for export

Goal: refuse a tokenless request for the export page
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `tests/test_export.py` | ACC-AC1 | A request with no token or a wrong token is refused with 401 | ✓ 2026-12-01 |
| 1.2 | code | R1 | `src/exportd/guards.py` |  | Add the token check | ✓ 2026-12-01 |
| 1.3 | code | R1 | `src/exportd/app.py` |  | Serve `/export` only when the check passes | ✓ 2026-12-01 |

## 3. Verification

- `pytest tests/test_export.py`
- `ruff check src tests`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `tests/test_export.py` | `pytest tests/test_export.py` |

## 4. Docs to update

- None
