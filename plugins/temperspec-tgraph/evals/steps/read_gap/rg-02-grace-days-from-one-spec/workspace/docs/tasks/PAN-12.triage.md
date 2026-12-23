# Triage: PAN-12

## Task

Source: the start request. Summary: mark items that expire soon in the list

## Acceptance criteria

1. An item that expires within the grace period is marked `soon` in `pantry list`
2. An item that has expired is marked `expired`

## Intent

- Goal: mark items that expire soon in the list
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
- Assumptions: None

## Existing documents

- `docs/specs/expiry.spec.md`: when an item counts as expired or expiring soon (EXP-B1, EXP-B2)

## Uncertainties

None

## Gaps

- G1 spec gap: how many days before its date an item counts as expiring soon. Searched `docs/specs/` for "soon": `expiry.spec.md` is the only match
- G2 existing behaviour: where an item's expiry date is stored. Searched `src/` for "expires": no match

## Route

- Deliver: code
- Route: discovery
