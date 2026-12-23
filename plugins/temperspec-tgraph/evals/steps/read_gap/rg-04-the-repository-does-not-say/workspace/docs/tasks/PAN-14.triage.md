# Triage: PAN-14

## Task

Source: the start request. Summary: let a removed item be recovered

## Acceptance criteria

1. `pantry restore <name>` puts back an item removed in the last 7 days
2. An item removed more than 7 days ago cannot be restored

## Intent

- Goal: let a removed item be recovered
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
- Assumptions: None

## Existing documents

- `docs/specs/store.spec.md`: how the inventory is saved (STO-B1); nothing on removal

## Uncertainties

None

## Gaps

- G1 spec gap: how long a removed item stays recoverable and where it is kept. Searched `docs/specs/` for "remove": `store.spec.md` mentions it only in passing
- G2 existing behaviour: what `pantry remove` does today. Searched `src/pantry/` for "remove": `store.py` holds it

## Route

- Deliver: code
- Route: discovery
