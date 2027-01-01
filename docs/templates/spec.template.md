# <Capability name>

## Purpose

One short paragraph: what the capability is for.

## Depends on

- `session-store.spec.md`: reads and ends session records
- Outside: the system clock

## Does not own

- Signing in and creating a session: `sign-in.spec.md`

## Behaviours

### SES-B1 Idle sessions end

WHEN a session has been idle for longer than the idle limit (the setting `session.idle_limit`, default 30 minutes) THE service SHALL end the session.

- GIVEN a session idle for longer than the idle limit WHEN a request arrives THEN the request is refused as signed out
- GIVEN a session idle for shorter than the idle limit WHEN a request arrives THEN the request is served

## Acceptance criteria

- SES-AC1 (SES-B1): For every value of the idle limit, a request on a session idle for longer than the idle limit is refused as signed out and a request on a session idle for shorter than it is served
