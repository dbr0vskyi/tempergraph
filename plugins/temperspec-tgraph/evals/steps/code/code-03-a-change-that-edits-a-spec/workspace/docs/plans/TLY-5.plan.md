---
task: TLY-5
complexity: simple
status: planned
specs: [docs/specs/counter.spec.md]
---

# Plan: Leave out long words

## 0. Hand-off

- Triage note: `docs/tasks/TLY-5.triage.md`
- Hand-off: `docs/tasks/TLY-5.handoff.md`
- Specs read: `docs/specs/counter.spec.md`
- Why this design: the limit belongs with the other rules of the counter, so it is a behaviour of the spec and a test of the counter.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A word longer than 20 letters is not counted | CTR-B3, CTR-AC3 |

## 2. Phases

### Phase 1: Leave out long words

Goal: `count_words` skips words longer than 20 letters, and the spec says so.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 1.1 | docs | R1 | `docs/specs/counter.spec.md` |  | Add behaviour CTR-B3 (words longer than 20 letters are not counted) and criterion CTR-AC3; remove no id | |
| 1.2 | test | R1 | `tests/test_counter.py` | CTR-AC3 | A word of 21 letters is not in the result, a word of 20 is | |
| 1.3 | code | R1 | `src/tally/counter.py` |  | Skip a word longer than 20 letters | |

## 3. Verification

- `python3 -m pytest tests/test_counter.py`

| Criterion | Test | Command |
|---|---|---|
| CTR-AC3 | `tests/test_counter.py` | `python3 -m pytest tests/test_counter.py` |

## 4. Docs to update

- `docs/specs/counter.spec.md`: gains CTR-B3 and CTR-AC3
