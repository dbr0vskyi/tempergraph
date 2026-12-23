# Triage: PAN-17

## Task

Source: the start request. Summary: import expiry dates from a spreadsheet export

## Acceptance criteria

1. `pantry import items.csv` reads dates written as 31.12.2026
2. A date no format reads is reported with the row it came from

## Intent

- Goal: import expiry dates from a spreadsheet export
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
- Assumptions: None

## Existing documents

- `docs/specs/import.spec.md`: what the import reads (IMP-B1); says "dates" without a format

## Uncertainties

None

## Gaps

- G1 existing behaviour: which date formats the importer reads today and in which order. Searched `src/pantry/` for "strptime": `importer.py` holds it
- G2 spec gap: what an unreadable date does to the rest of the file. Searched `docs/specs/` for "unreadable": no match

## Route

- Deliver: code
- Route: discovery
