# Triage: I-1

## Task

Lock an account after failed sign-ins and say so with an exit code.

## Acceptance criteria

1. A sign-in after the limit of failed attempts is refused with a message and an exit code.

## Intent

- Goal: stop guessing of passwords
- In scope: the sign-in command
- Out of scope: unlocking
- Assumptions: None

## Existing documents

- none

## Uncertainties

- U1 limits: how long does a lock last? Blocks the lock behaviour. Route: owner
- U2 existing behaviour: does a refresh count as an attempt? Shapes how attempts are counted. Route: code

## Gaps

- G1 decision needed: the exit code of a refused sign-in. Owner decision
- G2 decision needed: the number of failed attempts before the lock. Owner decision

## Owner decisions

- G1: Which exit code marks a locked account?
  - Options: a) 2; b) 78
  - Default: a
  - If wrong: scripts miss the lock
- G2: How many failed attempts lock the account?
  - Options: a) 3; b) 5
  - Default: a
  - If wrong: users are locked out too early or too late
- U1: How long does a lock last?
  - Options: a) 30 minutes; b) 15 minutes
  - Default: a
  - If wrong: users wait too long or guessing goes on

## Route

- Deliver: docs
- Route: discovery-only
