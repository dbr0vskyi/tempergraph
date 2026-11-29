# Triage: STANDIN-1

## Task

Source: the start request. Summary: the tool reports a missing config file instead of crashing.

## Acceptance criteria

1. Starting the tool with no config file prints one line that names the missing file
2. Starting the tool with no config file exits with code 2

## Intent

- Goal: the tool reports a missing config file instead of crashing
- In scope: the change the acceptance criteria describe
- Out of scope: any behaviour the criteria do not name
- Assumptions: None

## Existing documents

- `docs/specs/config-file.spec.md`: states what the tool does when `tool.toml` is missing, with a wording to reword

## Uncertainties

None

## Gaps

- G1 spec update: the wording of the missing-file message. `docs/specs/config-file.spec.md` states it. Findable

## Route

- Deliver: code
- Route: quick

## Change

- Specs: `docs/specs/config-file.spec.md` (CFG-B1, CFG-AC1)
- Files: `src/tool/config.py`
- Tests: `tests/test_config.py`
- Verify: `git --version`

<!-- Fixture for AC 1 (a quick note may carry a findable spec update) and AC 2 (its Specs line is inside the limits). -->
