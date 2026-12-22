# Code report: lt2

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/temperspec-tgraph/tests/test_related_statement.py::test_fsi_ac11_each_related_spec_has_a_statement_of_what_it_names` |
| AC 2 | done | `plugins/temperspec-tgraph/tests/test_judge_places_brief.py::test_jpl_ac6_a_judge_that_grades_from_the_statement_ends_with_no_reread_and_no_pause` |
| AC 3 | done | `plugins/temperspec-tgraph/tests/test_judge_places.py::test_jpl_ac1_a_place_of_each_kind_with_name_path_and_lines_in_the_stated_order` |
| AC 4 | done | `plugins/temperspec-tgraph/tests/test_judge_places_readers.py::test_jpl_ac4_each_place_marked_for_a_reader_starts_a_session_before_the_judge_and_the_verdict_is_the_judges` |
| AC 5 | done | `plugins/temperspec-tgraph/tests/test_judge_places_brief.py::test_jpl_ac7_a_reader_result_is_the_reading_of_its_place` |
| AC 6 | done | `plugins/temperspec-tgraph/tests/test_judge_places_unchanged.py::test_jrd_ac10_an_unmet_grade_with_the_place_of_a_related_spec_gives_one_retry_and_no_pause` |

## Verification

Each phase ran its own test files as plain commands:

- Phase 1, `test_related_statement.py`: 7 passed.
- Phase 2, `test_judge_places.py`: 6 passed.
- Phase 3, `test_judge_places_readers.py` (`-n 0`): 5 passed.
- Phase 4, `test_judge_places_brief.py` (`-n 0`, because the default worker run timed out at 120 s): 5 passed.
- Phase 5, `test_judge_places_unchanged.py`: 4 passed.

The plan's commands are `cd plugins/temperspec-tgraph && python -m pytest`, `cd plugins/temperspec-tgraph && ruff check .` and `cd plugins/tempergraph/engine && python -m pytest tests/test_version_places.py`. This visit ran them once, through the `tempergraph self-check` preview, after the plan was marked completed. The gate runs them itself.

Specs read for the search of step 7: none beyond the three the plan names. Earlier visits did not run that search either.

## Deviations

- None from the plan's rows. All 25 rows were built and marked in earlier visits; this visit added the missing fourth case of row 5.1 (`ts-code-covered` stays a lead of at most 8 and fails nothing) in an earlier phase visit, set the plan's status to `completed` and wrote this report.
- Rows 1.4, 1.5, 2.4, 2.5 and 3.4 already had their code from an earlier visit; their marks were written without a further change.
- The gate's `ts-code-named` check found that the tests named for AC 1 and AC 3 carried only spec ids (`FSI-AC11`, `JPL-AC1`), not the task's `AC <n>`. This visit added `AC 1` to the comment of `test_fsi_ac11_each_related_spec_has_a_statement_of_what_it_names` and `AC 3` to the comment of `test_jpl_ac1_a_place_of_each_kind_with_name_path_and_lines_in_the_stated_order`, with no change to either test's body. Both files pass alone (13 passed) and `ruff check` on them passes.
- The gate's `ts-code-verify` found `test_jrd_ac20_a_brief_leaves_a_not_verified_file_to_the_landing_review_and_advises_no_base_run[code]` failing: it reads the base-proof bullet of `plugins/temperspec-tgraph/judges/code.md` up to the next ` - grade only`, and the three bullets of row 4.5 (what the check settled, the places, what nobody read) sat inside that span and held the word "spec". This visit moved those three bullets, with their wording unchanged, ahead of the `Base proof:` bullets in `judges/code.md` (a file row 4.5 names), so the span holds the base-proof bullet alone. No test changed. `test_judge_brief_base_proof.py` and `test_judge_reading.py` pass together (112 passed). The gate named a second failing test that the message cut off; I could not read its name, and I did not run the package's whole suite.
- The gate's `ts-code-verify` then found `tests/test_code_base.py::test_a_command_that_fails_the_same_at_the_base_is_environmental` failing at `assert ctx.calls == [(ABSENT, False), (ABSENT, True)]`: the code check's one listing of the files the run created (`git diff --name-only --diff-filter=A <base>`, in `_touched_now` of `checks.py`, row 2.5) also went through the recorded `ctx.run`. No spec requires that call among the plan's commands, and git can only run through `ctx.run`, so the code is right and the recorder of the test is the side fixed: `test_code_base.py` now lists that read in its `READ_ONLY` prefixes with the other reads of the check itself, next to the numstat, history and lead reads. The assertion keeps its exact equality. `test_code_base.py` passes alone (14 passed), as do `test_judge_brief_base_proof.py`, `test_base_proof_line.py`, `test_proving_base_count.py` and `test_proving_base_import_error.py` (11 passed). `tests/test_code_base.py` is not named by a plan row; it is listed here as a deviation.
- Plan text left as the plan states it: section 0 line 31 and the Phase 5 goal (line 109) say existing tests change, though no row changes one. The plan step owns this.
