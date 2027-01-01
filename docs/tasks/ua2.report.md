# Code report: ua2

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_cause_analysis.py::test_a_sub_cause_that_does_not_pair_is_left_out_and_named_can_ac15_can_ac16` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_cause_analysis_diagnosis.py::test_a_sub_cause_that_does_not_pair_is_left_out_not_refused_cad_ac7` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_cause_analysis_cli.py::test_analyses_counts_by_cause_kind_cad_ac5` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_proposer_brief.py::test_a_recorded_record_that_names_sub_causes_left_out_is_offered_as_any_pbr_ac9` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_cause_analysis_diagnosis.py::test_a_cause_pair_fault_with_an_unpaired_sub_cause_is_skipped_cad_ac6` |
| AC 6 | done | No single test enters through a public entry point for it, because the criterion is the list of model-free tests itself, and its four cases are carried by the tests of rows AC 1 (one unpaired sub-cause, and every sub-cause unpaired), AC 5 (the main place and remedy class that do not pair, refused `pair`) and AC 3 (the count). |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_cause_analysis_diagnosis.py::test_every_cad_criterion_is_carried_and_specs_fit_cad_ac1_to_ac5` |

## Verification

- The plan's three commands (`cd plugins/tempergraph/engine && python -m pytest -n 0 <32 test files>`, `ruff check src tests`, `mypy`) are run once through the preview at the end; the result is the gate's evidence.
- Phase 1: `tests/test_cause_analysis.py` and `tests/test_cause_analysis_diagnosis.py` passed (35 tests).
- Phase 2: `tests/test_cause_analysis_cli.py` passed (9 tests).
- Phase 3: `tests/test_proposer_brief.py`, `tests/test_release_content.py` and `tests/test_improving_guide_reports.py` passed.

## Deviations

- None from the plan's rows. All rows 1.1-3.3 are marked and the plan's status is `completed`.
- In the join I changed one word in a file a row names: the docstring of `test_every_cad_criterion_is_carried_and_specs_fit_cad_ac1_to_ac5` now says `AC 7` (it said `AC 8`, from an earlier task), so the test carries this task's AC 7.
- After the gate's review I extended `tests/test_cause_analysis_diagnosis.py` (a file row 1.1 names): a new test, `test_improve_show_prints_the_sub_cause_left_out_cad_ac6`, runs `improve analyse` then `improve show` and asserts the printed `sub_causes_left_out` entry (and an empty list when all sub-causes pair); the CAD-AC7 test now plants the marker as the remedy class of a left-out sub-cause and asserts `remedy_class` null and the marker in no part of the record, plus the `request`/`flow` entry. That file passed alone (8 tests) and `ruff check src tests` passed.
- Phase notes said: the new tests were not run against the base commit to see them fail (guard row 3.1 passes at the base by design), and the step-7 search of specs outside the plan's front matter was not done beyond the plan's specs. `contracts.spec.md` was searched by discovery (no document of CON-B14 names `improve analyses`).
- Step 7 (specs outside the plan's front matter): no spec found made false; `proposer_brief.py` is unchanged and PBR-B12 already holds.
