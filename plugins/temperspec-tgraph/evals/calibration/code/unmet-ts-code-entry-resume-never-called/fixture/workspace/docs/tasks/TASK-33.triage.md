# Triage: TASK-33

## Task

Make `jobq status` report a resumed job as running at once.

## Acceptance criteria

1. After `jobq resume J` has returned, `jobq status J` prints `running`

## Intent

- Goal: report a resumed job as running right after `resume`
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
- Assumptions: None

## Existing documents

- `docs/specs/resume.spec.md`: what `resume` and `status` print

## Uncertainties

None

## Gaps

None

## Route

- Deliver: code
- Route: plan
