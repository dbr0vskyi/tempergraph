# Code report: st2

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_step_case_artifacts.py::test_a_check_reads_an_earlier_units_file_given_as_its_artifact` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_step_case_artifacts.py::test_a_check_reads_an_earlier_units_file_given_as_its_artifact` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_step_case_expected_end.py::test_back_is_met_by_the_gates_send_back` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_step_case_assertions.py::test_an_assertion_reads_a_value_the_step_returned` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_eval_unit_filter.py::test_one_units_cases_run_alone_and_the_record_says_so` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_step_case_no_judge.py::test_a_script_unit_with_no_judge_is_graded_by_code` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_step_case_no_judge.py::test_a_judged_case_with_no_new_field_keeps_its_row` |
| AC 8 | done | `plugins/tempergraph/engine/tests/test_step_case_artifacts.py::test_an_artifact_no_run_could_hold_lists_the_case_invalid` |
| AC 9 | done | `plugins/tempergraph/engine/tests/test_eval_unit_filter.py::test_one_units_cases_run_alone_and_the_record_says_so` |

## Verification

What the step's own runs of single test files showed, each from `plugins/tempergraph/engine`:

- Phase 1: `tests/test_step_case_artifacts.py` and `tests/test_step_case_mapped_item.py`: 29 passed.
- Phase 2: the step-case files for artifacts, mapped item, expected end, assertions and no judge: 63 passed.
- Phase 3: `tests/test_eval_unit_filter.py` (3 passed), `tests/test_shell_skills.py` (passed), `ruff check` on the changed Python files.
- Final join: `tests/test_step_case_artifacts.py` and `tests/test_step_case_assertions.py`: 25 passed.
- After the review's finding on STC-AC12 and STC-AC15: `tests/test_step_case_expected_end.py` and `tests/test_step_case_no_judge.py`: 30 passed. The STC-AC12 test now asserts that no upstream claim is offered at all, and new cases cover a gate with a fallback and a trial refused at its start.

The plan's verification commands are run once, through the preview, after this report is written; the gate's run is the evidence:

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_package_neutrality.py tests/test_step_cases.py`
- `cd site && python -m pytest`
- `python .github/check-versions.py --base origin/main --head HEAD`

## Specs checked outside the plan

`step-level-trials`, `step-trial-evidence`, `trial-case-intake-and-review`, `trial-targets` and `plugin-shell` (under `plugins/tempergraph/docs/specs/`), at their lines on step cases, step trials and `evals run`: no behaviour found that the change makes false.

## Deviations

- The `trial` helper in `test_step_case_artifacts.py` and `test_step_case_assertions.py` now runs the case through `suites.run`, which `evals run` calls, instead of handing `run_step_trial` an already-read case, so that the tests named for AC 2 and AC 4 start at a public entry point. No assertion changed.
