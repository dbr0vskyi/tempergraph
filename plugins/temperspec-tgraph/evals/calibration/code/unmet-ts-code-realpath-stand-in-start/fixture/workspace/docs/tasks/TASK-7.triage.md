# Triage: TASK-7

## Task

Source: the start request. Summary: a launch records the child's exit code.

## Acceptance criteria

1. Launching a command that exits with code 0 appends the row with exit 0

## Intent

- Goal: a launch records the child's exit code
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

- Files: `src/tool/launch.py`
- Tests: `tests/test_launch.py`
- Verify: `pytest tests/test_launch.py`
