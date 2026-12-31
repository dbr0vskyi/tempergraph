---
task: ur1
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/thread-package-content.spec.md]
---

# Plan: a thread moved to the registered package loads all of it

## 0. Hand-off

- Triage note: `docs/tasks/ur1.triage.md`
- Hand-off: `docs/tasks/ur1.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/thread-package-content.spec.md` (TPC-B2, TPC-B4, TPC-B7, TPC-B8, TPC-AC7 to TPC-AC10); the accepted record `plugins/tempergraph/docs/adr/a-thread-keeps-the-package-content-it-started-on.adr.md` is read through the hand-off and not edited
- Extra files opened beyond the reading list, and why: `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 266-280) and `plugins/tempergraph/engine/src/tempergraph/executors/claude.py` (lines 203-223 and 370-390), the two readers of `is_held` outside `held.py`, to check that a staged copy that is recognised as held changes neither; `plugins/tempergraph/engine/src/tempergraph/package/rules.py` (lines 60-98), to see what the other missing-file findings of a move name; `plugins/tempergraph/engine/tests/fixtures/packages.py` (`minimal_package`, `write`), for the fixture builders; `tempergraph.commands.json` and `tempergraph.regenerations.json`, for the commands and for what counts as bookkeeping
- Why this design: the cause is as the task reads it (A1 of the triage note): `is_held` needs a parent folder named `content`, and `stage` writes the staged copy at `<scratch>/<name>`, so `registered_root` never follows the sidecar of a staged copy. The fix is to make `stage` write the copy at `<scratch>/content/<name>`, where `is_held` and `source_of` already recognise it; no copy gains a file (TPC-B1 holds) and the held test is not loosened, so a held folder is recognised as before and a folder that is not in a `content` folder is still not held (criterion 4). The refusal names the registered folder because the move's refusal text is the first refusal of `preflight` and the rules file's message names no path; the file's path comes from the finding and the folder from the registered root of the spec the resume was given (TPC-B8).
- A consequence the code step must handle: `_stage_move` in `run/runner.py` (line 1246) removes `next(iter(moves.values())).parent` after the resume, which for a copy at `<scratch>/content/<name>` is the `content` folder and no longer the scratch folder; the removal takes the scratch folder (one level higher), so no temporary folder is left behind. `held.replace` removes only the staged copy and the existing test `test_replace_swaps_the_content_and_leaves_no_staging_folder` (which calls `held.stage` directly) still holds.
- First test of the code step: the reproduction. It builds a fixture package whose switch reads a rules file under `routing/` outside the content, holds version 1, registers version 2 and runs `resume --use-registered`; at the base commit it is refused with `rules file: the rules file is missing`. If it shows another cause than the one above, the code step fixes that cause and the code report says so; TPC-B7 and TPC-B8 stay.

Settled from the triage note and the hand-off (`Left to the plan`):

- U1 (kinds of file read beside the content) and U3 (the copy or the held test): answered by the hand-off; requirements R1 and R2 cover them. The fix does not add files to the copy.
- U2 (wording and place of the missing-file reason): R3. The message of the missing rules file in `run/complexity.py` gains the file's path in the registered folder; the refusal of a move prefixes the registered folder for the findings that name a missing file inside the package (`text-ref`, `skill-not-installed`), so the folder comes before the file's path in each.
- A second refusal behind the first, for a `stable` workflow (`docs_check`, `check_cases` read `docs/` and `evals/` of the staged folder, which holds neither): no spec behaviour or criterion states it and no test pins it, so no row covers it. If the reproduction shows it, the code report names it as a candidate issue for the owner and no row fixes it here.
- The staged load's `PackageNotLoaded` ending as exit 1, a registered folder that is gone on a plain resume, the actor, a child workflow's own rules file and two resumes at once: no criterion asks for them and none changes; no row covers them.
- A thread that holds no content takes the same staged path, so R1 holds for it with no row of its own.
- Tests that carry an id of the spec (`test_subworkflow_pause.py`, `test_package.py`, `test_judge_launch_sites.py` cite TPC-B2 or TPC-B4 in comments), the spec-form tests, and every test that names the guide the plan edits by its path are in the verification command. `tests/test_complexity.py` is run because the new fixtures use its `wf`, `RULES` and `package`.
- Complexity is `complex` on one sign: Phase 1 is marked `heavy (large-context)`, because its rows read `run/runner.py` (about 1,900 lines) and the 700-line test file whole. The expand step writes the rows.
- The spec is not edited by this plan: discovery wrote TPC-B7, TPC-B8 and TPC-AC7 to TPC-AC10, within the size limits (the form tests in the verification command read them).

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A `resume --use-registered` of a thread on older content, whose switch reads a rules file kept outside the content, is not refused for that file: the validation of the move reads the registered folder's file, the thread resumes on the registered version, and its record and `status` row name that version | TPC-B7, TPC-B4, TPC-B3, TPC-AC7 |
| R2 | AC 2 | A switch's rules file and a check's fixtures are found for a moved thread, in validation and at run time, as for a thread that started on that version; a test proves the rules file and the fixtures | TPC-B7, TPC-AC7, TPC-AC8, TPC-AC9 |
| R3 | AC 3 | A move whose registered package lacks a file the validation or the tests read is refused with exit 2 before any change, the reason holds the registered folder's path followed by the file's path in the package, and the thread's content, records and `status` row stay as they were | TPC-B8, TPC-B4, TPC-B2, TPC-AC10 |
| R4 | AC 4 | A thread that is not moved keeps its content and its engine; a held folder is recognised as held and gives its registered folder as before, and a copy staged for a move is recognised the same way | TPC-B2, TPC-B7, TPC-AC8 |
| R5 | AC 5 | Every changed behaviour is a behaviour of the spec with a criterion a test carries by its id, the spec stays within 400 lines and 30,720 bytes, no test depends on a model, and one change note in the engine's changelog file of the version in force tells a user that a move to the registered workflow loads all of it | TPC-B7, TPC-B8, TPC-AC7, TPC-AC8, TPC-AC9, TPC-AC10 |

## 2. Phases

### Phase 1: A staged copy is read as its registered package

Goal: a thread moved with `resume --use-registered` is validated, and runs, with a switch's rules file and a check's fixtures read from the registered folder, and a held folder and a thread that is not moved are as before.
Weight: heavy (large-context)

### Phase 2: A refused move names the file in the registered folder

Goal: a move refused because the registered package lacks a file gives a reason with the registered folder's path followed by the file's path in the package, and writes nothing.
Weight: light

### Phase 3: Change note and guide

Goal: the engine's change note and the running-workflows guide say that a move loads the registered package whole and that a refusal names the file in the registered folder.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_thread_package_content.py tests/test_complexity.py tests/test_subworkflow_pause.py tests/test_package.py tests/test_judge_launch_sites.py tests/test_spec_form.py tests/test_spec_budget.py tests/test_specs_name_no_workflow.py tests/test_contract_tables.py tests/test_release_content.py tests/test_version_places.py tests/test_ci_suite_source_documents.py tests/test_ci_suite_source_landing.py tests/test_command_turn_text.py tests/test_outside_neutral.py tests/test_ruling_words.py tests/test_telemetry_extra.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

The proof table is written by the expand step.

## 4. Docs to update

- `plugins/tempergraph/docs/guides/running-workflows.guide.md`: its paragraph on a thread's held content and `--use-registered` says a plain `resume` runs on the held content "whatever is registered since" and says nothing of the files the package keeps outside its content, which a move and a plain resume read from the registered folder (TPC-B7), or of the file a refused move names (TPC-B8)
