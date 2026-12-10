# Triage: STANDIN-1

## Task

The tool crashes when `tool.toml` is missing.

## Acceptance criteria

1. One line on standard error and exit code 2

## Intent

- Goal: a missing file is reported in one line
- In scope: the message and the exit code
- Out of scope: other errors
- Assumptions: None

## Existing documents

- None

## Uncertainties

- U1 names: which exit code marks the failure? Blocks the criterion on the exit code. Route: owner

## Gaps

- G1 spec gap: the missing-file behaviour. Owner decision

## Owner decisions

- G1: Where does the message go?
  - Options: a) standard error; b) standard output
  - Default: a
  - If wrong: scripts miss the failure

## Route

- Deliver: code
- Route: discovery
