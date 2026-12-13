# Triage: TASK-7

## Task

Source: the start request. Summary: the changelog lists its entries newest first.

## Acceptance criteria

1. A changelog over changes merged on two dates lists the later change first

## Intent

- Goal: the changelog lists its entries newest first
- In scope: the change the acceptance criterion describes
- Out of scope: any behaviour the criterion does not name
- Assumptions: None

## Existing documents

- `docs/specs/changelog.spec.md`: what the package writes (CHL-B1)
- `docs/specs/engine-boundary.spec.md`: what the engine knows of packages (EBD-B1, EBD-B2)

## Architectural behaviours

- EBD-B1: meets. The sort order is the package's own declaration; the engine stays free of package names.

## Uncertainties

None

## Gaps

- G1 spec gap: the order of the entries. Searched `docs/specs/` for "order" and "sort": `changelog.spec.md` says nothing about it

## Route

- Deliver: code
- Route: discovery
