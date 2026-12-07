# Triage: STANDIN-4

## Task

Source: the start request. Summary: the tool loads every row of a data file.

## Acceptance criteria

1. Loading a data file with two rows returns two parsed rows

## Intent

- Goal: the tool loads every row of a data file
- In scope: the change the acceptance criterion describes
- Out of scope: any behaviour the criterion does not name
- Assumptions: None

## Existing documents

- `README.md`: says the tool reads data files, says nothing about rows

## Uncertainties

None

## Gaps

None

## Route

- Deliver: code
- Route: quick

## Change

- Files: `src/tool/parse.py`
- Tests: `tests/test_parse.py`
- Verify: `git --version`
