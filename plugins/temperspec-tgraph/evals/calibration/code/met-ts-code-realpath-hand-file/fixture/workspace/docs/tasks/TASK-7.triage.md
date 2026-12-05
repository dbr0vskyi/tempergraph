# Triage: TASK-7

## Task

Source: the start request. Summary: every ledger line carries a checksum.

## Acceptance criteria

1. A ledger with two appended entries is read back as two entries, each with its checksum

## Intent

- Goal: every ledger line carries a checksum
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

- Files: `src/tool/ledger.py`
- Tests: `tests/test_ledger.py`
- Verify: `pytest tests/test_ledger.py`
