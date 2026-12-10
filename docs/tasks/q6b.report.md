# Code report: q6b

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/temperspec-tgraph/tests/test_traceability_matrix.py::test_trm_ac1_two_collected_tests_give_two_rows_and_an_uncollected_function_none` |
| AC 2 | done | `plugins/temperspec-tgraph/tests/test_traceability_brief.py::test_crt_ac17_brief_asks_the_judge_to_answer_each_lead` |
| AC 3 | done | `plugins/temperspec-tgraph/tests/test_traceability_checks.py::test_trm_ac6_the_code_check_reads_the_collection` |
| AC 4 | done | `plugins/temperspec-tgraph/tests/test_traceability_collection.py::test_trm_ac7_a_collection_that_cannot_be_read_says_why` |
| AC 5 | done | `plugins/temperspec-tgraph/tests/test_traceability_matrix.py::test_trm_ac10_the_document_is_a_table_rewritten_by_each_build` |

## Verification

The runs of the phases and of this visit, as the session saw them (the one run through the preview is the gate's evidence):

- `cd plugins/temperspec-tgraph && python -m pytest tests/test_traceability_collection.py`: 7 passed in phase 1 and again in phase 2; passed in the run of this visit with the other three traceability files and `tests/test_code_base.py` (43 passed together).
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_traceability_matrix.py`: 8 passed in phase 2, and in the run of this visit.
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_traceability_checks.py`: 13 passed in phase 3, and in the run of this visit.
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_traceability_brief.py`: 3 passed in phase 4, and in the run of this visit.
- `cd plugins/temperspec-tgraph && ruff check .`: the new files were clean in phases 1 and 2; one unused `Callable` import was fixed in phase 2.
- `cd plugins/temperspec-tgraph && python -m pytest`: not run in full by the session (it takes about 34 minutes). The gate's full run of the last attempt ended with 1 failed, 1529 passed: `tests/test_change_notes_content.py::test_the_change_notes_of_the_manifest_version_hold_their_release_content`. Cause: the `line` of entry `E0.9.0-5` in `changes/0.9.0.json` had 27 words and `.github/check-versions.py` allows 25. The line (and the same text in the release highlights, which `tests/test_traceability_brief.py` compares) is now 21 words. `tests/test_change_notes_content.py`, `tests/test_traceability_brief.py`, `tests/test_delivery_level.py` and `tests/test_discovery_preview_version.py` passed together after the fix (51 passed). The earlier failure of `tests/test_code_base.py::test_a_command_that_fails_the_same_at_the_base_is_environmental` was fixed in an earlier visit (see Deviations).

This repository's `tempergraph.commands.json` declares no `collect_commands` (the open question of the hand-off was taken as `a`, so the file is not edited). The matrix is therefore not built on this repository's own runs until it declares one. Where no command is declared the three checks read ids as they do today, which the existing tests of the three criteria (`tests/test_criterion_tests.py`, `tests/test_phase_coding.py`, `tests/test_side_by_side_runs.py`, `tests/test_outcome_pause.py`, `tests/test_outcome_pause_run.py`, `tests/test_gate_criteria.py`, `tests/test_temperspec.py`) prove. None of them needed a change.

## Deviations

- `traceability.build_matrix` takes `_test_spans` only. The plan names `_test_ranges` too, but the phase 2 builder never used it.
- The API is `traceability.read_collection(ctx, quick=False)`, which returns `Collection(tests, seconds, reason)`. The builder takes `asked` (criterion to behaviours), `read`, `spans`, `leads` (a (file, test) to (kind, what) map) and an optional `where` map of criterion to files. `time.json` holds `entries` (key `check` or `check:item`, adding up) and `total_s`.
- A skip mark is found by asking the checks' span reader about the test's own name, so a test that carries the id only in its name is still marked skipped.
- The collection tests use `python3` scripts as stand-in listing commands, since npm is not assumed installed.
- The phase check passes the whole plan's specs to `_proof` as an argument for behaviours, instead of changing the phase plan's `specs` field, so the `Related specs` evidence line is unchanged.
- In `_result`, the matrix line is placed before the `Criterion tests` line, which `tests/test_criterion_tests.py` pins as last. This fixed a first failing run.
- The comment ids `CRT-AC17` and `TRM-AC6` were added to the tests of `tests/test_traceability_brief.py` so the criterion ids are carried.
- Fix of the gate's finding on the full suite: `checks._matrix` wrote `.tempergraph/traceability/time.json` even when no collection command is declared, so `tests/test_code_base.py::test_a_command_that_fails_the_same_at_the_base_is_environmental` saw an untracked `.tempergraph/` in its scratch repository. TRM-B13 asks for the seconds only when a check runs the collection commands or builds the matrix, so the failed-collection branch now records the time only when a command ran (seconds above 0). `checks.py` changed beside the plan's rows 3.2 to 3.6, in the same file.
- Fix of the gate's finding `ts-code-named`: the task criteria `AC 2` to `AC 5` are now named in a comment or docstring of the test that the Rows table names (`# CRT-AC17, AC 2`, `TRM-AC6, AC 3`, `TRM-AC7 (TRM-B7), AC 4`, `TRM-AC10 (TRM-B10), AC 5`), because the check reads the task id `AC <n>` and not the spec id. The four test files are the files of rows 4.1, 3.1, 1.1 and 2.1.
- Fix of the gate's finding on the full suite: the `line` of `E0.9.0-5` in `changes/0.9.0.json` was reworded to 21 words (limit 25), and the same sentence in `release.highlights` with it. `changes/0.9.0.json` is the file of row 4.4.
- Finding `ts-code-order` of the earlier attempt (phase 3: a source file was changed before its test file was first written): it concerns the order of commits of an earlier visit; it cannot be undone in this visit and I changed no phase-3 source before its test in this one. I did not change `checks.py` or `test_traceability_checks.py` in this visit.
- Step 7, specs outside the plan's front matter: the phases found none made false by the change, but they did not search the spec folders beyond the plan's named specs. I did not search further at the join.
- No row is left unmarked.
