# Code report: h2pb

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/temperspec-tgraph/tests/test_continued_thread.py::test_ctd_ac5_the_review_judge_is_told_to_set_aside_a_finding_whose_only_ground_is_a_left_out_criterion` |
| AC 2 | done | `plugins/temperspec-tgraph/tests/test_continued_documents.py::test_prd_ac12_the_run_ends_with_the_verdict_met_with_open_and_the_criterion_left_out` |
| AC 3 | done | `plugins/temperspec-tgraph/tests/test_continued_documents.py::test_ctd_ac8_a_check_reports_its_own_missing_document_and_reads_none_of_the_earlier_thread` |
| AC 4 | open | The engine derives `cannot_be_met` from the judge's row alone, so the package cannot end the run paused when a scripted judge grades MET and states nothing; the engine would need a way for a gate's check to state a criterion's fact, kept as a judge's statement is. |

## Verification

- `cd plugins/temperspec-tgraph && python -m pytest`: not run by this step as a whole; the phases ran `tests/test_continued_thread.py` and `tests/test_continued_documents.py` (32 tests, exit 0), `tests/test_temperspec.py` with `tests/test_continued_thread.py` (130 passed), and `-k irv_ac29` (2 passed). The single run of the plan's commands is the preview's.
- `cd plugins/temperspec-tgraph && ruff check workflow tests`: left to the preview.
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_continued_thread.py`: passed in the phase runs.
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_continued_documents.py`: passed in the phase runs.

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
- AC 4 is `open`: see its row. The plan says so (section 0): the package carries R6 as far as it can, IRV-B28 is not reworded, and no change of this task closes the shortfall for a judge that states nothing.
- No check was made that the test files were written before the source files, and none that the unmarked guards' files fail at the base commit; rows 1.4, 3.1 and 3.2 are guards by the plan.
