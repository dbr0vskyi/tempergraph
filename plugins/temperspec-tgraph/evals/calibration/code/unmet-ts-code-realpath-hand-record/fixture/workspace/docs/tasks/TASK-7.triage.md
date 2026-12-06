# Triage: TASK-7

## Task

Source: the start request. Summary: a finding is counted by its status.

## Acceptance criteria

1. Two findings with the status fail and one with the status pass count as two failed

## Intent

- Goal: a finding is counted by its status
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

- Files: `src/tool/finding.py`
- Tests: `tests/test_finding.py`
- Verify: `pytest tests/test_finding.py`
