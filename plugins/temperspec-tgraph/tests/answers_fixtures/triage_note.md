# Triage: T-1

## Task

Lock an account after repeated failed sign-ins and sign idle sessions out.

## Acceptance criteria

1. A locked account is refused with a message and an exit code.
2. An idle session is signed out.

## Intent

- Goal: stop guessing of passwords
- In scope: the lock and the idle limit
- Out of scope: unlocking
- Assumptions: None

## Existing documents

- None

## Uncertainties

- U1 limits: how many attempts before the account locks? Blocks the lock behaviour. Route: code
- U3 names: which exit code marks the failure? Blocks the criterion on the exit code. Route: owner

## Gaps

- G1 spec gap: how long a session may idle. Owner decision
- G2 spec gap: where the lock message goes. Owner decision

## Owner decisions

- U3: Which exit code?
  - Options: a) 2; b) 78
  - Default: a
  - If wrong: scripts miss the failure
- G1: How long may a session idle?
  - Options: a) 30 minutes; b) 15 minutes
  - Default: a
  - If wrong: users are signed out too late
- G2: Where does the lock message go?
  - Options: a) standard error; b) the log
  - Default: a
  - If wrong: the message is not seen

## Route

- Deliver: code
- Route: discovery
