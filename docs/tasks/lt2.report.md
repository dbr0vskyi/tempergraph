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
- Plan text left as the plan states it: section 0 line 31 and the Phase 5 goal (line 109) say existing tests change, though no row changes one. The plan step owns this.
