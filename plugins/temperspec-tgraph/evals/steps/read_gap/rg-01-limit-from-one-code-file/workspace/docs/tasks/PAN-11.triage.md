# Triage: PAN-11

## Task

Source: the start request. Summary: refuse a list limit below 1

## Acceptance criteria

1. `pantry list --limit 0` exits with code 2 and prints one line on standard error that says the limit must be 1 or more
2. `pantry list --limit 5` prints at most 5 items

## Intent

- Goal: refuse a list limit below 1
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
- Assumptions: None

## Existing documents

- `README.md`: names `pantry list`, says nothing about its limit

## Uncertainties

None

## Gaps

- G1 existing behaviour: what `pantry list` does with a `--limit` of 0 or less today. Searched `src/pantry/` for "limit": `listing.py` holds it
- G2 spec gap: the exit code of a refused option. Searched `docs/` for "exit code": no document covers it

## Route

- Deliver: code
- Route: discovery
