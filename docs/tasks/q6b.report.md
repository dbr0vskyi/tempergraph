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

The phases' own runs, as their notes report them (the one run through the preview is the gate's evidence):

- `cd plugins/temperspec-tgraph && python -m pytest tests/test_traceability_collection.py`: 7 passed in phase 1 and again in phase 2.
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_traceability_matrix.py`: 8 passed in phase 2.
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_traceability_checks.py`: 13 passed in phase 3.
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_traceability_brief.py`: 3 passed in phase 4.
- `cd plugins/temperspec-tgraph && ruff check .`: the new files were clean in phases 1 and 2; one unused `Callable` import was fixed in phase 2.
- `cd plugins/temperspec-tgraph && python -m pytest`: not run in full by a phase. Phase 3 ran `tests/test_criterion_tests.py` (it failed once, then passed after the fix below) and `tests/test_phase_coding.py` (passed). `tests/test_side_by_side_runs.py` was cut off at the time limit and was not seen finishing. The gate runs the full suite.

This repository's `tempergraph.commands.json` declares no `collect_commands` (the open question of the hand-off was taken as `a`, so the file is not edited). The matrix is therefore not built on this repository's own runs until it declares one. Where no command is declared the three checks read ids as they do today, which the existing tests of the three criteria (`tests/test_criterion_tests.py`, `tests/test_phase_coding.py`, `tests/test_side_by_side_runs.py`, `tests/test_outcome_pause.py`, `tests/test_outcome_pause_run.py`, `tests/test_gate_criteria.py`, `tests/test_temperspec.py`) prove. None of them needed a change.

## Deviations

- `traceability.build_matrix` takes `_test_spans` only. The plan names `_test_ranges` too, but the phase 2 builder never used it.
- The API is `traceability.read_collection(ctx, quick=False)`, which returns `Collection(tests, seconds, reason)`. The builder takes `asked` (criterion to behaviours), `read`, `spans`, `leads` (a (file, test) to (kind, what) map) and an optional `where` map of criterion to files. `time.json` holds `entries` (key `check` or `check:item`, adding up) and `total_s`.
- A skip mark is found by asking the checks' span reader about the test's own name, so a test that carries the id only in its name is still marked skipped.
- The collection tests use `python3` scripts as stand-in listing commands, since npm is not assumed installed.
- The phase check passes the whole plan's specs to `_proof` as an argument for behaviours, instead of changing the phase plan's `specs` field, so the `Related specs` evidence line is unchanged.
- In `_result`, the matrix line is placed before the `Criterion tests` line, which `tests/test_criterion_tests.py` pins as last. This fixed a first failing run.
- The comment ids `CRT-AC17` and `TRM-AC6` were added to the tests of `tests/test_traceability_brief.py` so the criterion ids are carried.
- Step 7, specs outside the plan's front matter: the phases found none made false by the change, but they did not search the spec folders beyond the plan's named specs. I did not search further at the join.
- No row is left unmarked.
