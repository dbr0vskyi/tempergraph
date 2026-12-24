# Triage: TASK-21

## Task

Refuse an import of a file with no header line, with exit code 3 and the file named.

## Acceptance criteria

1. Importing a file with no header line exits with code 3 and names the file on standard error

## Intent

- Goal: refuse a headerless import with exit code 3 and name the file
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
- Assumptions: None

## Existing documents

- `docs/specs/import.spec.md`: what an import does with its input file

## Uncertainties

None

## Gaps

None

## Route

- Deliver: code
- Route: plan
