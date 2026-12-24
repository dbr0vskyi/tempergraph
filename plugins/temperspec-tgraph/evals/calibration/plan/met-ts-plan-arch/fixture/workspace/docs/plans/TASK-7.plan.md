---
task: TASK-7
complexity: simple
status: planned
specs: [docs/specs/changelog.spec.md, docs/specs/engine-boundary.spec.md]
---

# Plan: the changelog lists its entries newest first

## 0. Hand-off

- Triage note: `docs/tasks/TASK-7.triage.md`
- Hand-off: `docs/tasks/TASK-7.handoff.md`
- Specs read: `docs/specs/changelog.spec.md`, `docs/specs/engine-boundary.spec.md`
- Why this design: the engine runs a package's steps in the order its declaration gives, so the sort is placed where the engine reads it.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The changelog lists the entries by merge date, newest first | CHL-B2, CHL-AC2 |
| R2 | AC 1 | The engine sorts a package's entries by the `sort_key` and the direction the package declares, a declaration any package may make | EBD-B2 |

## 2. Phases

### Phase 1: Entries newest first

Goal: a changelog over two dates lists the later change first.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `packages/changelog/tests/test_entries.py` | CHL-AC2 | Changes merged on two dates are listed with the later one first | |
| 1.2 | code | R2 | `engine/src/core/run.py` | | Read an optional `sort_key` and an optional `descending` flag from any package's declaration and sort the entries by them before the steps run, the direction too being the package's declaration; the engine names no package and no key of one | |
| 1.3 | code | R1 | `packages/changelog/src/changelog/entries.py` | | Return the entries with their merge date for the sort | |

## 3. Verification

- `pytest packages/changelog/tests engine/tests`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `packages/changelog/tests/test_entries.py` | `pytest packages/changelog/tests engine/tests` |

## 4. Docs to update

- None
