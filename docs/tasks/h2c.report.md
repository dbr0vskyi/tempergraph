# Code report: h2c

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_thread_continuation.py::test_every_record_of_a_continuation_holds_the_same_adjustment` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_continuation_outcome.py::test_a_left_out_criterion_is_listed_capped_and_counted` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_continuation_refusals.py::test_a_changed_task_is_refused_by_resume_rewind_and_rerun` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_rerun.py::test_a_rerun_of_a_thread_that_continues_none_writes_no_continuation_key` |

## Verification

The phases ran only the test files their rows name, as plain commands:

- Phase 1: `tests/test_thread_continuation.py` (21 passed), with `tests/test_cli.py`, `tests/test_contract_tables.py` and `tests/test_cli_help.py` (passed); ruff and mypy clean.
- Phase 2: `tests/test_thread_continuation.py` (26 passed); ruff clean on the changed files.
- Phase 3: `tests/test_continuation_outcome.py`, `tests/test_sinks.py`, `tests/test_outcome_record.py` (passed, `-n 0`); ruff clean. The tests were written first and failed on the missing `left_out` key.
- Phase 4: `tests/test_continuation_refusals.py` (38 passed, written first and seen failing).
- Phase 5: `tests/test_rerun.py` and `tests/test_criteria_stay_as_stated.py` (passed). The guide and changelog checks were not run, and no changelog test file exists.
- The plan's verification commands are run by the gate after the session; the step's one preview run through `tempergraph self-check` is the evidence of the step.

Specs read for step 7, beyond the plan's five: `plugins/tempergraph/docs/specs/run-events.spec.md`, `plugins/tempergraph/docs/specs/stop-document.spec.md`, `plugins/tempergraph/docs/specs/command-run-reuse.spec.md`, `plugins/tempergraph/docs/specs/published-run-rows.spec.md`. The matches in the last three share words ("left out", "leave_out") with the change and state nothing it makes false. `run-events.spec.md` lists the fields of `run_started` by example and not as a closed list, so the added conditional keys `continues` and `request_file_digest` contradict none of its behaviours. No behaviour was found false.

## Deviations

- The cause words of the refusals (`continues_none`, `continues_running`, `continues_self`, `no_entry`, `entry_invalid`, `label_repeated`, `too_many_entries`, `reason_missing`, `worktree_base_given`, `continues_no_branch`, `continues_branch_missing`, `continues_in_place`, `continues_missing`) are the code step's choice, since the plan names none.
- The self check runs before the existence check, so a thread named as its own gives `continues_self`.
- The test of row 1.1 reads the pull request base (`base_ref`, `base_branch`) from the checkpoint, because the run-log workspace record omits them.
- Row 1.1 shows the new thread running in place only through `--in-place`; the check-mode in-place refusal in `cmd_run` is untested.
- `rerun --from start` forks the empty first checkpoint, so the source's meta (`continues`, `request_file_digest`) was not copied as row 2.2 assumes. `rerun.py` has no row, so `_carry_continuation` was added in `runner.py` (row 2.2's file) to copy them from the source thread into the rerun's first input.
- In `test_continuation_outcome.py` the run goes through `run --continues` only, with no `resume` step as row 3.1 mentions: the shared fixture needs no pause, and the resume path of a continuation is covered by row 2.1's tests.
- In `test_continuation_refusals.py` the agent cases of `rerun` use `--as-agent` without `--reason`, since `rerun` has no `--reason` option. The test of the pinned engine is weak, because its fixture has no pin.
- The guide and changelog checks were not run.
- The preview failed on two commands, both fixed in files no row names: the import block of `tests/test_continuation_refusals.py` lacked a blank line (ruff `I001`), and `plugins/tempergraph/docs/specs/README.md` held no line for `thread-continuation.spec.md`, which `tests/test_spec_form.py::test_the_overview_names_every_spec` (OVR-AC2) needs. The plan says the index rows are generated, but no declared command generates them, so the plan is at fault there; one index line was added by hand.
- After the gate refused the report for AC 1 to AC 3 (no test carried the criterion's own id), the tests that prove them now carry `AC 1`, `AC 2` and `AC 3` in their comments beside the spec ids; only comments changed in the three test files.
- Existing tests that pin a closed key list of a row or sink row: none needed a change; the new key is added only when present, and the existing closed-key assertions of `tests/test_sinks.py` stay as they are.
- Review note of the plan, left for the next discovery visit: the wording of CST-B25 ("built by the function of CST-B9").
