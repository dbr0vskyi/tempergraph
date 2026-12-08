# Hand-off: T-1

## Problem

Accounts are never locked and idle sessions stay open.

## Gaps closed

- G1: the idle limit is a behaviour of the session spec
- G2: the lock message is a behaviour of the lock spec

## Changed documents

- None

## Uncertainties closed

- U1: Assumed: three attempts. If wrong: the limit is one constant to change
- U3: Owner: b) 78

## Decisions

- U3: answered b (exit code 78)
- G1: default taken a (30 minutes)
- G2: default taken a (standard error)

## Open questions

- None

## Reading list

- None
