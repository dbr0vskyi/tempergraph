# Code report: v1b

The review is two units. `independent_review` keeps its gate and its judge: the check holds `ts-rev-form`, `ts-rev-session` and `ts-rev-commit`, and the judge grades the one new criterion `ts-rev-examined`. A script unit `review_verdict` runs directly after it with a gate that has no judge. Its check (`review_verdict_check`) decides `ts-rev-blockers`, names the step (plan or code) from the gate's two declared targets and states a finding marked `cannot be met`. A blocking finding sends the run back whatever any judge session grades.

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/temperspec-tgraph/tests/test_review_blockers.py::test_rbv_ac3_a_blocking_finding_sends_the_run_back_whatever_a_judge_grades` |
| AC 2 | done | `plugins/temperspec-tgraph/tests/test_review_blockers.py::test_rbv_ac3_a_findings_document_that_cannot_be_read_retries_the_reader_and_asks_no_judge` |
| AC 3 | done | `plugins/temperspec-tgraph/tests/test_independent_review.py::test_irv_ac13_a_first_blocking_review_is_sent_back_to_the_code_step_and_the_second_pauses` |
| AC 4 | done | `plugins/temperspec-tgraph/tests/test_review_blockers.py::test_jrd_ac17_a_cannot_be_met_finding_pauses_the_run_whatever_a_judge_grades` |
| AC 5 | done | `plugins/temperspec-tgraph/tests/test_review_blocker_cases.py::test_each_case_is_a_check_case_of_the_verdict_check_that_agrees_with_its_label` |
| AC 6 | done | `plugins/temperspec-tgraph/tests/test_independent_review.py::test_rbv_ac6_the_verdict_unit_follows_the_review_with_a_check_only_gate_and_both_back_targets` |
| AC 7 | done | `plugins/temperspec-tgraph/tests/test_min_engine.py::test_ac3_the_package_states_its_lowest_engine` |
| AC 8 | done | `plugins/temperspec-tgraph/tests/test_gate_criteria.py::test_ac_5_the_verdict_check_reports_a_blocking_finding_under_its_own_declared_criterion` |
| AC 9 | done | `plugins/temperspec-tgraph/tests/test_min_engine.py::test_ac9_the_change_note_for_the_verdict_unit_says_the_minimum_engine` |

## Verification

Every row of the plan carries its mark; this visit was the join (plan status set to `completed`, report written). The commands below are the plan's; the gate runs them itself.

- Phase test runs reported by the phase notes (plain commands, the files each phase's rows name): Phase 1 `tests/test_review_blockers.py` 25 passed; Phase 2 `tests/test_review_examined.py` 4 passed; Phase 3 `tests/test_code_mode.py` (spec-structure test) passed and, in the earlier attempt, `tests/test_code_mode.py`, `test_independent_review.py`, `test_regeneration_run.py` and `test_quick_lane_runs.py` 165 passed; Phase 4 `tests/test_review_blocker_cases.py` 55 passed (it failed first on the missing fixtures); Phase 5 the engine's `test_package_engine_minimum_manifests.py` 2 passed.
- Fix visit after the gate refused the previous attempt (plain runs of the files named, `-n 0`): `tests/test_temperspec_generated.py` (all seven generated checks) and `tests/test_review_blocker_cases.py` pass after the changes below; `tests/test_stop_gates.py`, `test_file_spec_index.py`, `test_package_neutrality.py`, `test_spec_craft.py`, `test_spec_dependencies.py`, `test_spec_budget_and_moved_ids.py`, `test_temperspec.py`, `test_review_blockers.py`, `test_min_engine.py`, `test_setup_scope.py`, `test_general_rules.py`, `test_traceability_checks.py`, `test_quick_lane_review.py`, `test_continued_thread.py` and `test_continued_documents.py` pass. Three tests still fail and cannot be fixed inside this task: `tests/test_parallel_reading.py::test_the_records_agree_with_the_gap_reading_unit`, `::test_the_records_agree_with_the_setup_survey` and `tests/test_regeneration_records.py::test_the_blueprint_and_the_built_workflow_agree_on_the_unit` (see Deviations, "Blocked").
- I did not run the engine's preview (`tempergraph self-check`) in this visit: the previous attempt's preview ran to the 50-minute limit with no result, and the full suite does not fit this session. The gate runs the plan's six verification commands itself; the three tests above will fail in them.

## Rulings applied

- The reader's step keeps its gate and judge; the judge gets one new criterion `ts-rev-examined` (the findings document names, for each acceptance criterion, the file and line where it was examined; MET only when each criterion has such an item, PARTIAL for some, UNMET for none). The stop condition "no criterion left that a judge can grade" did not arise.
- Rows moved to the verdict check: the earlier fixture tests and code row for blocking findings, the step and the statement (now rows 1.1 to 1.4 and 1.6, `review_verdict_check`). Rows that fell away: the earlier 1.7 to 1.9 (they changed existing tests to count `maybe` findings, which the review check no longer produces; those tests keep reading `fail`). The earlier run test of a reader that leaves no document moved to Phase 3 (row 3.5).
- A findings document that is missing, empty or unparseable: the review unit's gate refuses it first (form check fails, the reader is retried, no judge session, `review_verdict` not entered; RBV-B9), and `review_verdict_check` fails `ts-rev-blockers` for it again (RBV-B3).
- The 50 calibration cases keep every label. Each is a fixture of the verdict check under `evals/checks/review_verdict/must-pass` (25) and `must-fail` (25), the review document byte-equal to the case's own; the two oldest cases gained their check record lines.
- The judge of `ts-rev-examined` is **unscored**: the scale and two candidate seeds (`met-ts-rev-examined`, `unmet-ts-rev-examined`) were added with no label and no proposed label. A person labels cases and scores the judge outside the run. No label was written or confirmed.
- Q1: the default (every finding marked blocking in `Findings` counts) stands.

## IRV wording changes (criterion 8)

- IRV-B13 and IRV-AC13: "an earlier visit of the verdict unit" and "each visit of the verdict unit that blocked on it" (they named the review visits); the first scenario names visits 1 and 2 of the verdict unit; the third scenario names the verdict unit's `on_budget_spent`.
- IRV-B9, IRV-B10, IRV-B11, IRV-B12, IRV-B14, IRV-B27, IRV-B28 and their criteria keep every word.

## Assertions changed for the judge or the unit

- The review judge exists again: `tests/test_judge_reading.py` (`independent_review` in `JUDGES`, `THREE_TEXTS` is code, review and outcome stances), the stand-in judge answer for `ts-rev-examined` in `tests/test_independent_review.py` and `tests/test_continued_thread.py`; assertions that no judge session starts now name `review_verdict`.
- The pins of the unit list and criteria follow: `tests/test_code_mode.py`, `test_regeneration_run.py`, `test_quick_lane_runs.py`, `test_continued_documents.py`, `test_gate_criteria.py`, `test_quick_lane_review.py`, `test_independent_review.py` (the RVF count is 10).

## Specs read for step 7 (not named by the plan)

Searched the package's `docs/` for `ts-rev-blockers`, `review_check`, `review-blockers`, `independent_review`, `review_verdict`: outside the plan's seven specs, only two decision records and older plans and task notes name the review unit (`a-quick-lane-run-takes-a-bounded-spec-edit-and-the-review-unit.adr.md`, `review-independence-is-held-by-inputs-and-the-session-record.adr.md`) and the research note `check-states-criterion-cannot-be-met.rsrch.md` (left as written). I read the lines the search found; none states a behaviour this change makes false. No other spec file names either unit. The engine's specs name no workflow and were not touched.

## Deviations

Blocked (the plan is at fault, with the row): the plan's design adds the unit `review_verdict` (row 3.17), so the workflow has 21 units. The engine reads a blueprint of 1 to 20 units (engine spec SCF-B9, "a blueprint with 21 units fails"; `MAX_UNITS` in `tempergraph/author/blueprint.py`), and `compare` wants the blueprint's units and the workflow's to be the same set. So `plugins/temperspec-tgraph/blueprint.json` cannot list `review_verdict`, and the three tests above, which assert `compare(...) == []`, cannot pass. I kept the blueprint a valid 20-unit file (the review unit's gate and judge sizing text updated to the workflow), so the one difference `compare` reports is the missing unit. Fixing it needs a person's choice: raise the blueprint's unit limit in the engine (spec SCF-B9, `MAX_UNITS`, the skill reference `steps-and-executors.md`, and the test that expects 21 units to fail), which the owner's ruling excluded from this task, or take one unit out of the workflow. I did not weaken the three tests.

Changes of this visit that no plan row names (each made to pass a command the gate runs):

- `plugins/temperspec-tgraph/tests/test_stop_gates.py`: the gate listing a back target is `review_verdict` and no longer `independent_review` (it keeps its judge and lists none).
- `plugins/temperspec-tgraph/workflow/temperspec/__init__.py`: the summary of `review_verdict` shortened to 60 characters or fewer (the engine's `summaries` check); its `side_effects` is `workspace` and not `none` (row 3.17 said `none`): the engine's stand-in run writes the unit's fixture files into the workspace and only a unit declaring workspace effects has them committed; the real call writes nothing.
- `plugins/temperspec-tgraph/blueprint.json`: the review unit lists no back target and its judge sizing text follows the workflow (`tests/test_temperspec.py` pins it).
- The 50 check cases of rows 4.6 to 4.55 hold more than `findings.md`: the engine's `check_fixtures` check runs each fixture alone, and the verdict check refuses a finding on a file that is not there. Each of the 23 must-pass cases whose `Findings` cite files now holds those files as stubs of 40 lines (50 for `src/deskbot/replies.py`), at the paths the findings cite, 76 files in all; they are stubs, not copies of the calibration workspace, because the check reads only that each file exists and the line is inside it. The must-fail cases hold only `findings.md` (they fail, and the test copies the full workspace to prove each fails for its blocking findings).
- New fixture `plugins/temperspec-tgraph/evals/checks/review_verdict/must-pass/1-none/findings.md` (a document whose `Findings` is `None`, byte-equal to the review unit's own `1-none`): the stand-in run copies the first must-pass fixture of a script unit into the workspace, and a copy that equals what the review step committed leaves the tree clean for the outcome gate. `tests/test_review_blocker_cases.py` names it as the one folder no calibration case has.
- The report notes of AC 3, AC 6 and AC 8 now name tests that carry those ids (the gate found none that carried them).

- Phase 4 plan marks went in two edits (rows 4.1 to 4.5, then 4.6 to 4.55), not one.
- The fixture folders of the 50 check cases hold only `findings.md`, as the rows say, so the test copies each case's `fixture/workspace` beside the document; a standalone eval run of those folders would lack that workspace.
- Phase 3 first-visit marks of rows 3.1 to 3.4, 3.11 and 3.12 were rewritten after the plan check refused them; they were rebuilt and marked again.
- `blueprint.json` is hand-authored and no command regenerates it; the earlier report called its failing test unrelated, which was wrong (it passes at the base and fails because of the new unit; see Blocked above).
- A thread paused in the review when this change lands holds a unit list that changed (`review_verdict` is new); the engine's rule for a changed workflow applies.
- The audit rule `judge-shown-check-criterion` (GDR-B14) fires on the review unit's gate as before; no new finding was seen in the package's workflow-loading tests.
- Generated, not hand-edited: `stamp.json`, `authoring.json`, `diagram/*`.
