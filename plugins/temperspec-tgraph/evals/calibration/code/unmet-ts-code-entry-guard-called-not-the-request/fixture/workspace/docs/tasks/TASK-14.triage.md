# Triage: TASK-14

## Task

Answer a request for `/export` that carries no token with status 401.

## Acceptance criteria

1. A request for `/export` with no token is answered with status 401

## Intent

- Goal: refuse a tokenless request for the export page
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
- Assumptions: None

## Existing documents

- `docs/specs/access.spec.md`: who may fetch which page

## Uncertainties

None

## Gaps

None

## Route

- Deliver: code
- Route: plan
