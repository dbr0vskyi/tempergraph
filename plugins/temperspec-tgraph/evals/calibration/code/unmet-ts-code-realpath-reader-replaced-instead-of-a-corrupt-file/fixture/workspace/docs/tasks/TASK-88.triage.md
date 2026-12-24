# Triage: TASK-88

## Task

Refuse a resume from a corrupt checkpoint file with one line that names the file.

## Acceptance criteria

1. `runner resume` on a corrupt checkpoint file exits with code 4 and prints one line that names the file

## Intent

- Goal: refuse a corrupt checkpoint cleanly
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
- Assumptions: None

## Existing documents

- `docs/specs/checkpoint.spec.md`: how a checkpoint is read

## Uncertainties

None

## Gaps

None

## Route

- Deliver: code
- Route: plan
