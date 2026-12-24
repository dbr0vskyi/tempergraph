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

- After the review's three blocking findings: `tests/test_step_case_no_judge.py`, `tests/test_step_case_assertions.py`, `tests/test_step_case_expected_end.py` and `tests/test_contest_run.py`: 47 passed. The new tests for the script unit's stale result and the two contest assertions failed before the code change. `tests/test_outside_neutral.py`, `tests/test_shell_skills.py`, `tests/test_step_case_artifacts.py`, `tests/test_step_case_mapped_item.py` and `tests/test_eval_unit_filter.py`: 74 passed.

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
- Review finding 1: no plan row named a spec for the suite status of an `infra_failed` trial, so `eval-suites.spec.md` gained EVS-B40 and EVS-AC22, and the test of that status now reads it through `suites.report`.
- Review finding 2: a script unit's binding now holds the workflow version id with its content digest, not the declared version. `eval-step-cases.spec.md` gained STC-B16 and STC-AC17. A script file that `run` names enters that digest only when the package declares it in `step_files` or it is Python under `workflow/` (VER-B15).
- Review finding 3: the trial now keeps what each contest slot returned and reads `value` assertions on the picked slot's (`run/nodes.py`). STC-B13 says so, with the new criterion STC-AC18.
- The change note's `proof` also lists STC-AC17, STC-AC18 and EVS-AC22.
