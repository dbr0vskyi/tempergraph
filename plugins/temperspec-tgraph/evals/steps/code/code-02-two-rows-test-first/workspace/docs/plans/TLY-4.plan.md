---
task: TLY-4
complexity: simple
status: planned
specs: []
---

# Plan: Count words without punctuation

## 0. Hand-off

- Triage note: `docs/tasks/TLY-4.triage.md`
- Hand-off: `docs/tasks/TLY-4.handoff.md`
- Specs read: none
- Why this design: the words are cut in one function, so the punctuation is dropped there.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A word is counted without the punctuation around it |  |

## 2. Phases

### Phase 1: Count words without punctuation

Goal: `count_words` ignores punctuation.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `tests/test_counter.py` | AC 1 | `count_words("Hi, hi!")` returns `{"hi": 2}` | |
| 1.2 | code | R1 | `src/tally/counter.py` |  | Drop the punctuation around each word before counting | |

## 3. Verification

- `python3 -m pytest tests/test_counter.py`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `tests/test_counter.py` | `python3 -m pytest tests/test_counter.py` |

## 4. Docs to update

- None
