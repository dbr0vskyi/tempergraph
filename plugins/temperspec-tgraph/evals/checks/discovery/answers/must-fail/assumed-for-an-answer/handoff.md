# Hand-off: T-7

## Problem

An account never locks, so a password can be guessed without end. The task asks for a lock after a number of failed sign-ins and an exit code that tells a script the account is locked.

## Gaps closed

- G1: `docs/specs/sign-in.spec.md` (SIG-B4): a lock lasts 15 minutes

## Changed documents

- `docs/specs/sign-in.spec.md`: SIG-B3 and SIG-B4 added

## Uncertainties closed

- U1: Assumed: 3 failed sign-ins. If wrong: people lock themselves out sooner than meant
- U2: Assumed: exit code 2, the default of the pause. If wrong: scripts that test for 78 miss the lock

## Left to the plan

- None

## Reach

- The sign-in command only

## Decisions

- U1: answered b (5 failed sign-ins)
- U2: default taken a (exit code 2)
- G1: default taken a (15 minutes)

## Open questions

- None

## Inferred behaviours

- None

## Reading list

- `docs/specs/sign-in.spec.md` (SIG-B3, SIG-B4): the lock the plan implements
