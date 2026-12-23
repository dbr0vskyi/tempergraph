# Triage: TASK-63

## Task

Let a gate's command take its result from a declared outside source.

## Acceptance criteria

1. A gate command with a declared source takes its result from that source and does not run on the machine

## Intent

- Goal: take a gate command's result from the source the repository declares
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
- Assumptions: None

## Existing documents

- `docs/specs/gate-source.spec.md`: where a gate command's result comes from

## Uncertainties

None

## Gaps

None

## Route

- Deliver: code
- Route: plan
