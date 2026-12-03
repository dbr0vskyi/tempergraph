---
task: fbody
complexity: complex
status: in-progress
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
  - An `errors` class must have the 1-to-64-character id shape of ISS-B10 (letters, digits and `_.:+-`); any other value is dropped. This is separate from the 80-character cut in `causes._id`.
- Size: 3 phases and 3 verification commands, but the files and specs the change reads (the three specs and their linked specs, `filing.py` of about 1,100 lines, `causes.py`, `digest.py`, `record.py`, `issue_context.py` and four test files) measure over 200,000 bytes, so the plan is `complex` and the expand step writes the rows. Phase 3 holds the largest reading set (`filing.py`, `test_filing.py`) and is marked `heavy (large-context)`. The five code files are `causes.py`, `digest.py`, `record.py`, `issue_context.py` and `filing.py`; the new tests go in one new file, `tests/test_loop_failure_facts.py`, that the three phases each extend. All paths are under `plugins/tempergraph/engine/` (`src/tempergraph/improve/` for the code, `tests/` for the tests).
- Tests that pin what changes; the expand step gives each a test row in the phase named here (phase 1: `test_session_review.py`; phase 2: `test_loop_issue_context.py`; phase 3: `test_filing.py`): `tests/test_session_review.py` 100-101 and 179 compare `digest.causes` output whole, so they gain `sessions`; `tests/test_loop_issue_context.py` 105-125 (`statuses=c-file:UNMET` stays true), 138-145 (55 `attempt_start` records, none made a cause: stays true, gains `ISS-AC10`/`LFF-AC11` ids as the spec says) and 207-220 (a map of statuses with an `@` key; gains the list shape of `statuses`); `tests/test_filing.py` 285-324 (`FFD-AC17` gains the `engine_error` cases: `errors` `["workspace_refused"]` with `failed=[]` and a unit files, none is `no_failing_thing`, an empty unit is `no_failing_thing`); `tests/test_friction_replay.py` 108 builds rows from `record.ANSWER_FIELDS` and follows the tuple, so it needs no row. `tests/test_filing.py` 51 and 172 and `tests/test_loop_issues.py` 88 and 103 file `engine_error` findings on the fixture's `failed` and assert no class; they stay true. The new tests carry LFF-AC ids in their names and the task's `AC <n>` in a comment.
- What each phase builds, for the expand step:
  - Phase 1: tests in the new file for `errors` (one class, two classes sorted, 25 cut to 20, a class with a space or `@` dropped, two segments with different classes giving one fingerprint) and `sessions` (`idle_burn`, `tool_repeat` of count 2 and 21, `declared_unused` none, `changed_read`/`changed_total` of the judge causes, `prior_overlap` of `retry_same_path`); `causes.py` (`errors` and the constant of causes and facts), `digest.py` (`sessions`), `record.py` (`errors` and `sessions` in `ANSWER_FIELDS`).
  - Phase 2: tests of the excerpt lines (`failed`, `error`, `item`, statuses with blockers first, 20 cut and `statuses_left_out`, `not recorded`, `N/A`, records of the cause kept when 60 others follow, 50 failed checks leave 40, no cause keeps the last 40) in an issue and in a comment; `issue_context.py` (`LOG_KEYS`, `statuses`, ranking of the records of the findings' causes, count left out).
  - Phase 3: tests of the evidence line (`failed`, `errors`, `sessions` with figures, `not recorded`, none for `gap_escalation` and `declared_unused`, the canary in `failed`, `errors`, a session key, an item, a status, a check's `evidence` and `notes`) in an issue and in a comment, and one test that reads the LFF-AC ids of the spec and asserts each appears in the new test file (AC 5); `filing.py` (`_figures`, `_names_failing_thing` counting `errors`, `_log_rows` without "earlier"). The byte budgets of the specs are held by `tests/test_spec_budget.py` and `tests/test_spec_form.py`.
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

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1, R9 | `plugins/tempergraph/engine/tests/test_loop_failure_facts.py` | LFF-AC1 | New file. A finding `engine_error` holds `errors`: one class gives that class; two classes are sorted, each once; 25 classes are cut to 20; a class with a space or an `@` is dropped and none valid gives no `errors`; two segments with different classes give one cause key and one fingerprint. Each test names LFF-AC1 and carries `AC 1` in a comment | ✓ 2026-12-03 |
| 1.2 | test | R7 | `plugins/tempergraph/engine/tests/test_loop_failure_facts.py` | LFF-AC2 | Add tests of `digest.causes` `sessions`: `idle_burn` and `tool_repeat` (count 2 and count 21, cut to 20) hold `{session}`; `declared_unused` holds none; the judge causes hold `changed_read` and `changed_total`; `retry_same_path` holds `prior_overlap`; an entry whose key is no id is left out. Tests name LFF-AC2, LFF-AC3 and LFF-AC6 and carry `AC 3` in a comment | ✓ 2026-12-03 |
| 1.3 | test | R7 | `plugins/tempergraph/engine/tests/test_session_review.py` | LFF-AC2 | The whole-output comparisons of `digest.causes` at lines 100-101 (`tool_repeat`) and 179 (`judge_unread_pass`) gain the `sessions` entry they now carry (session key `draft.1.step`, and for the judge cause `draft.p1.1.judge` with `changed_read` 0 and `changed_total` 1); the other tests there compare cause sets and need no change | ✓ 2026-12-03 |
| 1.4 | code | R1, R9 | `plugins/tempergraph/engine/src/tempergraph/improve/causes.py` | | In `derive`, collect the `engine_error` records' classes per unit and write `errors` (each class once, sorted, at most `MAX_FAILED`, only values of the 1-to-64-character id shape of ISS-B10) on the finding `engine_error`, with the cause key and count unchanged. Add one constant beside `CAUSES` that says which cause holds which of the facts `failed`, `errors` and `sessions` (`failed` for `check_fail`, `retries_spent` and the causes of FRC-B9 to FRC-B12; `errors` for `engine_error`; `sessions` for each cause `digest.causes` makes except `declared_unused`), read by `filing.py` | ✓ 2026-12-03 |
| 1.5 | code | R7 | `plugins/tempergraph/engine/src/tempergraph/improve/digest.py` | | In `causes`, keep the digests each cause was made from and return, beside `unit`, `cause` and `count`, a `sessions` list of `{"session": <session_key>}` plus `changed_read` and `changed_total` (judge causes) or `prior_overlap` (`retry_same_path`); an entry whose key does not pass the id shape is left out, at most 20 entries, none for `declared_unused` | ✓ 2026-12-03 |
| 1.6 | code | R1, R7 | `plugins/tempergraph/engine/src/tempergraph/improve/record.py` | | Add `errors` and `sessions` to `ANSWER_FIELDS` so the existing copy at the finding line writes them to the thread's findings; the cause key and fingerprint stay as they are | ✓ 2026-12-03 |

### Phase 2: The excerpt shows the facts of its records and keeps the records of the cause

Goal: the run-log excerpt writes `failed`, `error`, `item` and each criterion's status on the lines of its records and keeps the records the findings were made from, saying how many it left out.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 2.1 | test | R4, R5, R8 | `plugins/tempergraph/engine/tests/test_loop_failure_facts.py` | LFF-AC9 | Add tests of the excerpt lines, in an issue and in a "seen again" comment: a record's `failed` writes `failed=a,b` (at most 20 ids), `error` writes `error=item_model`, `item` writes `item=i2`; a value with a space, an `@` or a canary is left out. Tests name LFF-AC9 and carry `AC 1` in a comment | ✓ 2026-12-03 |
| 2.2 | test | R5, R8, R9 | `plugins/tempergraph/engine/tests/test_loop_failure_facts.py` | LFF-AC10 | Add tests of a judgement line: `statuses` as a list of `{n, id, status}` and as a map both give `statuses=c1:UNMET,c2:MET` with blockers first; 25 graded give 20 and `statuses_left_out=5`; `N/A` is shown; an id of 65 to 80 characters is left out; a record with none gives `statuses=not recorded`. Tests name LFF-AC10 and carry `AC 2` in a comment | ✓ 2026-12-03 |
| 2.3 | test | R6 | `plugins/tempergraph/engine/tests/test_loop_failure_facts.py` | LFF-AC11 | Add tests of the excerpt's choice: a failing `check` record followed by 60 other records is kept; 50 failed checks leave the latest 40; a finding of a cause no record made keeps the last 40; the count left out is written in the issue and the comment without the word "earlier". Tests name LFF-AC11 and ISS-AC10 and carry `AC 3` in a comment | ✓ 2026-12-03 |
| 2.4 | test | R5, R6 | `plugins/tempergraph/engine/tests/test_loop_issue_context.py` | ISS-AC10 | Keep line 122 (`statuses=c-file:UNMET`) true; at lines 138-145 (55 `attempt_start` records, none made a cause) assert the last 40 stay and 16 are left out and add `LFF-AC11` to the test's id comment; at lines 207-220 add the list shape of `statuses` with an `@` id to the parametrized case and assert the pair that passes stays | ✓ 2026-12-03 |
| 2.5 | code | R4, R5, R6 | `plugins/tempergraph/engine/src/tempergraph/improve/issue_context.py` | | Add `failed`, `error` and `item` to `LOG_KEYS` with `failed` clipped at 20 ids and not at 10; write `statuses` from a list or a map with the id shape and the status allow-list, blockers first, at most 20, `statuses_left_out=<n>` and `statuses=not recorded`; give `log_lines` a `findings` keyword (default none) that ranks first the records each finding's cause was made from (the derivation of `causes.derive` as the plan's hand-off lists it, the latest when they alone exceed 40), fills with the latest others, keeps the last 40 when no record made the cause, and returns the count left out; `build` passes the findings | ✓ 2026-12-03 |

### Phase 3: The evidence line and the filing rule

Goal: an issue and a "seen again" comment write `failed`, `errors` and `sessions` on each finding's evidence line, `not recorded` where a given fact is missing, and the filing rule counts a held error class as a failing thing.
Weight: heavy (large-context)

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 3.1 | test | R2, R3 | `plugins/tempergraph/engine/tests/test_loop_failure_facts.py` | LFF-AC4 | Add tests that the evidence line of the body and of a "seen again" comment write the `failed` ids of a finding, and the `errors` classes of an `engine_error` finding, with the same facts in both. Tests name LFF-AC4 and LFF-AC5 and carry `AC 1` in a comment | ✓ 2026-12-03 |
| 3.2 | test | R7, R9 | `plugins/tempergraph/engine/tests/test_loop_failure_facts.py` | LFF-AC6 | Add tests that the evidence line names each `sessions` entry with its figures (`` `draft.1.judge` changed_read 0, changed_total 4 ``), writes `not recorded` where a cause that gives a fact has none (a finding made before the change), and shows none of the three for `gap_escalation` and `declared_unused`. Tests name LFF-AC6 and LFF-AC7 and carry `AC 3` and `AC 4` in comments | ✓ 2026-12-03 |
| 3.3 | test | R8 | `plugins/tempergraph/engine/tests/test_loop_failure_facts.py` | LFF-AC8 | Add the canary test: the canary placed in `failed`, `errors`, a session key, an item, a status, and a check's `evidence` and `notes` reaches neither an issue body nor a comment. Carries `AC 4` in a comment | ✓ 2026-12-03 |
| 3.4 | test | R10 | `plugins/tempergraph/engine/tests/test_loop_failure_facts.py` | AC 5 | Add one test that reads `loop-failure-facts.spec.md`, collects each `LFF-AC` id it defines and asserts each appears in this test file | ✓ 2026-12-03 |
| 3.5 | test | R3 | `plugins/tempergraph/engine/tests/test_filing.py` | FFD-AC17 | In `test_ffd_ac17_a_finding_files_only_when_it_names_a_unit_and_a_failing_thing` (lines 285-324) add the `engine_error` cases: `errors` `["workspace_refused"]` with `failed=[]` and a unit files; `engine_error` with none is `no_failing_thing`; an empty unit is `no_failing_thing`. The `engine_error` findings of the tests at lines 51 and 172 stay true and need no change | ✓ 2026-12-03 |
| 3.6 | code | R2, R3, R7, R8, R9 | `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` | | In `_figures` (used by the body and the comment) write `failed` ids, `errors` classes and each `sessions` entry with its figures on the finding's line, each value passed through the id shape of ISS-B10 or the status allow-list, and `not recorded` for a fact the cause's constant of `causes.py` says it gives and the finding lacks; a cause with none of the facts shows none | ✓ 2026-12-03 |
| 3.7 | code | R3 | `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` | | In `_names_failing_thing` count a held `errors` list as a failing thing at a unit (FFD-B17) | ✓ 2026-12-03 |
| 3.8 | code | R6 | `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` | | In `_log_rows` write "N records left out." without the word "earlier" | ✓ 2026-12-03 |

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/tempergraph/engine/tests/test_loop_failure_facts.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 2 | `plugins/tempergraph/engine/tests/test_loop_failure_facts.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 3 | `plugins/tempergraph/engine/tests/test_loop_failure_facts.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 4 | `plugins/tempergraph/engine/tests/test_loop_failure_facts.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 5 | `plugins/tempergraph/engine/tests/test_loop_failure_facts.py` | `cd plugins/tempergraph/engine && python -m pytest` |

## 4. Docs to update

- None
