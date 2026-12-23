# Triage: TASK-18

## Task

Keep sending the outbox after one message fails.

## Acceptance criteria

1. When the second of three queued messages fails to send, the first is marked sent and the third is still sent

## Intent

- Goal: carry on with the outbox after a failed message
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
- Assumptions: None

## Existing documents

- `docs/specs/outbox.spec.md`: how the outbox is sent

## Uncertainties

None

## Gaps

None

## Route

- Deliver: code
- Route: plan
