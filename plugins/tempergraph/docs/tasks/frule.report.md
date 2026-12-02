# Code report: frule

## Verification

The phases' own runs (plain commands, from `plugins/tempergraph/engine`):

- Phase 1: `tests/test_friction_causes.py`, `tests/test_answer_findings.py` and `tests/test_improve.py` together (`-n 0`); the class assertions failed before the change to `causes.py`, and they were run again after it.
- Phase 2: the seven fixture files (`test_loop_child.py`, `test_filing.py`, `test_friction_base_rate.py`, `test_review_corroboration.py`, `test_cause_bindings_run.py`, `test_pause_findings_at_final_exit.py`, `test_pause_hand_on.py`) in one call: all passed.
- Phase 3: `tests/test_filing.py` and `tests/test_dry_run_matches_filing.py`: passed.
- Phase 4: `tests/test_loop_summary.py`: 21 passed.
- Phase 5: `tests/test_friction_replay.py` (`-n 0`): 5 passed.
- Phase 6: a docs row; no test file named.

The plan's verification commands were run once, through the engine's check preview, after the plan was marked completed and this report written:

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_friction_causes.py tests/test_answer_findings.py tests/test_improve.py tests/test_filing.py tests/test_answer_filing.py tests/test_friction_base_rate.py tests/test_friction_replay.py tests/test_loop_child.py tests/test_loop_summary.py tests/test_dry_run_matches_filing.py tests/test_pause_findings_at_final_exit.py tests/test_pause_hand_on.py tests/test_review_corroboration.py tests/test_cause_bindings_run.py tests/test_loop_issues.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

The result of that preview is the gate's evidence; the gate runs the commands itself.

Specs read for step 7 (beyond the plan's front matter): none found outside it. A search of the spec folders for `held_back`, `no_failing_thing`, `loop_budget_spent`, `trip_back` and `answer_overrode:environment` finds them only in `friction-filing-decisions.spec.md`, `friction-causes.spec.md` and `loop-summary-and-review-retries.spec.md`, all in the plan's front matter. No spec is made false by the change.

## Deviations

- Phase 1: two tests of `tests/test_answer_findings.py` that row 1.4 does not name (`test_frc_ac14_a_person_deciding_leaves_answer_overrode_a_fault` and `test_frc_ac14_one_agent_session_leaves_agent_decided_designed_and_the_override_a_fault`) pinned `answer_overrode:environment` as `fault`; their assertions now say `designed` (FRC-B14) and the second is renamed. Case (e) of row 1.2 calls `derive` on hand-built records, not through `go`.
- Phase 3: row 3.4's tests were written before `filing.py` changed, but were not run failing first. `decide` calls a new helper `_judged` (the old friction logic, moved unchanged) and a new constant `NAMING_CAUSES` holds the cause codes that name a failing thing.
- Phase 4: rows 4.1 and 4.2 were already marked from an earlier visit; this visit changed only `test_loop_summary.py`. The `child.process` test uses a custom judge reply (0.9 for `slow_step`, 0.5 for the others), because one confidence cannot leave both `below_count` and `no_failing_thing`.
- Phase 5: the plan lists six cases but expects four `designed` and one filed; the "finding that names a criterion at one unit" is read as the `judge_blocked:c-b` finding, not a sixth finding.
- Phase 2: `test_friction_replay.py` and `test_loop_issues.py` were not rerun in the last visit of that phase; Phase 5 ran the former.
- After the gate's first run (full suite and the targeted command failed), two more test changes that no row names, both so the fixture finding names a unit and a failing thing (FFD-B17, FFD-AC17): `tests/test_pause_findings_at_final_exit.py` (`test_an_issue_and_a_comment_are_built_from_the_paused_segment` and `test_an_issue_shows_the_pauses_reason_when_no_facts_row_was_made` now call `name_a_failing_thing` after `finish`; row 2.6's helper) and `plugins/temperspec-tgraph/tests/test_loop_filing_hold.py` (a new helper `_name_a_failing_thing` writes `failed` onto the thread's findings before the loop child drains; the file is a package test the engine suite runs through `tests/test_workflow_packages.py`, and its fixture findings, a failed phase gate, named no failing thing). Run alone after the change: `test_pause_findings_at_final_exit.py` 25 passed, `test_loop_filing_hold.py` 9 passed. No assertion was changed.
- After the gate's second run (full suite: 2 failed), two more test changes that no row names, both so the fixture finding names a failing thing (FFD-B17, FFD-AC17): `tests/test_operator_reason.py` (`test_an_issue_shows_the_reason_in_its_facts_line` calls `name_a_failing_thing`, imported from `test_pause_findings_at_final_exit.py`, after the resume) and `tests/test_judge_read_share_privacy.py` (the finding passed to `decide` gets `failed: ["c-fixture"]`). Run alone after the change: both files, 14 passed. No assertion was changed. Besides these, a sweep of the other test files that drain the loop child or file findings (28 files) found no other failure.
- Every row is marked; none was left unmarked.
