# Triage: TASK-52

## Task

Add `--dry-run` to `stamp`, which prints the planned file names and writes nothing.

## Acceptance criteria

1. `stamp --dry-run` prints the names of the files it would change and writes nothing

## Intent

- Goal: let a person see what `stamp` would change
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
- Assumptions: None

## Existing documents

- `docs/specs/stamp.spec.md`: what `stamp` does to files

## Uncertainties

None

## Gaps

None

## Route

- Deliver: code
- Route: plan
