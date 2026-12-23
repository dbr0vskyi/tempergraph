# Triage: TASK-71

## Task

Skip a finding that matches an open issue, and file nothing when the list of open issues cannot be read.

## Acceptance criteria

1. A finding whose title matches an open issue is not filed again
2. When the open-issue list file is missing, nothing is filed and the run says so

## Intent

- Goal: avoid duplicate issues and avoid a flood when the list is unreadable
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
- Assumptions: None

## Existing documents

- `docs/specs/filing.spec.md`: when a finding is filed

## Uncertainties

None

## Gaps

None

## Route

- Deliver: code
- Route: plan
