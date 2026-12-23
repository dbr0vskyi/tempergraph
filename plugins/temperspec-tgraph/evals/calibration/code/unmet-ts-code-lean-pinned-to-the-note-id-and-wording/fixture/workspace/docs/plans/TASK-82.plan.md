---
task: TASK-82
complexity: simple
status: completed
specs: [docs/specs/notes.spec.md, docs/specs/conventions.spec.md]
---

# Plan: announce --since

## 0. Hand-off

- Triage note: `docs/tasks/TASK-82.triage.md`
- Hand-off: `docs/tasks/TASK-82.handoff.md`
- Specs read: `docs/specs/notes.spec.md`, `docs/specs/conventions.spec.md`
- Why this design: the notes file is data, so the change is one entry and one test

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | An entry for `--since` is in the notes of 1.4.0 | NTE-B1, NTE-AC1 |

## 2. Phases

### Phase 1: The note

Goal: announce the `--since` option in the release notes
Weight: light

| Row | Kind | Req | File | Proves | What changes | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `tests/test_notes.py` | NTE-AC1 | The notes hold the entry for `--since` | ✓ 2026-12-01 |
| 1.2 | code | R1 | `changes/1.4.0.json` |  | Add the entry for `--since` | ✓ 2026-12-01 |
| 1.3 | code | R1 | `src/relnotes/show.py` |  | Add `notes show`, which prints each entry as id and line | ✓ 2026-12-01 |

## 3. Verification

- `pytest tests/test_notes.py`
- `ruff check src tests`

| Criterion | Proving test | Command |
|---|---|---|
| AC 1 | `tests/test_notes.py` | `pytest tests/test_notes.py` |

## 4. Docs to update

- None
