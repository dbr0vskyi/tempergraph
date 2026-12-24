# Triage: TASK-36

## Task

Print the new banner and stop importing the `legacy` module.

## Acceptance criteria

1. `report` prints the line `Report v2` first
2. No module under `src/` imports `legacy`

## Intent

- Goal: print the new banner and drop every import of `legacy`
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
- Assumptions: None

## Existing documents

- `docs/specs/banner.spec.md`: what `report` prints first

## Uncertainties

None

## Gaps

None

## Route

- Deliver: code
- Route: plan
