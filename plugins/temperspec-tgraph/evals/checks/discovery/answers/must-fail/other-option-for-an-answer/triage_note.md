# Triage: T-7

## Task

Lock an account after a number of failed sign-ins, and tell a script that the account is locked.

## Acceptance criteria

1. An account locks after the set number of failed sign-ins in a row.
2. A sign-in to a locked account ends with its own exit code.

## Intent

- Goal: stop the guessing of passwords
- In scope: the lock and the exit code of a refused sign-in
- Out of scope: unlocking an account
- Assumptions: None

## Existing documents

- `docs/specs/sign-in.spec.md`: the sign-in and its exit codes

## Uncertainties

- U1 limits: how many failed sign-ins lock the account? Blocks the lock behaviour. Route: owner
- U2 names: which exit code marks a locked account? Blocks the criterion on the exit code. Route: owner

## Gaps

- G1 decision needed: how long a lock lasts. Searched `docs/specs/`: nothing. Owner decision

## Owner decisions

- U1: How many failed sign-ins lock the account?
  - Options: a) 3; b) 5
  - Default: a
  - If wrong: people lock themselves out after a typo or two
- U2: Which exit code marks a locked account?
  - Options: a) 2; b) 78
  - Default: a
  - If wrong: scripts that test for the code miss the lock
- G1: How long does a lock last?
  - Options: a) 15 minutes; b) until an administrator resets it
  - Default: a
  - If wrong: a locked person waits longer or shorter than meant

## Route

- Deliver: code
- Route: discovery
