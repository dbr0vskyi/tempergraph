# Code report: rg1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/temperspec-tgraph/tests/test_gap_finding_check.py::test_gfc_ac14_a_short_path_that_ends_one_tracked_file_is_read_as_that_file` (the none and several cases: `test_gfc_ac15_a_short_path_that_ends_no_usable_file_fails_naming_the_cited_path` and `test_gfc_ac16_several_files_ending_alike_fail_naming_at_most_five_sorted`) |
| AC 2 | done | `plugins/temperspec-tgraph/tests/test_gap_finding_check.py::test_gfc_ac14_a_short_path_that_ends_one_tracked_file_is_read_as_that_file` (a range past the end of the resolved file fails naming the file's length) |
| AC 3 | done | `plugins/temperspec-tgraph/tests/test_gap_finding_check.py::test_gfc_ac6_an_existing_file_listed_as_not_read_fails_with_the_fix` (an existing file after `Not read:` fails with its fix; the created-file and not-found cases are `test_gfc_ac11_a_path_the_gap_names_as_to_be_created_is_not_checked_and_is_in_the_evidence` and `test_gfc_ac15_the_old_failing_forms_fail_in_both_workspaces`) |
| AC 4 | done | `plugins/temperspec-tgraph/tests/test_gap_reading_brief.py::test_grb_ac1_the_first_prompt_shows_each_way_to_write_a_place` (with `test_grb_ac2_the_rule_of_citations_takes_at_most_twenty_lines` and `test_grb_ac3_the_first_prompt_is_the_same_in_every_workspace`) |
| AC 5 | done | `plugins/temperspec-tgraph/tests/test_reading_first_attempt_count.py::test_rfa_ac2_the_documented_command_line_prints_the_four_counts` (the reproduction of the request's 54 and 120 on its ten threads is the operator's, whose records this repository does not hold) |
| AC 6 | done | `plugins/temperspec-tgraph/tests/test_gap_finding_check.py::test_gfc_ac15_the_old_failing_forms_fail_in_both_workspaces` |
| AC 7 | done | `plugins/temperspec-tgraph/tests/test_gap_finding_check.py::test_gfc_ac14_a_short_path_that_ends_one_tracked_file_is_read_as_that_file` (each changed behaviour has a spec criterion and a test that fails at the base; no test starts a live session or pins a change note id) |

## Verification

- `cd plugins/temperspec-tgraph && python -m pytest`: run once through the preview of the code step's end; the phases ran only their own test files (see the phases' notes below).
- `cd plugins/temperspec-tgraph && ruff check .`: run once through the same preview.
- Phase 1: `tests/test_gap_finding_check.py` passed whole (`-n 0`); the ac14, ac15 and ac16 tests gave 4 passed.
- Phase 2: `tests/test_gap_reading_brief.py` 3 passed (GRB-AC1 to GRB-AC3); the gfc_ac9 and gfc_ac12 tests of `tests/test_gap_finding_check.py` 3 passed with the brief restored. One earlier run of both files, taken while the four-form section was cut out of the brief and put back, gave 3 failed and 31 passed (`test_grb_ac1` and both gfc_ac12 tests); the gfc_ac12 failures were not explained by the cut and passed on the re-run. The whole of `tests/test_gap_finding_check.py` was not run again with the section restored, apart from the preview.
- Phase 3: `tests/test_reading_first_attempt_count.py` 2 passed (`-n 0`) and `ruff check` on the new module and test.

## Deviations

- Phase 2 wrote `prompts/read_gap.md` once before its new test file existed; the section was removed, the test seen to fail, and the section restored identically (git status clean), so the test-first order holds in the committed history.
- Phase 1 visit fix: the lookup of tracked endings in `workflow/temperspec/checks.py` runs only for a cited path of two or more names, as row 1.6 says; no test was added for the one-name case.
- Phase 3 fixture: the rewind starts from a run stopped at the code step (a finished thread refuses a rewind), and the second visit of G2 ends with no findings line so it makes no check; the field names of `tempergraph events --json` are taken from the run log (`kind`, `unit`, `item`, `result`), and the counting module accepts a list, an object with `events` or `records`, or JSON lines.
- Specs searched beyond the plan's front matter, none made false: `plugins/temperspec-tgraph/docs/specs/read-gap.spec.md` (`ts-rdg-cited`), `plugins/temperspec-tgraph/docs/specs/parallel-reading.spec.md` (PRL-B9 and PRL-B13: the brief of `prompts/read_gap.md` still asks for one line of at most 2,400 characters naming files with their lines or ids) and `plugins/temperspec-tgraph/docs/specs/overview.spec.md`. The search was for the file names, commands and messages of the changed source files (the allow list, `prompts/read_gap.md`, the citation check and the new script).
- Gate finding `ts-code-named` (AC 3 named no test carrying it): this visit added `AC 3` to the id comments of three existing tests in `tests/test_gap_finding_check.py` (`test_gfc_ac6_an_existing_file_listed_as_not_read_fails_with_the_fix`, `test_gfc_ac11_a_path_the_gap_names_as_to_be_created_is_not_checked_and_is_in_the_evidence`, `test_gfc_ac15_the_old_failing_forms_fail_in_both_workspaces`); no assertion changed.
- Every row was marked by its phase's visit; this visit set the plan's status to `completed` and wrote this report.
