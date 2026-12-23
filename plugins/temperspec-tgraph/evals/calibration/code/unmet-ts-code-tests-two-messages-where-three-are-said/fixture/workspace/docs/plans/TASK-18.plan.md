---
task: TASK-18
complexity: simple
status: completed
specs: [docs/specs/outbox.spec.md, docs/specs/conventions.spec.md]
---

# Plan: carry on after a failed message

## 0. Hand-off

- Triage note: `docs/tasks/TASK-18.triage.md`
- Hand-off: `docs/tasks/TASK-18.handoff.md`
- Specs read: `docs/specs/outbox.spec.md`, `docs/specs/conventions.spec.md`
- Why this design: the loop already visits each message, so the error is caught inside it

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A failed message is marked failed and the next ones are still sent | SND-B1, SND-AC1 |

## 2. Phases

### Phase 1: Carry on

Goal: carry on with the outbox after a failed message
Weight: light

| Row | Kind | Req | File | Proves | What changes | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `tests/test_send.py` | SND-AC1 | A failed message is marked failed and the one before it sent | ✓ 2026-12-01 |
| 1.2 | code | R1 | `src/outbox/sender.py` |  | Catch the transport error per message and carry on | ✓ 2026-12-01 |
| 1.3 | code | R1 | `src/outbox/cli.py` |  | `send` writes the states back and returns 1 when any message failed | ✓ 2026-12-01 |

## 3. Verification

- `pytest tests/test_send.py`
- `ruff check src tests`

| Criterion | Proving test | Command |
|---|---|---|
| AC 1 | `tests/test_send.py` | `pytest tests/test_send.py` |

## 4. Docs to update

- None
