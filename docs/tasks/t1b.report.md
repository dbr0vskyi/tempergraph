# Code report: t1b

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_trial_comparability.py::test_a_grader_trial_that_lists_a_case_is_not_comparable_whatever_its_pairs_show` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_trial_comparability.py::test_the_verdict_and_its_count_are_shown_where_a_verdict_shows_and_no_case_is` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_proposals.py::test_first_pass_yield_of_a_judged_gate_waits_for_its_judge` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_proposals.py::test_a_trial_with_no_target_takes_the_default_of_its_proposal` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_proposals.py::test_a_trial_decides_on_paired_cases` |

## Verification

- `cd plugins/tempergraph/engine && python -m pytest`: not run by the session; the preview or the gate runs it. The phases' own runs: phase 1 ran `test_trial_comparability.py`, `test_grader_trial_case_set.py` and `test_unscorable_counts.py` (17 passed); phase 2 ran `test_proposals.py`, `test_loop_issues.py`, `test_report_results.py` and `test_loop_text_matrix.py` (all passed); phase 3 ran `test_release_content.py` (passed).
- `cd plugins/tempergraph/engine && ruff check src tests`: the first preview of the join found one import-order error (I001) in the helper `trialled` of `tests/test_loop_issues.py` (row 2.6); the import was moved into sorted order and ruff then reported "All checks passed!". `tests/test_loop_issues.py` passed after the fix (47 tests).
- `cd plugins/tempergraph/engine && mypy`: not run by any phase; the preview gives the result.

Specs read at the join for readers the plan does not name: `workflow-lessons.spec.md` (LSN-B4 takes the default target of TGT-B4 and retires on `not_shown` or `shown_better`; the new default and the new word make it no less true). A search of the engine source for the decision words finds `autonomy.py` (opens on `shown_better` only), `proposals.py` (`open_pr` accepts `shown_better` and `drafted` only) and `loop_report.py`, all as the plan says.

## Deviations

- None against the plan's design or rows. All 17 rows were built and marked by the three phases; this visit set the plan's status to `completed` and wrote this report.
- Phase 2 wrote its three new tests (TGT-AC1 to TGT-AC4) before the `trials.py` change but did not run them against the base, so the session did not see them fail first.
- Phase notes: phases 1 and 2 did not run the full suite or mypy, and phase 3 did not search the spec folders; the join's search is above.
