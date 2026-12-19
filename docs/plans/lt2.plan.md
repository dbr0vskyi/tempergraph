---
task: lt2
complexity: complex
status: in-progress
specs: [plugins/temperspec-tgraph/docs/specs/judge-places.spec.md, plugins/temperspec-tgraph/docs/specs/file-spec-index.spec.md, plugins/temperspec-tgraph/docs/specs/judge-reading.spec.md]
---

# Plan: the code judge grades from places a program or a reader has opened

## 0. Hand-off

- Triage note: `docs/tasks/lt2.triage.md`; hand-off: `docs/tasks/lt2.handoff.md`.
- Specs read: `plugins/temperspec-tgraph/docs/specs/judge-places.spec.md`, `plugins/temperspec-tgraph/docs/specs/file-spec-index.spec.md`, `plugins/temperspec-tgraph/docs/specs/judge-reading.spec.md` (JRD-B1 to JRD-B4, JRD-B7 to JRD-B12). Beside the hand-off's reading list I opened `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 2335-2404: readers run after the check, before the judge, over the check's workspace), `plugins/tempergraph/engine/src/tempergraph/model/validate.py` (lines 555-583), `plugins/tempergraph/engine/src/tempergraph/security/scrub.py` (`head_tail`), `plugins/temperspec-tgraph/workflow/temperspec/verification.py` (lines 98-142), `plugins/temperspec-tgraph/workflow/temperspec/traceability.py` (lines 262-380), `tempergraph.commands.json` and `tempergraph.regenerations.json`, to check the hand-off's closure of G6/U1 against the engine and to find the verification commands and the regeneration outputs. The closure holds: `read_list` hands the callable `ExtractContext(artifact, workdir, values)` (`mapping.py` 67-107), the readers run after the check over the same workspace (`nodes.py` 2355-2393), and `items_from` must name a unit that precedes `code` and a key it produces on every path (`validate.py` 567-573). The readers capability is in the engine's 0.12.1 change note, the package's `min_engine`, so no engine change, no stated need and no new minimum engine.
- Why this design: a program decides what it can (which related specs name a touched file, module or identifier) in a new module `workflow/temperspec/places.py`, so that `checks.py`, already over 3,600 lines, gains only the calls. The check writes the places and the statements to `.tempergraph/places/` (own `.gitignore`, as `verification.py` does), the readers' callable reads that file and returns the places marked for a reader, and the brief tells the judge what is settled.
- Engine-side facts the plan builds on: the judge sees at most 4,000 characters of the evidence, 1,980 of the head and 1,980 of the tail (`head_tail`), and a reader's result 4,000 characters; an item text is cut at 4,000 characters; a list longer than `max_items` stops the run (RDR-B4) and a raising callable too (`mapping.py` 81-85).
- Numbers settled here (U4): the unit of a place is 100 changed source lines (the count `_source_lines` gives), one place of each kind per unit, rounded up, floor 8, ceiling 30. Why: the measured judge sessions read 4 to 21 files in 27 to 77 seconds against its 1,800-second limit, so 8 places of each kind keep its own reading near the 14 files of the longest session, and 30 of each kind plus the 50 source files stay within about 11 minutes at the measured pace. The order of the kinds is related specs, files of rows, tests; inside a kind: related specs by the number of behaviours that name a touched name, files of rows by changed lines (rows with no count in plan order), tests with the only proof of a criterion first, then leads, then the rest in the order of the `Criterion tests` line. Readers: `max_items` 20, `timeout_s` 300 (the engine's 600 is the default; one report is short), no `session_options`, so the judge's tier and effort in `model-and-effort-per-unit` are untouched and the run's cost cap (RDR-B14) is the cap. The constant 20 lives in `places.py` and the declaration, the marking and the callable all read it.
- Left to the plan, line by line (hand-off section `Left to the plan`):
  - Size of the evidence: R4. The full places and statements go to the document `.tempergraph/places/code.md`, which the evidence names by path as the matrix is named (TRM-B9, TRM-B11) and which stays out of commits and changed paths; the evidence keeps the statements and the place lines and the code step measures the fit with the task's counts on the judge's input.
  - U4: above. U5: R2 lists every related spec up to a cap of 60 and says how many it left out beyond it, and the plan's specs take the same cap; the 45 specs of criterion 1 are all listed, and the cut is proven with 65.
  - U7: `checks.py`, `__init__.py`, `outcome.json` and `prompts/` are read at the run's base by the code step before its first edit; the lines cited here are of this worktree.
  - The key `items_from` names: `("triage", "triage_note")`, which every path (the quick lane included) produces; R6.
  - The callable returns `[]` and never raises when the file is missing, unreadable or longer than the cap; the check writes the file again at each attempt and removes it when it lists no place; R6.
  - Readers run one after another: the bound is `max_items` times `timeout_s`; R6. The instruction asks for a short report; R6.
  - A removal row's file is absent, so it is no place (its absence is the change, the brief says so already); R4. The quick lane's rows are `AC <n>` with the note's `Files:` line as their files; R4 takes those files. Two rows naming one file, and a test carrying two criteria, are one place each; R4.
  - The `Criterion tests:` line keeps its cut of 40 (CRT-B7 states no cut); the places of tests are built from the full list, so no test is left out; R4.
  - A related spec in the earlier layout holds no behaviour: it is stated as naming nothing with 0 behaviours searched and the statement says so; R1. Criteria lines are not searched (FSI Purpose).
  - Identifiers (FSI-B11): the names that `DEFINED` finds in Python and JavaScript files; a removed file's definitions are read at the base, where each of its lines counts as removed; R1.
  - An item whose touched names do not fit 4,000 characters keeps the behaviour ids, the lines and the count of the names; R6.
  - The records of `ts-code-related`, `ts-code-change`, `ts-code-tests`, `ts-code-entry` and their seeds: R3. The brief is a package fact (GCR-B1): the records name only evidence; R7.
  - The reader's instruction asks for the call a test starts at and the code it calls, so the judge takes a test's reader result as its reading for CRT-B2, CRT-B8 and CRT-B13; R6, R7.
  - The tests that pin lines of the evidence change only for that reason, each named in its row: `tests/test_judge_reading.py`, `tests/test_file_spec_index.py`, `tests/test_criterion_tests.py`, `tests/test_temperspec.py`; R8.
  - The change note takes the next free id of `plugins/temperspec-tgraph/changes/0.9.1.json` at the run's start (`E0.9.1-11` unless another run landed first), kind `behaviour`, surface `declaration`; R6.
- Tests left out of the verification list: the engine's `tests/test_workflow_packages.py` names no edited file and carries no edited id; the package's own suite (command 1) loads the package and validates its readers declaration through `load_package`, as `tests/test_judge_reread_run.py` does. The engine's other suites name no file or id of this change.
- Regenerations (`tempergraph.regenerations.json`): `plugins/temperspec-tgraph/stamp.json`, `authoring.json`, `diagram/model.json` and `diagram/workflow.md` are outputs of the regeneration after the code step; no row edits them and none is listed under Docs to update. A person edits no file under `.claude/`: `.claude/rules/temperspec/` holds the rules, which this change does not touch.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The code check states for each related spec which behaviours or scenarios name a file, module or identifier the run touched, with their ids and lines, or that it names none with the numbers searched, and the statement reaches the judge's input | FSI-B11, FSI-AC11, FSI-B7 |
| R2 | AC 1, AC 6 | The evidence says how many related specs, and how many specs of the plan when no spec was edited, it left out; the `ts-code-covered` lead keeps its cap of 8 and its order | FSI-B12, FSI-AC12, FSI-B9, FSI-AC9 |
| R3 | AC 2 | `ts-code-related` stays judge-verified; its method and scale say that a related spec the check states names nothing is graded from the statement and that the judge opens the listed behaviours of the others; a judge that does so ends PROCEED with no re-read and no pause | JPL-B8, JPL-AC6 |
| R4 | AC 3 | The evidence gives each place of the three kinds with name, path and lines, in a stated order, states the budget of each kind (one place per 100 changed source lines within 8 and 30, or the floor when lines are not counted, with why) and names the document that holds the full list | JPL-B1, JPL-B2, JPL-AC1, JPL-AC2 |
| R5 | AC 3 | The evidence marks each place for a reader, for the judge or for nobody; a place beyond the budget with no reader is named with its reason in the judge's input and graded UNVERIFIABLE | JPL-B3, JPL-B11, JPL-AC3, JPL-AC9 |
| R6 | AC 4 | The code gate declares readers whose list a callable of the package computes from the file the check wrote; one read-only session starts for each place marked for a reader before the judge, the item carries what the reader compares, the instruction asks for a report with line numbers and no grade, the results stand under the places' names with the reasons of the places not read, and the verdict is the judge's alone | JPL-B4, JPL-B5, JPL-B6, JPL-B7, JPL-AC4, JPL-AC5 |
| R7 | AC 5 | The code brief says what the check and the readers settled and what is left to the judge, keeps JRD-B5, JRD-B6, JRD-B7, JRD-B9 and JRD-B11, names no place as unread that the evidence lists as read or as settled, and names no document of another repository | JPL-B8, JPL-B9, JPL-B10, JPL-B11, JPL-AC6, JPL-AC7, JPL-AC8, JPL-AC9, JRD-B8 |
| R8 | AC 6 | Unchanged: UNMET with a place for a related spec gives one retry and no pause; a source file beyond the reading budget is UNVERIFIABLE with its name; `unread_place` and its one re-read still fire for a listed place the judge marked and did not open; JRD-B1 to JRD-B3 keep their words; the tests that pin changed lines are changed for that reason only | JRD-B1, JRD-B2, JRD-B3, JRD-B4, JRD-B10, JPL-AC8, FSI-AC9 |

## 2. Phases

### Phase 1: The statement of each related spec

Goal: the code check decides, for each related spec, which behaviours name what the run touched and how many specs it left out, and the judge's input holds both.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `plugins/temperspec-tgraph/tests/test_related_statement.py` | FSI-AC11 | New file. A fixture run of the package through its public run entry (scripted step answer, scripted judge) with 12 related specs of which 2 hold a behaviour that names a changed file: the judge's input holds a statement for each of the 12, the 2 with their behaviour ids and lines and the 10 as naming nothing with the numbers of touched files, modules and identifiers and of behaviours searched; a spec in the earlier layout is stated as naming nothing with 0 behaviours searched; the names a removed file defined at the base are read; a statement longer than 4,000 characters keeps the ids, the lines and the count of the names | ✓ 2026-12-19 | |
| 1.2 | test | R2 | `plugins/temperspec-tgraph/tests/test_related_statement.py` | FSI-AC12 | A change with 45 related specs gives an input that lists all 45, one with 65 says 5 were left out beyond the cap of 60, a change that lists every spec found says nothing of specs left out, and the plan's specs (no spec edited) take the same cap and the same words | ✓ 2026-12-19 | |
| 1.3 | test | R2 | `plugins/temperspec-tgraph/tests/test_related_statement.py` | FSI-AC9 | Ten changed files that tests of untouched specs read give at most 8 `ts-code-covered` leads, in the order of the changed paths with the specs of one path in sorted order, and none fails the check | ✓ 2026-12-19 | |
| 1.4 | code | R1, R2 | `plugins/temperspec-tgraph/workflow/temperspec/places.py` | | New module. For each related spec read from the workspace, decide which behaviours or scenarios name a file, module or identifier the run touched (changed paths, module names of Python files, the names `DEFINED` finds in Python and JavaScript files, a removed file's definitions read at the base with each line counted as removed) and return the statement: behaviour ids and lines, or names nothing with the numbers searched; criteria lines are not searched; the cap of 60 specs and the count left out are computed here; a statement that does not fit 4,000 characters keeps the ids, the lines and the count of the names | ✓ 2026-12-19 | |
| 1.5 | code | R1, R2 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | In `_result`, list every related spec up to the cap of 60 (the line `Related specs:` keeps its start), add the line saying how many related specs, or how many specs of the plan when no spec was edited, were left out, and add the statement lines from `places.py`; keep `_covered_lead` at 8 in the order of the changed paths | ✓ 2026-12-19 | |

### Phase 2: Places, budgets and marks

Goal: the evidence lists the files of rows, the tests and the related specs that name touched code as places with path and lines, states each kind's budget, marks each place and writes the full list to a document it names.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 2.1 | test | R4 | `plugins/temperspec-tgraph/tests/test_judge_places.py` | JPL-AC1 | New file. A fixture run through the public run entry with 14 rows, 9 criterion tests and 12 related specs of which 6 name changed code: the judge's input holds a place of each kind grouped by kind, each with name, path and lines, in the stated order (related specs by behaviours that name a touched name, files of rows by changed lines, tests with the only proof of a criterion first), no place for a spec stated to name nothing, a removal row is no place, two rows naming one file and a test with two criteria are one place each, the quick lane's places come from the note's `Files:` line, and a change with none says it has no place | ✓ 2026-12-19 | |
| 2.2 | test | R4 | `plugins/temperspec-tgraph/tests/test_judge_places.py` | JPL-AC2 | The evidence states for each kind one place per 100 changed source lines, rounded up, floor 8, ceiling 30 (620 lines gives 7 raised to the floor 8, 2,100 gives 21, 5,000 gives 30), and with no base commit it says why and states the floor; it names `.tempergraph/places/code.md` as the document with the full list | ✓ 2026-12-19 | |
| 2.3 | test | R5 | `plugins/temperspec-tgraph/tests/test_judge_places.py` | JPL-AC3 | With more places over the budget than the readers take (20), the first 20 in the order of the evidence are marked for a reader, each other place beyond the budget for nobody with its reason in the judge's input, and every place within the budget for the judge | ✓ 2026-12-19 | |
| 2.4 | code | R4, R5 | `plugins/temperspec-tgraph/workflow/temperspec/places.py` | | Add the places of the three kinds with name (a slug of at most 40 characters, unique), path and lines, their order, the budget of each kind (unit 100 lines, floor 8, ceiling 30, `MAX_READERS` 20) with its reason, the marks (reader, judge, nobody) and the text of the full document with the statements | ✓ 2026-12-19 | |
| 2.5 | code | R4, R5 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | In `code_check`, build the places from the plan rows (the note's `Files:` line in the quick lane), the full list of criterion tests and the related specs, write the full list to `.tempergraph/places/code.md` with its own `.gitignore` (as `verification.py` does), and add the budget lines, the place lines with marks, the reasons of the places marked for nobody and the document's path to the evidence before the `Criterion tests:` line, which stays last and keeps its cut of 40 | ✓ 2026-12-19 | |

### Phase 3: Readers on the code gate

Goal: the code gate declares readers whose list the package computes from the check's file, and a fixture run shows the reader sessions before the judge's, their results under the places' names and the verdict the judge's alone.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 3.1 | test | R6 | `plugins/temperspec-tgraph/tests/test_judge_places_readers.py` | JPL-AC4 | New file, a stand-in run like `tests/test_judge_reread_run.py`. Three places over the budget start three read-only sessions before the judge's session, the judge's input holds the three results under the places' names, a reader that times out is named with `timed_out`, the verdict is the judge's alone with no retry, infra try or loop count spent, a run with no place for a reader starts none and shows no `Reader results`, and the callable returns `[]` and never raises for a missing, unreadable or over-long file | ✓ 2026-12-19 | |
| 3.2 | test | R6 | `plugins/temperspec-tgraph/tests/test_judge_places_readers.py` | JPL-AC5 | The prompt of the reader of each kind holds the place's path and lines and, as its kind asks, the row's text, the ids of the criteria the test carries, or the behaviour ids and touched names of the related spec; it asks for a report with line numbers and for no grade, and for a test the call it starts at and the code it calls | ✓ 2026-12-19 | |
| 3.3 | code | R6 | `plugins/temperspec-tgraph/workflow/temperspec/places.py` | | Add `reader_items` (reads `.tempergraph/places/readers.json`, returns the places marked for a reader as items with id the place's name and text of at most 4,000 characters holding the path, lines and what to compare, and `[]` on a missing, unreadable or over-long file, never raising), `READER_INSTRUCTION` (a short report of what was read with line numbers, no grade) and `MAX_ITEMS = 20` | ✓ 2026-12-19 | |
| 3.4 | code | R6 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | In `code_check`, write `.tempergraph/places/readers.json` at each attempt with the places marked for a reader and remove it when the check lists no place | ✓ 2026-12-19 | |
| 3.5 | code | R6 | `plugins/temperspec-tgraph/workflow/temperspec/__init__.py` | | Declare `readers=Readers(items_from=("triage", "triage_note"), instruction=READER_INSTRUCTION, extract=reader_items, max_items=MAX_ITEMS, timeout_s=300)` on the gate of `code`, with no `session_options`, importing `Readers` from `tempergraph.api` | ✓ 2026-12-19 | |
| 3.6 | chore | R6 | `plugins/temperspec-tgraph/changes/0.9.1.json` | | Add the next free entry (`E0.9.1-11` unless another run landed first), audience `workflow`, kind `behaviour`, surface `declaration`, `detect` empty, `migrate` action `none` with the reason that a thread in flight at `code` follows the engine's rule for a changed workflow, a one-line summary and a note saying the code gate declares readers for the places over the judge's budget | ✓ 2026-12-19 | |

### Phase 4: The brief and the criteria records

Goal: the code brief and the records of the code criteria say what the check and the readers settled and what is left to the judge, so that a judge that follows them raises no `unread` mark on a settled place.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 4.1 | test | R3, R7 | `plugins/temperspec-tgraph/tests/test_judge_places_brief.py` | JPL-AC6 | New file. The brief grades `ts-code-related` for a spec stated to name nothing from the quoted statement and neither opens the spec nor marks it unread; a fixture run whose scripted judge opens the 2 listed behaviours and grades MET quoting the statement ends PROCEED with no `judge_reread` and no pause; the record of `ts-code-related` stays `verified_by` judge and its method and scale name the statement | ✓ 2026-12-19 | |
| 4.2 | test | R7 | `plugins/temperspec-tgraph/tests/test_judge_places_brief.py` | JPL-AC7 | The brief takes a reader's result as the reading of its place, opens the place only on doubt and never marks it unread, and a run whose judge grades from a reader's result and opens no file of that place ends with no `judge_reread` and no pause; the instruction for a test's reader meets CRT-B2, CRT-B8 and CRT-B13 | ✓ 2026-12-19 | |
| 4.3 | test | R7 | `plugins/temperspec-tgraph/tests/test_judge_places_brief.py` | JPL-AC8 | The brief has the judge open each place within the budget that the evidence marks for it, or marks for a reader and gives no result, before a grade rests on it, and a run whose judge grades PARTIAL with `unread` a marked place it did not open ends in the pause `unread_place` after one re-read | ✓ 2026-12-19 | |
| 4.4 | test | R7 | `plugins/temperspec-tgraph/tests/test_judge_places_brief.py` | JPL-AC9 | The brief grades UNVERIFIABLE, naming the place and its reason or the number left out, what rests on a place beyond the budget with no result or on related specs left out, never marking them unread; the judge's input of a run whose reader timed out names the place with `timed_out`; the brief keeps JRD-B5, JRD-B6, JRD-B7, JRD-B9 and JRD-B11 and names no document of another repository | ✓ 2026-12-19 | |
| 4.5 | code | R3, R7 | `plugins/temperspec-tgraph/judges/code.md` | | Add the rules of JPL-B8 to JPL-B11 to the brief: what the check and the readers settled, the statement as the line behind a grade, a reader's result as the reading of its place, the places listed for the judge opened before a grade rests on them, UNVERIFIABLE for places nobody read and for specs left out; every phrase the tests of `tests/test_judge_reading.py` pin stays | ✓ 2026-12-19 | |
| 4.6 | code | R3, R7 | `plugins/temperspec-tgraph/outcome.json` | | In the records, change the `check_method` and the evidence and met words of the scale of `ts-code-related` to name the check's statement, and the evidence words of the scales of `ts-code-change`, `ts-code-tests` and `ts-code-entry` to name a reader's result; keep each `text`, `verified_by` and the revision numbers, and name nothing the brief tells the judge | ✓ 2026-12-19 | |
| 4.7 | code | R3 | `plugins/temperspec-tgraph/evals/calibration/code/met-ts-code-related/fixture/check.json` | | Add to the evidence the statement lines of the related spec (it names a changed file, with ids and lines) and the places lines, so that the seed shows the new evidence | ✓ 2026-12-19 | |
| 4.8 | code | R3 | `plugins/temperspec-tgraph/evals/calibration/code/unmet-ts-code-related/fixture/check.json` | | Add the same statement and places lines to the evidence of the seed | ✓ 2026-12-19 | |

### Phase 5: What stays as it was

Goal: the existing tests that pin changed lines change for that reason only, and fixture runs show an UNMET grade with a place for a related spec ending in one retry and a marked listed place ending in the pause `unread_place` after one re-read.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 5.1 | test | R8 | `plugins/temperspec-tgraph/tests/test_judge_places_unchanged.py` | JRD-AC10 | New file, a stand-in run like `tests/test_judge_reread_run.py`. A judge that grades `ts-code-related` UNMET with the place of a related spec gives one retry and no pause; a judge that grades PARTIAL, marked `unread`, a listed place it did not open gives `unread_place` after one re-read; a source file beyond the reading budget is UNVERIFIABLE with its name; `ts-code-covered` stays a lead of at most 8 that fails nothing | ✓ 2026-12-19 | The retry, the pause and the grade of a file beyond the budget that the change must not alter |
| 5.2 | test | R8 | `plugins/temperspec-tgraph/tests/test_judge_reading.py` | JRD-AC2 | Keep the tests of the changed-source line and the budget as they are, since JRD-B1 to JRD-B3 keep their words; change the seeds test only so that it reads the seeds' new evidence lines (the prefixes it checks stay) | ✓ 2026-12-19 | The changed-source list and the reading budget of JRD-B1 to JRD-B3 |
| 5.3 | test | R8 | `plugins/temperspec-tgraph/tests/test_file_spec_index.py` | FSI-AC7 | Change the test of the `Related specs:` line only to read the line that still starts so, and keep `test_fsi_ac9` as the proof of the cap of 8 and the order | ✓ 2026-12-19 | The line `Related specs:` and the lead of FSI-B9 |
| 5.4 | test | R8 | `plugins/temperspec-tgraph/tests/test_criterion_tests.py` | CRT-AC7 | Change the test of the `Criterion tests:` line only so that it holds when the places lines stand before it, the line staying the last of the evidence | ✓ 2026-12-19 | The `Criterion tests:` line, last in the evidence |
| 5.5 | test | R8 | `plugins/temperspec-tgraph/tests/test_temperspec.py` | CRT-AC7 | Change the quick-lane test of the evidence only where the places lines move its surroundings, and keep the `Criterion tests:` text it asserts | ✓ 2026-12-19 | The quick lane's `Criterion tests:` line |

## 3. Verification

- `cd plugins/temperspec-tgraph && python -m pytest`
- `cd plugins/temperspec-tgraph && ruff check .`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_version_places.py`

The engine's `tests/test_workflow_packages.py` is not run: it names no edited file and carries no edited id, and the package's own suite (the first command) loads the package and validates its readers declaration. The tests that pin the evidence and the brief (`tests/test_judge_reading.py`, `tests/test_file_spec_index.py`, `tests/test_criterion_tests.py`, `tests/test_temperspec.py`, `tests/test_judge_reread_run.py`) all run under the first command.

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/temperspec-tgraph/tests/test_related_statement.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 2 | `plugins/temperspec-tgraph/tests/test_judge_places_brief.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 3 | `plugins/temperspec-tgraph/tests/test_judge_places.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 4 | `plugins/temperspec-tgraph/tests/test_judge_places_readers.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 5 | `plugins/temperspec-tgraph/tests/test_judge_places_brief.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 6 | `plugins/temperspec-tgraph/tests/test_judge_places_unchanged.py` | `cd plugins/temperspec-tgraph && python -m pytest` |

## 4. Docs to update

- None. The three specs of this change were written by discovery; the records of `ts-code-related` and its siblings, the brief, the change note and the calibration seeds are code rows, `stamp.json`, `authoring.json` and the diagram are regeneration outputs, and `plugins/temperspec-tgraph/docs/specs/code.spec.md` keeps the `text` of each checklist row, so no other document becomes false.
