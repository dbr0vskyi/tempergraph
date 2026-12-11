# Triage: TASK-9

## Task

Source: the start request. Summary: the summary command counts lines and words.

## Acceptance criteria

1. `tool summary` on a file of two lines and five words prints `2 lines, 5 words`
2. `tool summary` on an empty file prints `0 lines, 0 words`
3. `tool summary` on a missing file exits 1 and names the file

## Intent

- Goal: the summary command counts lines and words
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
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

- Files: `src/tool/summary.py`
- Tests: `tests/test_summary.py`
- Verify: `pytest tests/test_summary.py`
