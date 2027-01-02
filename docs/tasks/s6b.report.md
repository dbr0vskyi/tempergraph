# Code report: s6b

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_ci_suite_source_reads.py::test_a_failed_job_of_a_run_in_progress_is_read_and_names_its_test_as_in_an_ended_run` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_ci_suite_source_reads.py::test_an_id_that_is_no_path_of_parts_and_parameters_names_no_test_and_a_job_of_only_such_ids_has_the_word` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_ci_suite_source_reads.py::test_a_message_that_holds_a_tab_keeps_its_test` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_ci_suite_source_documents.py::test_every_id_the_program_the_ci_source_tests_and_the_guide_name_is_defined_by_the_two_specs` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_ci_suite_source_reads.py::test_an_assertion_text_with_a_token_a_user_name_or_a_home_path_enters_the_answer_only_as_the_cut_id` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_ci_suite_source_reads.py::test_a_failed_job_of_a_run_in_progress_is_read_and_names_its_test_as_in_an_ended_run` |

AC 6 is checked once for real at the landing review; the offline test of the same case carries it and replaces nothing of that check.

## Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_ci_suite_source_reads.py tests/test_ci_suite_source_asks.py tests/test_ci_suite_source_documents.py ...` (first command): phase runs of the reads, asks and documents test files passed; the whole command is the preview's run (see the end of the session).
- `ruff check plugins/tempergraph/engine/tests`: run by the preview.
- `cd plugins/tempergraph/engine && python -m pytest tests/test_antigravity_classify.py ...` (third command): run by the preview.

## Deviations

- Three existing tests changed beyond the plan's named two, each with its reason in its comment: `test_a_failed_job_that_runs_only_the_commands_tests_is_a_fail_and_a_shared_job_is_not_attributed` (allows the `api` log request beside the two read verbs), `test_an_id_outside_the_commands_folder_is_no_failing_test` (a refused line beside a named one now leaves no count line, CSA-B10) and the asks test's allowed-verbs check (row 1.2, as planned).
- The specs outside the plan's front matter that mention the program or the host's verbs were searched (`run view`, `--log`, `ci-suite-source`); none is made false by the change.
- Tests read by the spec-form checks were not edited.
