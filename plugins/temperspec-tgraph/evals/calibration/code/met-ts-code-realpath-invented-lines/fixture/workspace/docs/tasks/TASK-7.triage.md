# Triage: TASK-7

## Task

Source: the start request. Summary: the tail reader reports the last error line of a run's log.

## Acceptance criteria

1. A log with an error line followed by an info line reports the error line

## Intent

- Goal: the tail reader reports the last error line of a run's log
- In scope: the change the acceptance criterion describes
- Out of scope: any behaviour the criterion does not name
- Assumptions: None

## Existing documents

- None

## Uncertainties

None

## Gaps

None

## Route

- Deliver: code
- Route: quick

## Change

- Files: `src/tool/tail.py`
- Tests: `tests/test_tail.py`
- Verify: `pytest tests/test_tail.py`
