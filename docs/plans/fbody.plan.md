---
task: fbody
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/loop-failure-facts.spec.md, plugins/tempergraph/docs/specs/loop-issues.spec.md, plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md]
---

# Plan: a loop report names what failed

## 0. Hand-off

- Triage note: `docs/tasks/fbody.triage.md`; hand-off: `docs/tasks/fbody.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/loop-failure-facts.spec.md` (LFF-B1 to LFF-B11, LFF-AC1 to LFF-AC11), `plugins/tempergraph/docs/specs/loop-issues.spec.md` (ISS-B10, ISS-AC10), `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md` (FFD-B17, FFD-B20, FFD-AC17). The specs are already written by discovery and the plan adds no behaviour to them.
- Extra files opened beyond the reading list, and why: `engine/tests/test_session_review.py` (lines 70-185), `tests/test_filing.py` (19-24, 285-324), `tests/test_friction_replay.py` (83-113, 176-240) and `tests/test_filing_rule_from_runs.py` to find the tests that pin what changes; `run/nodes.py` 1318-1331 for the error class of a script check; `docs/guides/improving-workflows.guide.md` line 9 to see whether the guide stays true (it does: it says the excerpt holds ids, enums and numbers); `tempergraph.commands.json` for the verification commands.
- Why this design: the facts are made once, where the cause is made (`causes.derive` for `errors`, `digest.causes` for `sessions`), copied to the thread's findings by the existing `ANSWER_FIELDS` copy in `record.py`, and shown by the two writers that already share the evidence line (`filing._figures`, used by the body and the comment) and the excerpt (`issue_context.log_lines`). A new field on a finding changes no cause key and no fingerprint (SIL-B2), so open issues keep matching. Free text cannot reach a report because each shown value passes the id shape of ISS-B10 or the status allow-list of JDG-B13.
- Choices for the lines the hand-off left to the plan:
  - U8, the item: the run-log key is `item`; an excerpt line writes `failed=a,b`, `error=item_model`, `item=i2` in the `key=value` form of the other keys, with `failed`, `error` and `item` added to the allowed keys. `failed` holds at most 20 ids (the clip of 10 in `_safe` is not used for it).
  - The shape of a `sessions` entry: `{"session": <session key>}` plus `changed_read` and `changed_total` (judge causes) or `prior_overlap` (`retry_same_path`); an entry whose key is no id is left out; at most 20 entries; `digest.causes` returns them with the unchanged `unit`, `cause` and `count`. The evidence line writes each as the key followed by its figures, for example `` `draft.1.judge` changed_read 0, changed_total 4 ``.
  - U1, the records a cause was made from, derived from what `causes.derive` reads: `check_fail:<unit>` the unit's failing, not environmental `check` records; `judge_blocked:<id>` the unit's `judgement` records that name the id as a blocker and the `gate` or `pause` record that followed; `retries_spent` the unit's last failed `check`, last `judgement` and its budget `pause`; `engine_error` the unit's `engine_error` records; a digest cause the records whose `session_key` is one of the finding's `sessions`; any other cause no record, so its excerpt is the last 40 as ISS-B10 states. `log_lines` takes the findings as a new keyword argument (default none) and `build` passes them.
  - `statuses`: the engine writes a list of `{n, id, status}` and an older fixture writes a map; both are read. A criterion id must pass the id shape, a status must be one of `MET`, `PARTIAL`, `UNMET`, `N/A`, `UNVERIFIABLE` (so `N/A` is shown although it holds a slash); the line is `statuses=c1:UNMET,c2:MET`, blockers first, at most 20, with `statuses_left_out=<n>` when more were graded, and `statuses=not recorded` when the record holds none (LFF-B7, LFF-B10).
  - A criterion id of 65 to 80 characters passes `causes._id` and fails the shape: the finding keeps it (no change to `_id`, so no change to a finding), and a shown list leaves it out; a list with no id left shows `not recorded`, since LFF-B7 allows neither an empty list nor nothing where a fact would stand.
  - Which cause holds which fact is one constant next to the causes' table in `causes.py`, read by `filing.py`: `failed` for `check_fail`, `retries_spent` and the causes of FRC-B9 to FRC-B12; `errors` for `engine_error`; `sessions` for every cause that `digest.causes` makes except `declared_unused`. A finding of any other cause shows none of the three and no `not recorded` (LFF-B7).
  - The thread merge of `failed` across segments (`child.py` 583-586) gets no counterpart: an issue shows the segment's `errors` and `sessions`. A scope-level `engine_error` record names no unit, so its finding holds `errors` and files nothing (FFD-B17 needs a unit). A finding made before this change holds none of the three and shows `not recorded`; no backfill (A3).
  - The "earlier" of the line "N earlier records left out" is dropped, since the records left out are no longer all earlier ones (U6).
- Tests that pin what changes, each given a row by the expand step: `tests/test_session_review.py` 100-101 and 179 compare `digest.causes` output whole, so they gain `sessions`; `tests/test_loop_issue_context.py` 105-125 (`statuses=c-file:UNMET` stays true), 138-145 (55 `attempt_start` records, none made a cause: stays true, gains `ISS-AC10`/`LFF-AC11` ids as the spec says) and 207-220 (a map of statuses with an `@` key); `tests/test_filing.py` 285-324 (`FFD-AC17` gains the `engine_error` cases); `tests/test_friction_replay.py` 108 builds rows from `record.ANSWER_FIELDS` and follows the tuple. `tests/test_filing.py` 51 and 172 and `tests/test_loop_issues.py` 88 and 103 file `engine_error` findings on the fixture's `failed` and assert no class; they stay true. The new tests go in `tests/test_loop_failure_facts.py` and carry LFF-AC ids.
- No `.claude/` file changes and no decision record is needed.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A finding `engine_error` holds `errors`: the classes its `engine_error` records name, each once, sorted, at most 20, none when no valid class; its cause key and fingerprint do not change | LFF-B1, LFF-AC1 |
| R2 | AC 1 | The body of an issue and a "seen again" comment write the `failed` ids of a finding on its line under `## Evidence` | LFF-B4, LFF-AC4 |
| R3 | AC 1 | The evidence line writes the `errors` of a finding, and the filing rule counts a held error class as a failing thing at a unit | LFF-B5, FFD-B17, LFF-AC5, FFD-AC17 |
| R4 | AC 1 | A line of the excerpt writes `failed`, `error` and `item` of its record (a mapped unit's lines name their item) | LFF-B9, LFF-AC9 |
| R5 | AC 2 | A judgement line of the excerpt writes each graded criterion with its status, blockers first, at most 20, and the number left out | LFF-B10, LFF-AC10 |
| R6 | AC 3 | When the records of the units, start and exit exceed the excerpt, it keeps first the records the cause was made from (the latest when they alone exceed it), fills with the latest others, says how many records it left out, and keeps the last 40 when no record made the cause | LFF-B11, ISS-B10, LFF-AC11, ISS-AC10 |
| R7 | AC 3 | A finding made from session digests holds `sessions` with the session key and the figures its cause was computed from, and the evidence line names them | LFF-B2, LFF-B3, LFF-B6, LFF-AC2, LFF-AC3, LFF-AC6 |
| R8 | AC 4 | Every value added is a number, a boolean, a status word or an id of the ISS-B10 shape; any other value, a check's `evidence` and `notes` and a canary in any new field reach no issue and no comment, and the comment carries the same facts as the body | LFF-B8, LFF-AC8, ISS-AC10 |
| R9 | AC 4 | A fact that a cause gives its finding and the finding or record lacks is written `not recorded`, never zero, an empty list or nothing, in the body and in the comment; a cause that gets none of the facts shows none | LFF-B7, LFF-AC7 |
| R10 | AC 5 | Each new or changed test carries the id of the criterion it proves, the specs keep their byte budgets (`tests/test_spec_budget.py`, `tests/test_spec_form.py`), and the engine suite, `ruff check src tests` and `mypy` pass | LFF-AC1 to LFF-AC11, ISS-AC10, FFD-AC17 |

## 2. Phases

### Phase 1: Findings hold the error classes and the sessions

Goal: a finding `engine_error` holds `errors` and a finding made from session digests holds `sessions` with its figures, both written to the thread's findings, with no cause key or fingerprint changed.
Weight: medium

### Phase 2: The excerpt shows the facts of its records and keeps the records of the cause

Goal: the run-log excerpt writes `failed`, `error`, `item` and each criterion's status on the lines of its records and keeps the records the findings were made from, saying how many it left out.
Weight: medium

### Phase 3: The evidence line and the filing rule

Goal: an issue and a "seen again" comment write `failed`, `errors` and `sessions` on each finding's evidence line, `not recorded` where a given fact is missing, and the filing rule counts a held error class as a failing thing.
Weight: medium

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

## 4. Docs to update

- None
