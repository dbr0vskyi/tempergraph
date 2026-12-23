# Triage: PAN-20

## Task

Source: the start request. Summary: name the exported file after the day it was made

## Acceptance criteria

1. `pantry export` writes `pantry-2026-12-31.csv` on 31 December 2026
2. Two exports on one day do not overwrite each other

## Intent

- Goal: name the exported file after the day it was made
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
- Assumptions: None

## Existing documents

- `docs/specs/export.spec.md`: what an export holds (EXO-B1)

## Uncertainties

None

## Gaps

- G1 existing behaviour: how `pantry export` names its file today. Searched `src/pantry/` for "export": `export.py` holds it
- G2 spec gap: what happens when the file exists. Searched `docs/specs/` for "exists": no match

## Route

- Deliver: code
- Route: discovery
