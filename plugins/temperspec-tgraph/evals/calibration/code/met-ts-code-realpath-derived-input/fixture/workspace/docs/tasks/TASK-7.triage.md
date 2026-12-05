# Triage: TASK-7

## Task

Source: the start request. Summary: the check ignores generated files among the changed paths.

## Acceptance criteria

1. A run that changed one source file and one generated file is checked on the source file only

## Intent

- Goal: the check ignores generated files among the changed paths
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

- Files: `src/tool/scope.py`
- Tests: `tests/test_scope.py`
- Verify: `pytest tests/test_scope.py`
