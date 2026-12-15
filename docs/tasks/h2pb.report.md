# Code report: h2pb

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/temperspec-tgraph/tests/test_continued_thread.py::test_ctd_ac5_the_review_judge_is_told_to_set_aside_a_finding_whose_only_ground_is_a_left_out_criterion` |
| AC 2 | done | `plugins/temperspec-tgraph/tests/test_continued_documents.py::test_prd_ac12_the_run_ends_with_the_verdict_met_with_open_and_the_criterion_left_out` |
| AC 3 | done | `plugins/temperspec-tgraph/tests/test_continued_documents.py::test_ctd_ac8_a_check_reports_its_own_missing_document_and_reads_none_of_the_earlier_thread` |
| AC 4 | open | The engine derives `cannot_be_met` from the judge's row alone, so the package cannot end the run paused when a scripted judge grades MET and states nothing; the engine would need a way for a gate's check to state a criterion's fact, kept as a judge's statement is. |

## Verification

- `cd plugins/temperspec-tgraph && python -m pytest`: not run as a whole (it exceeds the preview's limit). Run alone, each with `-n 0`, in the repair visit that followed the gate's finding: `tests/test_regeneration_records.py` (5 passed), `tests/test_owner_pause.py` (15 passed), `tests/test_parallel_reading.py` (42 passed), `tests/test_independent_review.py` (86 passed). These are the five tests the gate named as failing.
- `cd plugins/temperspec-tgraph && ruff check workflow tests`: all checks passed.
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_continued_thread.py`: passed (32 tests with the next file, in one run).
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_continued_documents.py`: passed.

What the tests prove, by criterion:

- AC 1: the label rule, the early steps' prompts, the three judges' references and gate evidence, the base's six prompts byte for byte for a thread that continues none (row 1.4 is a guard: it passes at the base commit), and the review judge's two grounds (CTD-AC5).
- AC 2: the hand-off of both discovery visits, the pull request text and the verdict `met_with_open` in the same fixture run; a run with no entry has neither heading. The number left out is the first line of `Criteria not done` in the hand-off and in the pull request text; the code report has no field for it.
- AC 3: row 3.1 is a pin that passes at the base commit (each lookup already uses the thread's own task id) and fails when a lookup falls back to another id's file.
- AC 4: row 3.2 (`test_irv_ac29_a_reader_statement_pauses_the_review_with_the_fact_in_a_thread_with_or_without_an_adjustment`) proves the pause `cannot_be_met` with the fact shown when the scripted review judge repeats the reader's statement, with and without an adjustment. It guards what IRV-B28 already states. The case the task asks for, a judge that grades MET and states nothing, is not done: see the AC 4 row.

Changed tests: `tests/test_temperspec.py` holds the two pins of `routing.prepare` with the new key `adjustment_note` (empty text for a context that carries no adjustment).

Judge scores left standing (U3): no judge file and no stance changed, and a case of the eval folders holds no adjustment, so its prompt is the base's (VAL-B17). The review judge's cases `q5b`, `q6a`, `r3p`, `v1` and `e2a` keep their recorded scores.

Specs read beyond the plan's front matter (step 7): none states `Criteria not done`, `Criteria changed`, `adjustment_note` or the setup key of `prepare` other than the specs the plan names.

## Deviations

- Rows 1.1 to 1.16, 2.1 to 2.4 and 3.1 to 3.4 were built and marked by the phase visits; this visit changed only the plan's status and wrote this report.
- Repair of the gate's finding (the full package suite failed at the gate on five tests, not environmental: the base failed one of them):
  - `plugins/temperspec-tgraph/blueprint.json`: the units `triage`, `discovery_short`, `discovery` and `plan` now list `adjustment_note` in `reads`, as the built workflow does since their prompts append `{adjustment_note}` (plan rows 1.13 to 1.16). This was the cause of `test_the_records_agree_with_the_three_units`, `test_the_records_agree_with_the_gap_reading_unit`, `test_the_records_agree_with_the_setup_survey` and `test_the_blueprint_and_the_built_workflow_agree_on_the_unit`, all of which call `compare(blueprint, built)`. The plan's row 1.10 named only `produces` of `prepare`; this file edit is beyond its Change cell.
  - `plugins/temperspec-tgraph/tests/test_parallel_reading.py`: the pin of `discovery`'s `reads` holds the sorted list with `adjustment_note` first. Not a file a plan row names.
  - `plugins/temperspec-tgraph/tests/test_independent_review.py`: the pin of the number of PRD behaviours was 11; the pull request spec defines 13 since the earlier thread (PRD-B12 and PRD-B13, each with a criterion, PRD-AC12 and PRD-AC13), so the pin is now 13. This failed at the base for that reason; the spec is right and no spec changed. Not a file a plan row names.
  - Generated files not renewed by hand: `plugins/temperspec-tgraph/authoring.json` (its `blueprint_digest`) and the diagram records follow the blueprint and are written by the regeneration unit after this step; the `blueprint_digest` there already differed from the blueprint before this change (the earlier thread's edits to the blueprint did not renew it). `test_diagram_files_follow_the_spec` in `test_parallel_reading.py` passed.
- AC 4 is `open`: see its row. The plan says so (section 0): the package carries R6 as far as it can, IRV-B28 is not reworded, and no change of this task closes the shortfall for a judge that states nothing.
- No check was made that the test files were written before the source files, and none that the unmarked guards' files fail at the base commit; rows 1.4, 3.1 and 3.2 are guards by the plan.
