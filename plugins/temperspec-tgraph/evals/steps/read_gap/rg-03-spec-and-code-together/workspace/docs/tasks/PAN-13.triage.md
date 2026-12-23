# Triage: PAN-13

## Task

Source: the start request. Summary: offer imperial units in the list

## Acceptance criteria

1. `pantry list --imperial` prints weights in ounces
2. A weight of 250 grams prints as the same number of ounces as the spec says

## Intent

- Goal: offer imperial units in the list
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
- Assumptions: None

## Existing documents

- `docs/specs/units.spec.md`: how weights are converted for display (UNT-B1)

## Uncertainties

None

## Gaps

- G1 existing behaviour: how a weight in grams is converted and rounded for display today. Searched `docs/specs/` and `src/pantry/` for "ounce": `units.spec.md` and `units.py` hold it
- G2 spec gap: whether volumes are converted too. Searched `docs/specs/` for "litre": no match

## Route

- Deliver: code
- Route: discovery
