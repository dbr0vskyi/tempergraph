# Review: t1b

## Findings

1. `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py:39` not blocking: the `STATES` tuple of proposal states does not list `not_comparable`, though a proposal now takes that state (PRP-B13 was reworded to "the decision of its last trial"); nothing reads the tuple today, so no result is wrong, but the list is now stale
2. `plugins/tempergraph/engine/src/tempergraph/improve/trials.py:351` not blocking: when `_judge_ready` returns "unscored" (calibration could not be read), the message points at `labels grades <workflow>`, which does not show that condition, so the refusal does not name the free command that does
3. `plugins/tempergraph/engine/src/tempergraph/improve/trials.py:336` not blocking: `cal.judged_gates(spec)` now runs for every trial, including one on an explicit `run_cost` or a grader proposal, where the result is not needed; an error in `with_outcome` would newly break those trials
4. `plugins/tempergraph/engine/tests/test_proposals.py:509` not blocking: criterion 5 asks for the existing tests unchanged, but `test_a_trial_decides_on_paired_cases`, `test_in_sample_case_is_reported_apart` and two tests in `test_loop_issues.py` now patch `judged_gates` to keep the old default target, so the old default on a judged gate is no longer proven by an unchanged test
