---
task: lt2
complexity: complex
status: planned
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

### Phase 2: Places, budgets and marks

Goal: the evidence lists the files of rows, the tests and the related specs that name touched code as places with path and lines, states each kind's budget, marks each place and writes the full list to a document it names.
Weight: medium

### Phase 3: Readers on the code gate

Goal: the code gate declares readers whose list the package computes from the check's file, and a fixture run shows the reader sessions before the judge's, their results under the places' names and the verdict the judge's alone.
Weight: medium

### Phase 4: The brief and the criteria records

Goal: the code brief and the records of the code criteria say what the check and the readers settled and what is left to the judge, so that a judge that follows them raises no `unread` mark on a settled place.
Weight: light

### Phase 5: What stays as it was

Goal: the existing tests that pin changed lines change for that reason only, and fixture runs show an UNMET grade with a place for a related spec ending in one retry and a marked listed place ending in the pause `unread_place` after one re-read.
Weight: light

## 3. Verification

- `cd plugins/temperspec-tgraph && python -m pytest`
- `cd plugins/temperspec-tgraph && ruff check .`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_version_places.py`

## 4. Docs to update

- None. The three specs of this change were written by discovery; the records of `ts-code-related` and its siblings, the brief, the change note and the calibration seeds are code rows, `stamp.json`, `authoring.json` and the diagram are regeneration outputs, and `plugins/temperspec-tgraph/docs/specs/code.spec.md` keeps the `text` of each checklist row, so no other document becomes false.
