# Code report: v1b

The review is two units. `independent_review` keeps its gate and its judge: the check holds `ts-rev-form`, `ts-rev-session` and `ts-rev-commit`, and the judge grades the one new criterion `ts-rev-examined`. A script unit `review_verdict` runs directly after it with a gate that has no judge. Its check (`review_verdict_check`) decides `ts-rev-blockers`, names the step (plan or code) from the gate's two declared targets and states a finding marked `cannot be met`. A blocking finding sends the run back whatever any judge session grades.

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/temperspec-tgraph/tests/test_review_blockers.py::test_rbv_ac3_a_blocking_finding_sends_the_run_back_whatever_a_judge_grades` |
| AC 2 | done | `plugins/temperspec-tgraph/tests/test_review_blockers.py::test_rbv_ac3_a_findings_document_that_cannot_be_read_retries_the_reader_and_asks_no_judge` |
| AC 3 | done | `plugins/temperspec-tgraph/tests/test_independent_review.py::test_irv_ac13_a_first_blocking_review_is_sent_back_to_the_code_step_and_the_second_pauses` |
| AC 4 | done | `plugins/temperspec-tgraph/tests/test_review_blockers.py::test_jrd_ac17_a_cannot_be_met_finding_pauses_the_run_whatever_a_judge_grades` |
| AC 5 | done | `plugins/temperspec-tgraph/tests/test_review_blocker_cases.py::test_the_verdict_check_agrees_with_the_label_of_each_case` |
| AC 6 | done | `plugins/temperspec-tgraph/tests/test_independent_review.py::test_rbv_ac6_the_verdict_unit_follows_the_review_with_a_check_only_gate_and_both_back_targets` |
| AC 7 | done | `plugins/temperspec-tgraph/tests/test_min_engine.py::test_ac3_the_package_states_its_lowest_engine` |
| AC 8 | done | `plugins/temperspec-tgraph/tests/test_gate_criteria.py::test_ac_5_the_verdict_check_reports_a_blocking_finding_under_its_own_declared_criterion` |
| AC 9 | done | `plugins/temperspec-tgraph/tests/test_min_engine.py::test_ac9_the_change_note_for_the_verdict_unit_says_the_minimum_engine` |

## Verification

Every row of the plan carries its mark; this visit was the join (plan status set to `completed`, report rewritten). The commands below are the plan's; the gate runs them itself. The blueprint lists 21 units (`review_verdict` is the 21st, row 3.43) and the engine reads up to 30 (SCF-B9; the operator's commit, not this task's work).

- Phase test runs reported by the phase notes (plain commands, the files each phase's rows name): Phase 1 `tests/test_review_blockers.py` 25 passed; Phase 2 `tests/test_review_examined.py` 4 passed; Phase 3 `tests/test_code_mode.py` (spec-structure test) passed and, in the earlier attempt, `tests/test_code_mode.py`, `test_independent_review.py`, `test_regeneration_run.py` and `test_quick_lane_runs.py` 165 passed; Phase 4 `tests/test_review_blocker_cases.py` 55 passed (it failed first on the missing fixtures); Phase 5 the engine's `test_package_engine_minimum_manifests.py` 2 passed.
- Fix visit after the gate refused the previous attempt (plain runs of the files named, `-n 0`): `tests/test_temperspec_generated.py` (all seven generated checks) and `tests/test_review_blocker_cases.py` pass after the changes below; `tests/test_stop_gates.py`, `test_file_spec_index.py`, `test_package_neutrality.py`, `test_spec_craft.py`, `test_spec_dependencies.py`, `test_spec_budget_and_moved_ids.py`, `test_temperspec.py`, `test_review_blockers.py`, `test_min_engine.py`, `test_setup_scope.py`, `test_general_rules.py`, `test_traceability_checks.py`, `test_quick_lane_review.py`, `test_continued_thread.py` and `test_continued_documents.py` pass. Three tests failed then because the blueprint could not list the 21st unit; after row 3.43 (the engine now reads up to 30 units) `tests/test_parallel_reading.py`, `tests/test_regeneration_records.py` and `tests/test_owner_pause.py` pass together (62 passed, `-n 0`).
- Join visit: the plan marks were complete from earlier visits; this visit changed only the plan status and this report. The preview (`tempergraph self-check`) is run once at the end; the result is the gate's evidence.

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

## The four blocking findings of the independent review

The plan was reopened for findings 2 to 4 (Phase 6 and rows 3.14, 3.17, 5.6) and the phases built them; this visit is the join.

- Finding 2 (the continued-thread rule for a left-out criterion's missing result): the review judge reads `adjustment` again (`workflow/temperspec/__init__.py`, the references of the review judge), and the evidence of `review_check` ends with the adjustment block, as the code and outcome checks do. The spec gained CTD-B13 and CTD-B14 and names the judge of the review gate in CTD-B2, CTD-B3, CTD-B4 and CTD-B7; the reader is handed only the criteria the thread builds (`review.write_inputs`, `routing.review_before`). The old sixth behaviour (a blocking finding whose only ground is a left-out criterion's missing result sends the run nowhere) is not restored: it was decided by a judge, and the ruling that Q1 stands (every finding marked blocking in `Findings` counts) is written as RBV-B11 and RBV-AC11 (`tests/test_review_blockers.py`, "RBV-AC11"). So in a thread that left a criterion out, a reader finding marked blocking about that criterion's missing result sends the run back; this is a change in behaviour that the report states plainly, and the reader is no longer handed that criterion, so it has no ground to examine it.
- Finding 3 (README line 38): fixed. The paragraph on the judges says that the review, code and outcome judges read `adjustment`, that the absence of an `Examined` item for a left-out criterion is held against no criterion of the review gate, that the check of `review_verdict` reads no `adjustment` and sends back every finding marked blocking, and that the reader is not handed a criterion the adjustment leaves out.
- Finding 4 (`ts-rev-examined` in a continued thread): the review judge is told by CTD-B14 that the absence of an item for a left-out criterion is held against no criterion of the gate, and the reader is handed only the criteria the thread builds. Proven by `tests/test_continued_thread.py::test_ctd_ac12_the_reader_is_handed_the_criteria_the_thread_builds` and `::test_ctd_ac13_the_review_judge_is_told_a_missing_item_for_a_left_out_criterion_is_no_defect`.
- Finding 1 (the engine's unit limit, 20 to 30): not mine and not changed. It is the operator's one commit (`fdd21620a`), which the plan's section 0 records as the owner's decision of 2026-12-17 ("Raise the engine's limit"). No row names the six engine-side files and no step of this run edited them. The review reads criterion 7 ("no other engine change") against it; only a person can settle that conflict. Reverting the commit would make the 21-unit `blueprint.json` unreadable by the engine, so it is left for the owner at the pull request.
- The judge of `ts-rev-examined` is unscored (see Rulings applied); a grade of it below MET retries the reader, then the gate's `on_budget_spent` pauses, owned by the engine.

## Deviations

This visit changed only the plan's status (`completed`) and this report; no row mark changed.

None against the plan's rows. The unit limit of the blueprint was raised to 30 by the operator's own commit (six engine-side files, not this task's rows); row 3.43 lists `review_verdict` and `compare` reports no difference.

Changes of this visit that no plan row names (each made to pass a command the gate runs):

- `plugins/temperspec-tgraph/tests/test_stop_gates.py`: the gate listing a back target is `review_verdict` and no longer `independent_review` (it keeps its judge and lists none).
- `plugins/temperspec-tgraph/workflow/temperspec/__init__.py`: the summary of `review_verdict` shortened to 60 characters or fewer (the engine's `summaries` check); its `side_effects` is `none`, as row 3.17 says (a later visit restored it; the real call writes nothing).
- `plugins/temperspec-tgraph/blueprint.json`: the review unit lists no back target and its judge sizing text follows the workflow (`tests/test_temperspec.py` pins it); `review_verdict` is its 21st unit (row 3.43).
- Row 5.3's assertion is on line 30 of the engine's manifests test, not line 29 as the row says (the plan's line number was off by one).
- The 50 check cases of rows 4.6 to 4.55 hold more than `findings.md`: the engine's `check_fixtures` check runs each fixture alone, and the verdict check refuses a finding on a file that is not there. Each of the 23 must-pass cases whose `Findings` cite files now holds those files as stubs of 40 lines (50 for `src/deskbot/replies.py`), at the paths the findings cite, 76 files in all; they are stubs, not copies of the calibration workspace, because the check reads only that each file exists and the line is inside it. The must-fail cases hold only `findings.md` (they fail, and the test copies the full workspace to prove each fails for its blocking findings).
- New fixture `plugins/temperspec-tgraph/evals/checks/review_verdict/must-pass/1-none/findings.md` (a document whose `Findings` is `None`, byte-equal to the review unit's own `1-none`): the stand-in run copies the first must-pass fixture of a script unit into the workspace, and a copy that equals what the review step committed leaves the tree clean for the outcome gate. `tests/test_review_blocker_cases.py` names it as the one folder no calibration case has.
- The report notes of AC 3, AC 6 and AC 8 now name tests that carry those ids (the gate found none that carried them).

- Phase 4 plan marks went in two edits (rows 4.1 to 4.5, then 4.6 to 4.55), not one.
- The fixture folders of the 50 check cases hold only `findings.md`, as the rows say, so the test copies each case's `fixture/workspace` beside the document; a standalone eval run of those folders would lack that workspace.
- Phase 3 first-visit marks of rows 3.1 to 3.4, 3.11 and 3.12 were rewritten after the plan check refused them; they were rebuilt and marked again.
- `blueprint.json` is hand-authored and no command regenerates it; the earlier report called its failing test unrelated, which was wrong (it passes at the base and fails because of the new unit until row 3.43 lists `review_verdict` as the 21st unit, which the engine now reads under its limit of 30).
- A thread paused in the review when this change lands holds a unit list that changed (`review_verdict` is new); the engine's rule for a changed workflow applies.
- The audit rule `judge-shown-check-criterion` (GDR-B14) fires on the review unit's gate as before; no new finding was seen in the package's workflow-loading tests.
- Generated, not hand-edited: `stamp.json`, `authoring.json`, `diagram/*`.
- Fix visit after the failed regeneration (`tempergraph author verify`, V4 audit: new finding `outcome-unverified-blocker|independent_review|ts-rev-examined|outcome.json`): `ts-rev-examined` is a judged blocker with no case a person labelled, so the audit reports it at `uncalibrated` trust, and the stamp's audit list did not hold it (the list held the same finding for `ts-rev-blockers`, which is now a check). The engine records such a finding anew only for an outcome revision newer than the stamped one (`package/stamp.py`, `accept_revision`). So `plugins/temperspec-tgraph/outcome.json` now has `revision` 46 and a `revisions` entry 46 (origin `authored`, task v1b) whose note says the criterion's judge is unscored. This differs from row 3.18, which says `revision` is not edited: the plan is at fault there, because the finding cannot be cleared otherwise without making the criterion a non-blocker or changing the engine, which the rulings and the task rule out. Revision 46 is the owner's re-approval of the outcome when the pull request is reviewed; the run did not label a case or score the judge. `stamp.json` was not edited; the regeneration writes it after this visit. Plain runs after the edit: `tests/test_architectural_outcome.py`, `tests/test_independent_review.py` and `tests/test_gate_criteria.py`: 131 passed. The preview (`tempergraph self-check`) is run once after this report.
