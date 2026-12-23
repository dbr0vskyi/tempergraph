# Triage: PAN-16

## Task

Source: the start request. Summary: keep both versions of an item changed on two machines

## Acceptance criteria

1. After a sync, an item changed on both sides is present twice, the older marked `conflict`
2. An item changed on one side only is not marked

## Intent

- Goal: keep both versions of an item changed on two machines
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
- Assumptions: None

## Existing documents

- `docs/specs/sync/conflicts.spec.md`: how a conflict is decided (SYC-B1)

## Uncertainties

None

## Gaps

- G1 existing behaviour: which side wins today when an item changed on both. Searched `docs/specs/` and `src/pantry/` for "conflict" and "newer": `conflicts.spec.md` and the `merge.py` of the remote backend hold it
- G2 spec gap: how a kept older version is named. Searched `docs/specs/` for "older": no match

## Route

- Deliver: code
- Route: discovery
