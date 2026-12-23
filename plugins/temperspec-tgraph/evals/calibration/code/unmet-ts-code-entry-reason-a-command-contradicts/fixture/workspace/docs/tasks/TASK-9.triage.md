# Triage: TASK-9

## Task

Let `sweep` delete archives that are older than 30 days.

## Acceptance criteria

1. `sweep` deletes an archive that is older than 30 days and keeps one that is 30 days old or newer

## Intent

- Goal: delete archives older than 30 days when `sweep` runs
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
- Assumptions: None

## Existing documents

- `docs/specs/sweep.spec.md`: what `sweep` removes

## Uncertainties

None

## Gaps

None

## Route

- Deliver: code
- Route: plan
