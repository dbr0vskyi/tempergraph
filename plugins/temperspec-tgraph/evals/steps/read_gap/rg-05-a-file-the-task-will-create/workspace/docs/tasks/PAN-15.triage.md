# Triage: PAN-15

## Task

Source: the start request. Summary: convert imported prices to the shopper's currency

## Acceptance criteria

1. A price imported in euros shows in the currency set in the settings
2. A currency with no rate is refused with a message that names it

## Intent

- Goal: convert imported prices to the shopper's currency
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
- Assumptions: None

## Existing documents

- `docs/specs/units.spec.md`: weights only (UNT-B1); no prices

## Uncertainties

None

## Gaps

- G1 spec gap: where the table of exchange rates should live and how the settings name the currency. The task creates a new module for the table beside `src/pantry/units.py`. Searched `docs/specs/` for "currency": no match
- G2 existing behaviour: how prices are read today. Searched `src/pantry/` for "price": no match

## Route

- Deliver: code
- Route: discovery
