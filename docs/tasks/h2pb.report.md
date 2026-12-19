# Code report: h2pb

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/temperspec-tgraph/tests/test_continued_thread.py::test_ctd_ac5_the_review_judge_is_told_to_set_aside_a_finding_whose_only_ground_is_a_left_out_criterion` |
| AC 2 | done | `plugins/temperspec-tgraph/tests/test_continued_documents.py::test_prd_ac12_the_run_ends_with_the_verdict_met_with_open_and_the_criterion_left_out` |
| AC 3 | done | `plugins/temperspec-tgraph/tests/test_continued_documents.py::test_ctd_ac8_a_run_reads_none_of_the_earlier_threads_documents_on_its_branch` |
| AC 4 | open | Not met and not proven: the engine derives `cannot_be_met` from the judge's row alone (`tempergraph/run/judging.py` lines 413-431), so no change of the package ends the run paused when the review judge grades MET and states nothing; the engine would need a way for a gate's check to state, for one criterion, the fact that stops it being met, kept as a judge's statement is (CNM-B2 to CNM-B5, also when the judge's row holds none; `plugins/temperspec-tgraph/docs/research/check-states-criterion-cannot-be-met.rsrch.md`, Conclusions 1 to 3). |

## Verification

- `cd plugins/temperspec-tgraph && python -m pytest`: not run as a whole by this visit (it exceeds the preview's limit); the gate runs it. Earlier repair visit ran alone, each with `-n 0`: `tests/test_regeneration_records.py`, `tests/test_owner_pause.py`, `tests/test_parallel_reading.py`, `tests/test_independent_review.py`, all passed.
- `cd plugins/temperspec-tgraph && ruff check workflow tests`: all checks passed.
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_continued_thread.py -n 0`: 12 passed.
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_continued_documents.py -n 0`: 23 passed.
- Run alone with `-n 0` in this visit, on the tree as it stands: `tests/test_temperspec.py` 119 passed, `tests/test_parallel_reading.py` 42 passed, `tests/test_independent_review.py` 86 passed. This visit read no file outside the workspace.

What the tests prove, by criterion:

- AC 1: the label rule, the early steps' prompts, the three judges' references and gate evidence, the base's six prompts byte for byte for a thread that continues none (row 1.4 is a guard: it passes at the base commit), and the review judge's two grounds (CTD-AC5). The fixture runs now take the package's own `routing.prepare` for the value `adjustment_note` (only its setup key is replaced, as the review tests do), and the evidence of the code and outcome gates the package's own `checks._with_adjustment` builds. A separate test, `test_ctd_ac4_ac6_the_code_and_outcome_checks_end_their_evidence_with_the_adjustment`, runs the package's real `code_check` and `outcome_check` on the finished fixture change of the outcome pause tests, with and without an adjustment, and reads the block in their evidence.
- AC 2: the hand-off of both discovery visits, the pull request text and the verdict `met_with_open` in the same fixture run; a run with no entry has neither heading. The number left out is the first line of `Criteria not done` in the hand-off and in the pull request text; the code report has no field for it.
- AC 3: two fixture runs through `start` in a repository whose branch holds the earlier thread's triage note, hand-off, plan, report and findings: one finishes and no session prompt, reader input or own findings document holds a text of the earlier thread; in the other the triage step names its note and writes none, and the package's own triage check reports that note cannot be read, naming the thread's own file, with no text of the earlier note in any prompt. The check-level tests (every check of the package, and the pull request text with the findings of two ids) stay as pins that pass at the base commit (row 3.1 is a guard) and fail when a lookup falls back to another id's file.
- AC 4: not proven. Row 3.2 (`test_irv_ac29_a_reader_statement_pauses_the_review_with_the_fact_in_a_thread_with_or_without_an_adjustment`) is a guard of IRV-AC29 only: its scripted review judge repeats the reader's statement, so it passes at the base commit and it no longer carries the id `AC 4` in its comment. The case the task asks for, a judge that grades MET and states nothing, cannot be built as a fixture of the package, because the package has no way to make that pause hold: see the AC 4 row. The task's own last sentence applies: the package cannot do this, and the engine would need what the AC 4 row names.

Changed tests: `tests/test_temperspec.py` holds the two pins of `routing.prepare` with the new key `adjustment_note` (empty text for a context that carries no adjustment).

Judge scores left standing (U3): no judge file and no stance changed, and a case of the eval folders holds no adjustment, so its prompt is the base's (VAL-B17). The review judge's cases `q5b`, `q6a`, `r3p`, `v1` and `e2a` keep their recorded scores.

Specs read beyond the plan's front matter (step 7): none states `Criteria not done`, `Criteria changed`, `adjustment_note` or the setup key of `prepare` other than the specs the plan names.

## Deviations

- Rows 1.1 to 1.16, 2.1 to 2.4 and 3.1 to 3.4 were built and marked by the phase visits; the later visits changed only the plan's status, this report and the tests named below.
- Repair of the gate's finding on the package suite (five tests, not environmental: the base failed one of them):
  - `plugins/temperspec-tgraph/blueprint.json`: the units `triage`, `discovery_short`, `discovery` and `plan` list `adjustment_note` in `reads`, as the built workflow does since their prompts append `{adjustment_note}` (plan rows 1.13 to 1.16). The plan's row 1.10 named only `produces` of `prepare`; this file edit is beyond its Change cell.
  - `plugins/temperspec-tgraph/tests/test_parallel_reading.py`: the pin of `discovery`'s `reads` holds the sorted list with `adjustment_note` first. Not a file a plan row names.
  - `plugins/temperspec-tgraph/tests/test_independent_review.py`: the pin of the number of PRD behaviours is 13 (PRD-B12 and PRD-B13 came with the earlier thread). It failed at the base for that reason; no spec changed. Not a file a plan row names.
  - Generated files not renewed by hand: `plugins/temperspec-tgraph/authoring.json` (its `blueprint_digest`) and the diagram records are written by the regeneration unit after this step; the digest already differed before this change.
- Repair of the review's findings in this visit (tests only, rows' files unchanged in name):
  - `tests/test_continued_thread.py`: the stand-ins that replaced `prepare`, `code_check` and `outcome_check` no longer call the package's module of the adjustment themselves; they take `routing.prepare` and `checks._with_adjustment`, and the new test runs the real `code_check` and `outcome_check`. The label-rule tests reach the module through `checks.continued`, so that a run at the base commit fails on a missing name and no longer ends at an import error (which the base proof reads as "not verified").
  - `tests/test_continued_documents.py`: two fixture runs through `start` added for CTD-AC8 (see AC 3 above). The triage gate of the run with an own note keeps the stand-in check, because the real triage check refuses the three-criterion fixture note of the review tests.
  - Not checked here: that the base run of `test_continued_thread.py` now fails on assertions and not an import error; the gate's base proof shows it.
- AC 4 is `open`: see its row. The plan says so (section 0): the package carries R6 as far as it can, IRV-B28 is not reworded, and no change of this task closes the shortfall for a judge that states nothing.
- Repair of the review's finding on criterion 4 (this visit): `tests/test_continued_thread.py` row 3.2's test keeps its body and gets a comment that says it is a guard and not the proof of `AC 4`, with the reason. No code was added, because none in the package can make the pause hold (research note above). Plan row 3.2 and the proof table still list `AC 4` for that file; the plan is at fault there (R6, row 3.2 `Proves`), and I did not edit it. The run ends with a stop that names the engine need, as criterion 4 says.
- No check was made that the test files were written before the source files, and none that the unguarded files fail at the base commit; rows 1.4, 3.1 and 3.2 are guards by the plan.
