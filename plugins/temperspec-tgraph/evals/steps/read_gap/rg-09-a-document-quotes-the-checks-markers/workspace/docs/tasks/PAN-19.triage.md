# Triage: PAN-19

## Task

Source: the start request. Summary: write review notes in the form of the guide

## Acceptance criteria

1. A review note says which files were not read
2. A review note says which other files its subject touches

## Intent

- Goal: write review notes in the form of the guide
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
- Assumptions: None

## Existing documents

- `docs/guides/review-notes.guide.md`: how a reviewer writes a note

## Uncertainties

None

## Gaps

- G1 documentation gap: what the guide says about the files a reviewer did not read and about the other files a note names. Searched `docs/` for "not read": `review-notes.guide.md` holds it
- G2 existing behaviour: whether any code reads a review note. Searched `src/` for "review": no match

## Route

- Deliver: code
- Route: discovery
