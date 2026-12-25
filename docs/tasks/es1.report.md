# Code report: es1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_suite_continuation.py::test_a_killed_step_suite_keeps_its_trials_and_reads_interrupted` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_suite_continuation.py::test_a_continued_run_runs_the_rest_under_one_cap_and_id` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_suite_continuation.py::test_each_finished_trial_and_session_writes_a_progress_line_in_the_text_form` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_measurement_reasons.py::test_each_session_of_a_scoring_is_kept_before_the_next_starts` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_seed_passes.py::test_a_pass_earned_before_a_kill_is_recorded_and_carried` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_seed_passes.py::test_one_wrong_pair_reads_misgraded_with_both_counts` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_case_workspaces.py::test_a_calibration_case_holds_the_installed_files` |
| AC 8 | done | `plugins/tempergraph/engine/tests/test_seed_passes.py::test_a_killed_grading_reads_interrupted` |
| AC 9 | done | The criterion is about the text of the spec documents, which no command or call of the engine reads, so its only test reads the spec files themselves. |

## Verification

The phases ran only their own test files, lint and types. No phase ran the whole suite. The preview of this step runs the plan's commands on the finished tree, and its result is not part of this report.

After the review, two tests were made to assert their whole criterion: the prune test of `test_measurement_reasons.py` now ages records that the engine writes and asserts their modes (LOS-AC8), and `test_seed_passes.py` gained a seed with two criteria, one graded otherwise (LVM-AC10). Those two files passed, 18 tests, and `ruff check src tests` was clean.

After the second review, the continuation of a `judge` suite run binds its judge to the executor the run's sessions run on, not to the one the workflow gives the gate (LVM-B11, `improve/suites.py`). The new test `test_a_rebound_alias_on_the_executor_a_judge_run_was_given_is_refused` failed before the change, and `test_suite_continuation.py` passed after it, 10 tests.

- `cd plugins/tempergraph/engine && python -m pytest`: not run by a phase. The test files of the phases passed when their phase ran them: `test_case_workspaces.py`, `test_measurement_reasons.py`, `test_suite_continuation.py`, `test_suite_trial_records.py`, `test_seed_passes.py`, `test_author_seed_cases.py`, `test_session_wait_cpu.py`, `test_measurement_specs.py` and `test_calibration.py`
- `cd plugins/tempergraph/engine && ruff check src tests`: clean where Phases 1, 2, 3 and 5 ran it, on the files or folders they named
- `cd plugins/tempergraph/engine && mypy`: clean in Phase 3; Phase 2 ran it before a last local-variable rename
- `python .github/check-versions.py --base origin/main --head HEAD`: passed in Phase 6; it does not see uncommitted edits
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_package_neutrality.py`: not run by a phase
- `cd site && python -m pytest`: not run by a phase

## Deviations

- Join step: the note of entry `E0.14.0-1` in `data/changelog/0.14.0.json` said "No behaviour of the engine changes." beside an entry that changes behaviour. It now says that raising the version changes no behaviour by itself. Row 6.11 asks only for the release summary and intro; the previous review named the line
- Phase 2: also ran `test_calibration.py` and `test_case_workspaces.py`, which its rows do not name
- Phase 3: a test kill is a `BaseException` from a stand-in session; `StepCase` gained `folder` and `run_workflow_trial` a `token`; a judge suite reuses one kept-reasons record across continuations (the keeper takes a measurement id); the `evals run` text line ends with the run id; a judge session's spend is written just after its reason record
- Phase 3: `finished_trials` and `row_key` were moved from `improve/suites.py` into `improve/measurements.py` to close row 3.8, behaviour unchanged
- Phase 4: `_clean_exits` in `improve/review.py` also skips `suite_trial` rows (row 4.8 names only `probation`; EVS-B41)
- Phase 4: `SuiteRun.spent()` is rounded to 6 places, so that per-session sums still reach a spent cap
- Phase 5: row 5.7 says no test calls `seeds`, but `test_case_workspaces.py` does; the new arguments are keyword-only with defaults, so the call still matches
- Phase 5: `SeedResult` gained `pairs`, `pairs_expected` and `pairs_otherwise`; the wording of the closing line for `partly_measured`, `misgraded`, `interrupted` and `not_measured` with a trial that ran was chosen in the phase
- Phase 6: the 0.14.0 release title and highlights were rewritten as well as the summary and intro
- Phase 6: the plan's status was set to `completed` by that phase

## Specs read beside those of the plan

Searched the spec folders for what the changed source files give to someone outside, and read the matching lines of `blueprint-and-scaffold`, `engine-cli`, `runs-without-a-final-exit`, `lost-runner-hand-over`, `session-review`, `artifact-lens`, `loop-cost-rules`, `improvement-proposals`, `promotion-check`, `lifecycle-and-evals`, `step-level-trials`, `feedback-and-judge-reliability`, `judge-evidence`, `judge-model-by-risk`, `workflow-authoring`, `calibration-case-intake` and `proposal-case-isolation`. None was found to be made false. Two readings are worth a look:

- SIL-B29 says a lost runner's hand-over starts the loop "under SIL-B1, SIL-B10 and SIL-B31". For a killed suite trial none starts, because its exit is not final (SIL-B9, EVS-B41)
- CLI-B14 lists the specs that own the `evals` verbs and does not link `live-measurements` (LVM-B4, `evals reasons`). The plan does not name `engine-cli.spec.md`, so it is not edited

## Seen and not changed

- Phase 1 reported that `package/loader.py:142` raises `AttributeError` on a unit with `gate=None`
- Noted by the second review and left as the plan designs them or outside its rows:
  - Kept files are pruned by age (LOS-B22), so a continued `judge` run's old `measurement.json` can be removed before its younger session records, which `evals reasons` then no longer finds
  - For a gate with several risk levels, `evals report` marks the gate partial without naming the level that lacks sessions (LVM-B8)
  - A workflow trial reads its changed files from the run's worktree, so a cleanup setting that removes the worktree at exit leaves none to keep (LVM-B17)
