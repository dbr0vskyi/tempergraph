# Triage: TLY-3

## Task

Source: the start request. Summary: names are filed without the spaces around them

## Acceptance criteria

1. `normalise("  Ann ")` returns `ann`
2. `normalise("   ")` returns an empty string

## Intent

- Goal: names are filed without the spaces around them
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
- Assumptions: None

## Existing documents

- `README.md`: names the library, says nothing about names

## Uncertainties

None

## Gaps

None

## Route

- Deliver: code
- Route: quick

## Change

- Files: `src/tally/names.py`
- Tests: `tests/test_names.py`
- Verify: `python3 -m pytest tests/test_names.py`
