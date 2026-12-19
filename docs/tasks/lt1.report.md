# Code report: lt1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/temperspec-tgraph/tests/test_gap_finding_check.py::test_gfc_ac2_a_citation_the_workspace_does_not_hold_fails_before_the_judge` |
| AC 2 | done | `plugins/temperspec-tgraph/tests/test_gap_finding_check.py::test_gfc_ac6_a_listed_unread_file_is_retried_and_the_others_pass` |
| AC 3 | done | `plugins/temperspec-tgraph/tests/test_gap_finding_check.py::test_gfc_ac7_the_judge_input_of_a_passing_finding_holds_the_checks_result` |
| AC 4 | done | `plugins/temperspec-tgraph/tests/test_gap_finding_check.py::test_gfc_ac10_a_reply_that_obeys_the_marker_rule_passes_on_its_first_attempt` |
| AC 5 | done | `plugins/temperspec-tgraph/tests/test_gap_finding_check.py::test_gfc_ac7_a_judge_block_runs_the_retry_once_and_the_gate_behaviour_stays` |

## Verification

- `cd plugins/temperspec-tgraph && python -m pytest`: not run in the phases (a phase runs only the files its rows name); run once through the preview at the end of the visit
- `cd plugins/temperspec-tgraph && ruff check .`: run once through the preview at the end of the visit
- `cd plugins/tempergraph/engine && python -m pytest tests/test_workflow_packages.py`: run once through the preview at the end of the visit
- Phase 1: `tests/test_gap_finding_check.py` and `tests/test_parallel_reading.py`, 54 passed.
- Phase 2: `tests/test_gap_finding_check.py`, 15 passed.
- Phase 3: `tests/test_gap_finding_check.py`, `tests/test_judge_reading.py` and `tests/test_parallel_reading.py`, 171 passed.
- Phase 4: `tests/test_gap_finding_check.py`, `tests/test_parallel_reading.py` and `tests/test_owner_pause.py` in one run, exit code 0.

All ten rows of phase 1, eleven of phase 2, seven of phase 3 and two of phase 4 are marked `✓ 2026-12-18`. This visit built no row: the join set the plan's status to `completed` and wrote this report.

## Deviations

- Phase 1: the marks were written as several edits, not one. Step 7 (spec search outside the plan's front matter) was not run.
- Phase 2: the engine strips a closing backtick that ends the marker line, so a finding that ends in a code span loses its last span for the check. The scripted fixture-run findings end with text after the span, and the reading prompt tells the step not to end its finding on a code span. Step 7 was not run.
- Phase 3: `test_gfc_ac2_a_citation_the_workspace_does_not_hold_fails_before_the_judge` (a file rows 3.1 to 3.4 name) used the places 30-45 and GFC-B2, which the new prompt examples contain, so its "place not in the first prompt" assertion failed; the two cases were changed to 35-50 and GFC-B7 with the same behaviour. Row 3.4's test passed before any code change, because the judge input already carried the check's result. No spec was made false.
- Phase 4: the uncertainty-row case is checked by the row's finding appearing in the discovery prompt, not by running the `owner_questions` unit. The marks of rows 4.1 and 4.2 were written as two edits, not one.
- Join: the preview found `ruff check .` failing (I001, import order, in `tests/test_gap_finding_check.py`); the `import test_parallel_reading as pr` line moved up among the third-party imports, and `ruff check .` then passed. No other change to the file.
- Join (review follow-up): the test `test_gfc_ac7_the_judge_input_of_a_passing_finding_holds_the_checks_result` now asserts the judge input holds `Check result: PASS` and the line `- finding pass ts-rdg-cited gap_finding`, which the engine writes only from the check's result; before, it asserted only the id and the finding text. `test_gfc_ac5_an_id_beside_its_lines_is_ten_lines_away_at_most` gained the case of an id held on lines 40 and 200 (cited lines 195-205 and 38-42 pass, 100-110 fails). Both run alone and pass (`tests/test_gap_finding_check.py`: 19 passed, then the two changed tests 2 passed).
- Join (review `ts-rev-blockers`, finding 1): `read_gap_check` read each cited file through `ctx.read_text`, which keeps only the first 1,000,000 bytes, so a range or id lying beyond that part failed as "past the end" or "id not held". The check now decodes the whole file it already reads for the UTF-8 test (`workflow/temperspec/checks.py`, the `body` of `read_gap_check`); a file that is not UTF-8 text still passes. New test `test_gfc_ac3_a_file_over_the_read_limit_is_checked_whole` in `tests/test_gap_finding_check.py` (a 1,200,000-byte file citing lines 59000-59990 and an id on line 59990): it failed before the change (the file counted as 50,000 lines) and the file's tests pass after it (`tests/test_gap_finding_check.py`, exit code 0). The new test is one more proof of GFC-AC3 and GFC-AC4 and changes no row of the plan; no plan row was added or unmarked.
- Specs read for the step 7 search at the join: none beyond the plan's front matter. The preview lists `blueprint.json` as a lead (row 1.10 sets the `read_gap` gate to `"check": true`); the specs whose tests read that file were not opened.
