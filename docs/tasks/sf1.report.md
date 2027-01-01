# Code report: sf1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/temperspec-tgraph/tests/test_setup_scope.py::test_sss_ac2_the_reason_under_not_covered_passes_in_any_letter_case` |
| AC 2 | done | `plugins/temperspec-tgraph/tests/test_setup_scope.py::test_sss_ac3_the_reason_outside_not_covered_fails` |
| AC 3 | done | `plugins/temperspec-tgraph/tests/test_setup_scope.py::test_sss_ac1_the_setup_brief_tells_where_to_state_that_the_request_names_no_folder` |
| AC 4 | done | `plugins/temperspec-tgraph/tests/test_setup_scope.py::test_sss_ac4_the_fix_names_not_covered_and_the_words_and_following_it_passes` |
| AC 5 | done | `plugins/temperspec-tgraph/tests/test_setup_scope.py::test_sss_ac3_the_reason_outside_not_covered_fails` |
| AC 6 | done | No single test decides it: the spec's size and the absence of text-search tests are held by the existing suites `tests/test_spec_budget_and_moved_ids.py` and the engine's `tests/test_spec_budget.py`, and the new tests assert check results. |

## Verification

- `cd plugins/temperspec-tgraph && python -m pytest tests/test_setup_scope.py tests/test_gate_criteria.py … tests/test_change_note_p7.py` (the plan's full list): phase 1 ran `tests/test_setup_scope.py` (11 passed); phase 2 ran `tests/test_change_notes_content.py` and `tests/test_change_note_p7.py` (2 passed). The full list is run once through the preview after this report.
- `ruff check plugins/temperspec-tgraph/workflow/temperspec/checks.py plugins/temperspec-tgraph/tests/test_setup_scope.py`: left to the preview.
- `cd plugins/tempergraph/engine && python -m pytest tests/test_spec_form.py tests/test_spec_budget.py tests/test_release_content.py tests/test_docs.py -n 0`: left to the preview.

## What changed

- `checks.py` `_setup_scope`: reads only the lines of the `Not covered` section (no lines when the section is missing), collapses white space, compares with `casefold` on both sides; the message and severity are unchanged and the fix says to write under Not covered a sentence that starts with the words.
- `tests/test_setup_scope.py`: four tests, carrying SSS-AC1 to SSS-AC4 and the task's AC numbers. Test 1 (SSS-AC1) is a guard, as row 1.1 says.
- `changes/0.11.0.json`: entry `E0.11.0-19` (id re-read at the base; the last was `-18`), proof SSS-AC2 to SSS-AC4, group `Setup` (new group).

## Inventory for AC 4

Only `ts-set-fallback` has a fix text a step can follow word for word and still fail; it is the one fixed. Each other check that compares a fixed phrase stays as it is:

- `ts-set-scope`, `ts-set-later`: `routing.py` line 162 (`UNSPECIFIED`), read at `checks.py` lines 936, 940, 955. A whole line format, matched whole; the fix gives the whole line to write.
- `ts-set-listed`: `checks.py` lines 905-907. A spec path is a case-sensitive substring of the overview; a path's case is its identity and the fix asks for the path.
- `ts-tri-form`: `specfmt.py` line 119, read at line 589. `Blocks`, `Shapes`, `Detail` are matched in the case the fix quotes.
- `ts-tri-covered`: `specfmt.py` lines 98-99 and 569-577, `checks.py` lines 1162-1165. Read in any letter case; the joiner and ids are as the task-notes rule gives them.
- `ts-rev-form`, `ts-rev-blockers`: `review.py` lines 59-63, 102-105, 116-150. Heading, `None` and marks are matched in the case the messages quote (RVF-B3 to RVF-B5).
- `ts-rdg-cited`: `checks.py` lines 4739-4740 and 4778-4789. `Not read:` and `Reach:` markers in the case GFC-B6 and GFC-B19 state.
- `ts-plan-pins`, `ts-exp-pins`: `checks.py` lines 2502-2507. A path in the whole plan; it only accepts more, and both ways the fix gives pass.
- `ts-dsh-settled`: `checks.py` lines 2047, 2065-2066. Read with `re.I`, not case-sensitive.
- Not in the class: closed words the parsers fold or read with `re.I` before comparing (`specfmt.py` lines 591, 120, 466, 103); `BASE_PROOF` (`checks.py` line 4185), compared with lines the check wrote; `RAN_NOTHING` and kin (`checks.py` lines 3273-3282), compared with command output.

- Found at landing, not in the hand-off, same reason (a structural token in the exact form its rule or spec gives, not a sentence a step writes): `LEGACY` (`specfmt.py` line 96), the heading form of an older spec; `RESULT` (`review.py` line 37), the `Visit:` label of a review finding; `_context_lines` (`checks.py` line 1484), the `Context` section name of a decision record.

These places are as the hand-off lists them; the code step did not re-read each one in this visit (phase notes say specs and places outside the plan were not searched again). The operator's landing review re-read every place at the run's base; each holds as listed.

## Specs read beyond the plan

None beyond the plan's own spec `plugins/temperspec-tgraph/docs/specs/setup-scope-statement.spec.md`. The phase notes record that specs outside the plan were not searched for behaviours this change might make false; the hand-off found none.

## Deviations

- None from the plan's rows. The phase-1 note records that failure of each new test at the base commit was not confirmed in the session (the first run was cut off by a shell timeout); test 1 is a declared guard.
- The hand-off's inventory places were not re-read line by line in this visit.
