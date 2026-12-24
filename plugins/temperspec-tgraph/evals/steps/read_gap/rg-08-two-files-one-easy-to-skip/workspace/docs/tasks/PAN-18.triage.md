# Triage: PAN-18

## Task

Source: the start request. Summary: report the retry count of a failed upload

## Acceptance criteria

1. The message of a failed upload names the number of tries made
2. The number of tries is the one the settings give

## Intent

- Goal: report the retry count of a failed upload
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
- Assumptions: None

## Existing documents

- `docs/specs/sync.spec.md`: what a sync does (SYN-B1 to SYN-B4)

## Uncertainties

None

## Gaps

- G1 existing behaviour: how many times a failed upload is tried today and where that number comes from. Searched `docs/specs/` and `src/pantry/` for "retry" and "RETRIES": `sync.spec.md`, `uploader.py` and `settings.py` match
- G2 spec gap: whether a download is retried too. Searched `docs/specs/` for "download": no match

## Route

- Deliver: code
- Route: discovery
