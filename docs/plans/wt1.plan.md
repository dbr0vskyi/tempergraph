---
task: wt1
complexity: complex
status: in-progress
specs: [plugins/temperspec-tgraph/docs/specs/parallel-reading.spec.md, plugins/temperspec-tgraph/docs/specs/triage.spec.md]
---

# Plan: the triage check refuses more rows than the reading step takes

## 0. Hand-off

- Triage note: `docs/tasks/wt1.triage.md`; discovery hand-off: `docs/tasks/wt1.handoff.md`
- Specs read: `plugins/temperspec-tgraph/docs/specs/parallel-reading.spec.md`, `plugins/temperspec-tgraph/docs/specs/triage.spec.md`
- Why this design: the check counts with the function the map's extraction is built on and reads the number from the map's declaration, so the two cannot drift. The prompt states the number as text and a test holds it equal to the declaration, which criterion 4 allows and which adds no value to any unit.
- Complexity: `checks.py` and `outcome.json` put the reading set of the rows over the limit for `simple`, so phase 1 is marked heavy.

### Opened beside the reading list

- `plugins/temperspec-tgraph/rules/task-notes.rule.md`: its row rules, which a merged row departs from
- `plugins/temperspec-tgraph/tests/test_gate_criteria.py`, `tests/test_intent_and_uncertainties.py`, `tests/test_package_facts.py` (both under the package): the tests that pin the edited files
- `tempergraph.regenerations.json` and `workflow/temperspec/regeneration.py` of the package: how the installed rule copy is refreshed
- the engine's `api.py` `Workflow` and `run/checks.py` `CheckContext`: a check is handed no workflow declaration, so it builds the package's own
- `plugins/temperspec-tgraph/judges/triage.md` and the package README: neither is made false

### Design

- In `workflow/temperspec/checks.py`, a public function `reading_limit()` returns `workflow().units["read_gap"].map.max_items`, importing `workflow` from the package inside the function (`from . import workflow`), because the package imports `checks`. The declaration of `read_gap` stays without `max_items`; the engine's builder fills its default of 20. No constant holds the number.
- `triage_check` counts `len(routing.gap_item_texts(text))`, the function `gap_items` extracts with. The two differ only below two rows, which is never over a limit. `routing.py` is not edited.
- Over the limit, `triage_check` adds a `fail` finding of `ts-tri-form` at the note's path, before the line that adds the form pass, on every route. Message: `the note lists <n> rows to read and the reading step takes <limit>`. Fix, exactly this text of 195 characters: `merge rows that one reading of the same place answers into one row with one number; mark a row already answered as covered with its place (a covered row still counts); never drop an open question`. The engine cuts a finding's fix to 200 characters (`run/checks.py` `normalise`, which `run_check` returns through), so nothing is added to it.
- The preview reads the note's text through `_preview_note`, so the same finding shows there with no further code.
- In `outcome.json`, the `ts-tri-form` record takes the text of the spec row word for word; its `check_method` adds that the rows to read are counted as the reading step extracts them and compared with the number declared for its list; `revision` becomes 47 with an entry of origin `authored`, `at` `2026-12-23T12:00:00.000Z` and a note that names task wt1. No criterion is added and no severity changes.
- In `prompts/triage.md`, step 6 of the procedure gains this one sentence: `The reading step takes at most 20 rows to read (every gap row, covered ones included, and each Blocks or Shapes uncertainty row routed to code, docs or source), so when the note has more, merge rows that one reading of the same place answers into one row with one number, in place of one row for each, and never drop an open question.`, with `Blocks`, `Shapes`, `code`, `docs` and `source` in code spans.
- In `rules/task-notes.rule.md`, one bullet after the Gaps bullets of the triage note: a note with more rows to read than the reading step takes merges rows that one reading of the same place answers into one row with one number (`U2`, never `U2, U3`); the merged row holds each of their questions and takes the highest impact among them; no open question is dropped; this is the one case where a row holds more than one gap or question. The bullet states no number.
- The change note goes to `changes/0.10.0.json` under the next free id read from the file (`E0.10.0-6` at this plan): `audience` `operator`, `kind` `behaviour`, `breaking` false, `surface` `document`, `detect` empty, `migrate` action `none` with its reason, `proof` `PRL-AC18`, `PRL-AC21`, `PRL-AC22`, and `line` `A triage note that lists more items than the reading step takes is now corrected inside triage and no longer stops the run.`

### Tests

- One new file, `plugins/temperspec-tgraph/tests/test_reading_limit.py`. It builds notes with `_note` of `test_intent_and_uncertainties.py` and runs the triage gate's check as `_check` of `test_triage_preview.py` does, with `preview` off and on. `_check` goes through `run_check`, so the fix a test reads is the text after the engine's cut.
- Each test of criterion 6 takes the number from `checks.reading_limit()`, so each fails at the base: one row over (`ts-tri-form` fails with both numbers and the parts of the fix, also when every gap row says `Covered by`; the count equals `len(routing.gap_items(...))`), exactly the limit (the form finding passes), a fixture workflow, the preview, and the prompt.
- The fixture workflow is the real one with `read_gap`'s `map.max_items` replaced by 3 (`dataclasses.replace`), set on the module `tgwf_temperspec` as `workflow` with `monkeypatch`: 4 rows fail, 3 pass.
- The preview test compares the failing `ts-tri-form` findings of preview and gate (`ts-tri-previewed`).
- The prompt test (`ts-tri-told`, `PRL-AC24`) finds the one sentence of the prompt that says `rows to read`, reads its integer, compares it with `reading_limit()` and looks for the merge instruction and `never drop an open question` in that sentence.
- Guards that hold at the base: `PRL-AC16` (the declaration takes 20, and a stand-in run on 21 gap rows, with `Stand` and `_run` of `test_parallel_reading.py`, ends unfinished with no `read_gap` session) and `PRL-AC17` (the rows `gap_items` gives for covered, routed, owner and repeated-number rows).
- One test for `AC 7`: both edited specs are within 400 lines and 30,720 bytes, and `PRL-B16` to `PRL-B20` are each defined once and named by a criterion.
- `test_gate_criteria.py` counts 34 package facts and the specs hold 35 with `ts-tri-told`, which no test carries. Its count test and its carried-id test fail until phase 2 raises the count to 35, with a comment on the added row, and adds the test that carries the id. No row of phase 1 names that file.

### Work already in the branch

- An earlier visit left the files of rows 1.1 to 1.4 in the branch with a longer fix text in `checks.py`, which the engine cuts before `never drop an open question`. The code step brings `checks.py` and the test file to the rows as they read now, checks rows 1.2 and 1.4 against what is there, and marks each row once the phase's tests pass.

### Expected failure in the code session

- After the rule edit, `test_the_copy_of_the_rules_installed_beside_the_package_is_the_same` fails in the session. The declared regeneration `temperspec-rules-copy` refreshes the installed copy after the code step's commit and before its gate. No row and no session edits a file under `.claude/`.

### Left to the plan

- U3 and how check and prompt get the number: R2 and R4, as in Design.
- The preview has no artifact for `gap_items`: the check counts with `gap_item_texts` (R1, R3).
- A fixture declares two rows or more: it declares 3 (R2).
- A badly merged uncertainty line (`U2, U3`): no check is added, because no spec states one and the task leaves the other triage criteria alone. The fix, the prompt and the rule say one number (R1, R4). The check itself still cannot see such a line.
- One row for each gap and question in the rule and the prompt: the rule gains the exception and the prompt's sentence states it (R4).
- A merged gap row has one `Covered by` pair read: no change. The prompt already forbids marking a gap covered that a spec states only in part. `Owner decisions` entries answer by row number and no reading answers an owner decision, so no requirement.
- A merged row has one category, impact and route: rows one reading answers share a route, and the rule bullet takes the highest impact, as `ts-tri-uncertain` asks (R4).
- A note that merging cannot bring within the number: the triage gate's retries end and the run stops at triage, the gate's existing behaviour; no requirement.
- A run past the triage gate at an upgrade or a lowered number: it stops at the reading step as `PRL-B16` states; no requirement.
- `PRL-B16` and the open question state 20: the declaration does not change, so no edit.

### Reach

- `outcome.json` changes (phase 1). `test_gate_criteria.py` changes (phase 2).
- `test_triage_preview.py` compares route failures only and `test_intent_and_uncertainties.py` asks for `intent` in the record's text: both hold unchanged.
- The reading gate's use of `gap_item_texts` and the readers' number in `places.py` are not touched (R5).

### Review notes on discovery's output

- The 24 rows of the `PRL-B18` scenario illustrate the rule and stay.
- `ts-tri-told` is the package fact row for `PRL-B20` and stays; one test carries both ids.
- Repeated numbers count once in `gap_item_texts`, which `PRL-AC17` states; the check counts the same way, so the wording of `PRL-B1` does not bear on the design.
- Merged rows against the rule: settled above.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The triage check counts the rows to read with the function the reading step's extraction uses and fails a note over the limit under `ts-tri-form`, on every route, with both numbers in the finding and a fix that says to merge, to mark covered with its place and never to drop an open question; a user-facing change note says so | PRL-B17, PRL-B18, PRL-B19, PRL-AC18, PRL-AC21, PRL-AC23, ts-tri-form |
| R2 | AC 2 | The number the check compares with is the one the workflow declares for the list of `read_gap`, or the engine's default when it declares none, with no second literal | PRL-B16, PRL-B17, PRL-AC20 |
| R3 | AC 3 | The preview of the triage gate's check lists the same finding on a note not yet handed over | PRL-B18, PRL-AC22, ts-tri-previewed |
| R4 | AC 4 | The triage prompt says in one sentence how many rows the reading step takes and how to stay within it without dropping a question, the number is held equal to the declaration by a test, and the triage note's rule allows the merged row | PRL-B20, PRL-AC24, ts-tri-told |
| R5 | AC 5 | A note within the limit passes as before, the rows the reading step takes, their ids and their order are unchanged, and the readers' list of a gate and its number are not touched | PRL-B16, PRL-AC16, PRL-AC17, PRL-AC19 |
| R6 | AC 6 | The package's suite holds tests, each failing at the base, for one row over, exactly the limit, the fixture workflow, the preview and the agreement of prompt and check, with no live model session and no fixed change note id | PRL-AC18, PRL-AC19, PRL-AC20, PRL-AC22, PRL-AC24 |
| R7 | AC 7 | Each changed behaviour keeps a criterion a test decides, ids are defined once, each spec stays within its budget, and the outcome record and the count of package facts agree with the specs | PRL-AC21, PRL-AC23, ts-tri-form, ts-tri-told |

## 2. Phases

### Phase 1: The triage check refuses a long list

Goal: the triage gate's check and its preview fail a note with more rows to read than the reading step's declared number, with both numbers and the remedy, the outcome record says so, and the new tests of the check, the fixture workflow, the preview, the guards and the specs' budget pass (R1, R2, R3, R5, R6, R7).
Weight: heavy (large-context)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 1.1 | test | R1, R2, R3, R6, R7 | `plugins/temperspec-tgraph/tests/test_reading_limit.py` | PRL-AC18, PRL-AC19, PRL-AC20, PRL-AC21, PRL-AC22, PRL-AC23 | New file, built as the Tests section says, with notes from `_note` of `test_intent_and_uncertainties.py` and the triage gate's check run as `_check` of `test_triage_preview.py` does; every number comes from `checks.reading_limit()`. Tests: one row over fails `ts-tri-form` with both numbers and a fix that says to merge into one row with one number, to mark covered with its place, that a covered row still counts and never to drop an open question, read from the finding as `run_check` returns it and at most 200 characters, so not cut, also when every gap row says `Covered by`, and the count equals `len(routing.gap_items(...))` (`AC 1`, `AC 6`, PRL-AC18, PRL-AC21, PRL-AC23); exactly the limit passes the form finding (`AC 5`, `AC 6`, PRL-AC19); the workflow with `read_gap`'s `map.max_items` replaced by 3 through `dataclasses.replace` and set with `monkeypatch` as `workflow` on `tgwf_temperspec` fails 4 rows and passes 3 (`AC 2`, `AC 6`, PRL-AC20); the preview lists the same failing `ts-tri-form` findings as the gate (`AC 3`, `AC 6`, PRL-AC22, `ts-tri-previewed`); both edited specs are within 400 lines and 30,720 bytes and `PRL-B16` to `PRL-B20` are each defined once and named by a criterion (`AC 7`). Each test carries the ids given here in a comment | ✓ 2026-12-23 | |
| 1.2 | test | R5 | `plugins/temperspec-tgraph/tests/test_reading_limit.py` | PRL-AC16, PRL-AC17 | Add the two guards, each commented with its id and `AC 5`: the declaration of `read_gap` takes 20 and a stand-in run on 21 gap rows, with `Stand` and `_run` of `test_parallel_reading.py`, ends unfinished with no `read_gap` session; `gap_items` gives the expected rows for a note with covered, routed, owner and repeated-number rows | ✓ 2026-12-23 | The number the reading step takes, the refusal of a longer list before any reading session, and the rows the step reads with their ids and order |
| 1.3 | code | R1, R2, R3, R5 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | Add the public function `reading_limit()`, which imports `workflow` from the package inside its body (`from . import workflow`) and returns `workflow().units["read_gap"].map.max_items`, with no constant holding the number. In `triage_check`, on every route and before the line that adds the `ts-tri-form` pass, count `len(routing.gap_item_texts(text))` and, over `reading_limit()`, add a `fail` finding of `ts-tri-form` at the note's path with the message `the note lists <n> rows to read and the reading step takes <limit>` and as its fix the 195-character text of the Design section word for word (no longer text, since the engine cuts a fix to 200 characters); the preview shows it through `_preview_note` with no further code. Name the limit in the function's docstring. No signature changes, so no test pins one | ✓ 2026-12-23 | |
| 1.4 | code | R1, R7 | `plugins/temperspec-tgraph/outcome.json` | | Set the text of the `ts-tri-form` record to the row of `triage.spec.md` word for word, add to its `check_method` that the rows to read are counted as the reading step extracts them and compared with the number declared for its list, raise `revision` to 47 and add the history entry of origin `authored`, `at` `2026-12-23T12:00:00.000Z`, with a note that names task wt1; no criterion is added and no severity changes | ✓ 2026-12-23 | |

### Phase 2: The triage step is told

Goal: the triage prompt states the number and how to stay within it, the triage note's rule allows the merged row, the change note is written, the prompt test joins the new test file and the count of package facts is 35 (R1, R4, R6, R7).
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 2.1 | test | R4, R6, R7 | `plugins/temperspec-tgraph/tests/test_reading_limit.py` | PRL-AC24 | Add the prompt test, commented with `AC 4`, `AC 6`, `PRL-AC24` and `ts-tri-told`: exactly one sentence of `prompts/triage.md` says `rows to read`, its integer equals `checks.reading_limit()`, and the same sentence says to merge rows that one reading answers into one row with one number and `never drop an open question` | ✓ 2026-12-23 | |
| 2.2 | test | R7 | `plugins/temperspec-tgraph/tests/test_gate_criteria.py` | AC 7 | In `test_gcr_ac1_ac_1_no_gate_criterion_and_no_brief_holds_a_package_fact` raise the count of package facts from 34 to 35 and extend its comment to name the added row `ts-tri-told` | ✓ 2026-12-23 | |
| 2.3 | code | R4 | `plugins/temperspec-tgraph/prompts/triage.md` | | Add to step 6 of the procedure the one sentence of the Design section, which states 20, how to merge rows into one row with one number and never to drop an open question, with `Blocks`, `Shapes`, `code`, `docs` and `source` in code spans | ✓ 2026-12-23 | |
| 2.4 | docs | R4 | `plugins/temperspec-tgraph/rules/task-notes.rule.md` | | Add after the Gaps bullets of the triage note one bullet that states no number: a note with more rows to read than the reading step takes merges rows that one reading of the same place answers into one row with one number (`U2`, never `U2, U3`); the merged row holds each of their questions and takes the highest impact among them; no open question is dropped; this is the one case where a row holds more than one gap or question | ✓ 2026-12-23 | |
| 2.5 | chore | R1 | `plugins/temperspec-tgraph/changes/0.10.0.json` | | Append the entry under the next free id read from the file (`E0.10.0-6` at this plan) with `audience` `operator`, `kind` `behaviour`, `breaking` false, `surface` `document`, a `subject`, `group` and `note` that describe the refusal inside triage, empty `detect`, `migrate` action `none` with its reason, `proof` `PRL-AC18`, `PRL-AC21`, `PRL-AC22`, and the `line` `A triage note that lists more items than the reading step takes is now corrected inside triage and no longer stops the run.` | ✓ 2026-12-23 | |

## 3. Verification

- `cd plugins/temperspec-tgraph && python -m pytest`
- `python .github/check-versions.py --base origin/main --head HEAD`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_version_places.py tests/test_spec_form.py`

The third command runs the two engine tests that read what this run edits: one reads the package's `changes/0.10.0.json` and one scans every plugin's documents, specs included. The repository documents `ruff check src tests` and `mypy` for the engine only, whose source this run does not change, so no lint or type command is listed.

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/temperspec-tgraph/tests/test_reading_limit.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 2 | `plugins/temperspec-tgraph/tests/test_reading_limit.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 3 | `plugins/temperspec-tgraph/tests/test_reading_limit.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 4 | `plugins/temperspec-tgraph/tests/test_reading_limit.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 5 | `plugins/temperspec-tgraph/tests/test_reading_limit.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 6 | `plugins/temperspec-tgraph/tests/test_reading_limit.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 7 | `plugins/temperspec-tgraph/tests/test_reading_limit.py` | `cd plugins/temperspec-tgraph && python -m pytest` |

## 4. Docs to update

- `plugins/temperspec-tgraph/rules/task-notes.rule.md`: it says one row for each gap and each question, and a note over the reading step's number merges rows
