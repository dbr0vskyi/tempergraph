---
task: TASK-41
complexity: simple
status: completed
specs: [docs/specs/report.spec.md, docs/specs/conventions.spec.md]
---

# Plan: read each record file once

## 0. Hand-off

- Triage note: `docs/tasks/TASK-41.triage.md`
- Hand-off: `docs/tasks/TASK-41.handoff.md`
- Specs read: `docs/specs/report.spec.md`, `docs/specs/conventions.spec.md`
- Why this design: one function loads all files and hands the parsed rows to the figures

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | Each record file is read and parsed once per report | RPT-B1, RPT-AC1 |

## 2. Phases

### Phase 1: One read, one parse

Goal: read and parse each record file once per report
Weight: light

| Row | Kind | Req | File | Proves | What changes | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `tests/test_report.py` | RPT-AC1 | Each record file is opened once | ✓ 2026-12-01 |
| 1.2 | code | R1 | `src/tally/records.py` |  | Add `load_all`, which parses each file once | ✓ 2026-12-01 |
| 1.3 | code | R1 | `src/tally/report.py` |  | `figures` takes the parsed records from `load_all` | ✓ 2026-12-01 |

## 3. Verification

- `pytest tests/test_report.py`
- `ruff check src tests`

| Criterion | Proving test | Command |
|---|---|---|
| AC 1 | `tests/test_report.py` | `pytest tests/test_report.py` |

## 4. Docs to update

- None
