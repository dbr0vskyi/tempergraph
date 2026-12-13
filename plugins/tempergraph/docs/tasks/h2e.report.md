# Code report: h2e

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_repeated_block_pause.py::test_rbp_ac1_a_second_block_on_one_criterion_pauses_instead_of_going_back` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_criterion_cannot_be_met.py::test_cnm_ac2_statements_are_kept_one_scrubbed_line_each` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_criteria_stay_as_stated.py::test_crs_ac3_an_answer_changes_no_criterion` |

## Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_repeated_block_pause.py`: phase 2 and 3 runs passed (18 tests at the phase 2 visit; the file also holds the RBP-AC6 tests of phase 3).
- `cd plugins/tempergraph/engine && python -m pytest tests/test_criterion_cannot_be_met.py`: passed, 12 tests at phase 1; the CNM-AC5 to CNM-AC7 tests of phase 3 were added to it and ran with `-n 0`.
- `cd plugins/tempergraph/engine && python -m pytest tests/test_criteria_stay_as_stated.py`: passed, 10 tests (phase 4).
- `tests/test_loop_report_closed_sets.py` and `tests/test_release_content.py` passed in phases 3 and 5.
- `cd plugins/tempergraph/engine && python -m pytest`, `ruff check src tests` and `mypy`: run by the gate after the session through the preview; the phases did not run them (phase 3 notes that ruff and mypy were not run).

## Deviations

- Row 2.6 (`tests/test_friction_causes.py`): `chain()` takes `second=False`, because other tests give one-row judge answers; the three named fixtures (`test_frc_ac20_a_spent_loop_budget_and_a_spent_retry_budget_are_faults`, `test_frc_ac20_a_spent_loop_budget_leaves_no_retries_spent_at_no_unit`, `test_frc_ac2_a_stop_after_two_trips_back_counts_them`) use `second=True`, so their second BACK blocks on `c-review-b`. Reason: a second block on `c-review` now pauses with `block_repeat`, not at the spent loop budget.
- Row 2.8 (`tests/test_filing_rule_from_runs.py`): `judge_blocked:c-review` counts 1 (not 2) and 4 issues are filed, because the second BACK blocks on the second criterion.
- Row 2.9 (`tests/test_attempt_cap.py`): `test_the_exit_at_the_cap_says_what_repeated` was also changed, for the same reason as `test_two_units_that_send_each_other_back_stop_at_the_cap`.
- Row 2.5 (`tests/test_gate_back.py`): the script gate declares no criteria, so the other tests passed unchanged; only the c-a to c-b edit of the planned two tests was made.
- Row 2.3: one test added beyond the row text, `test_rbp_ac4_proceed_takes_no_block_away_from_a_later_return_to_the_unit`, with a third unit `ship` whose gate goes BACK to `draft`, so the run returns to `review` after `proceed`.
- Rows 3.4 to 3.6: the `pause` log record gets `question` for `cannot_be_met`, and the detail and stop document read `block_repeat`, `cannot_be_met` and `question` from it. The block_repeat canary test checks the pause block and repeat lines only, because the existing "unmet criteria" list prints ids unscrubbed (not part of this work). The approval "no key" tests use hand-built models (a stop-document model and a detail pause block fixture), since no producer writes an approval pause with these keys.
- Row 4.1: the stand-in executor has no read-only guard, so the review step's write is not refused; the test shows that no prompt, record or digest holds the change. No fixture found a route that changes a criterion, so no engine file changed for CRS and no code row applies. The review step of the fixture (`review_h`) also writes a changed-criterion file and ends with the leave-out line.
- Row 5.4: the `line` of entry `E0.12.0-30` was shortened to under 25 words, which `tests/test_release_content.py` requires.
- Row 5.3: this visit also added the `cannot_be_met` statement to the `judgement` row (line 8) of `judge-and-gate.md`; the bullet under Reading a verdict was already there. Row 5.1: the two guide rows sit directly after the `unread_place` row.
- Specs outside the plan's front matter that the engine files touch were searched in the phases (FRC-B19, FRC-B20, FRC-AC19, FRC-AC20 opened in the plan); none was found false. The step 7 search of phase 3 was not done in that phase and no spec outside the plan was read for it.
- Not in the plan: `plugins/temperspec-tgraph/tests/test_regeneration_run.py`. The preview's full suite run found two failures there (`test_rgf_ac6_a_second_failure_...` and `test_rgf_ac6_a_second_failing_pass_...`, run through the engine's `tests/test_workflow_packages.py`): a regeneration that fails twice is a second block on its one criterion, so the pause is now `escalation` with reason `block_repeat`, where the tests pinned kind `budget`. Both tests now expect that kind and reason and keep every other assertion (two code sessions, two passes started and no third, the findings left, the workspace put back); their names say `repeated_block` for `kind_budget`. RGF-B7 and its criterion say only that the run pauses and lists the findings left, so the spec stays true and is not edited. The two tests pass alone (`cd plugins/temperspec-tgraph && python -m pytest tests/test_regeneration_run.py -k test_rgf_ac6_a_second`). The same preview showed no other failure of the suite.
- Not in the plan: `plugins/temperspec-tgraph/tests/test_independent_review.py`. The gate's full suite failed on `test_package_own_tests_pass[temperspec-tgraph/test_independent_review.py]` (`test_irv_ac13_a_second_blocking_review_pauses_and_shows_the_blocking_findings_left`): the second blocking review is a second block on the review's one criterion, so the pause is `escalation` with reason `block_repeat`, where the test pinned kind `budget`. The test now expects that kind and reason and keeps the assertions on the findings shown. IRV-B13 says only that the run pauses and shows the blocking findings left, so the spec stays true. The test passes alone. `test_phase_coding.py` also asserts kind `budget` (line 1074), but its pause is a phase defect budget, not a criterion block, and it passed at the gate.
- Rows of the report for AC 2 and AC 3 now name tests whose names carry `ac2` and `ac3` (the earlier notes named `test_cnm_ac3_...` and `test_crs_ac1_...`).
- The preview's first run was killed at the default 10-minute limit with no output, so it was started once more with the longest timeout; the second run gave the result above. The three per-criterion commands were left to the gate, and so were the full suite's re-run after this fix and the ruff and mypy results (the preview lists them as run, with no finding).
- No row is left unmarked.
