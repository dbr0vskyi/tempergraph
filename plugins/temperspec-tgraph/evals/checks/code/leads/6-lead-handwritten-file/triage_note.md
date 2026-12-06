# Triage: STANDIN-6

## Task

Source: the start request. Summary: the tool counts the entries of its ledger.

## Acceptance criteria

1. The total of a ledger with two entries is two

## Intent

- Goal: the tool counts the entries of its ledger
- In scope: the change the acceptance criterion describes
- Out of scope: any behaviour the criterion does not name
- Assumptions: None

## Existing documents

- `README.md`: says the tool keeps a ledger, says nothing about a total

## Uncertainties

None

## Gaps

None

## Route

- Deliver: code
- Route: quick

## Change

- Files: `src/tool/ledger.py`
- Tests: `tests/test_ledger.py`
- Verify: `git --version`
