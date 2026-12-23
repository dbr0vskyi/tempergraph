# Triage: TASK-77

## Task

Add `snap backup`, which copies the data folder to a target folder.

## Acceptance criteria

1. `snap backup SRC DST` copies the files of SRC to DST

## Intent

- Goal: copy the data folder to a target with one command
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
- Assumptions: None

## Existing documents

- `docs/specs/backup.spec.md`: what `snap backup` copies
- `docs/specs/skip.spec.md`: folders that no copy takes along

## Uncertainties

None

## Gaps

None

## Route

- Deliver: code
- Route: plan
