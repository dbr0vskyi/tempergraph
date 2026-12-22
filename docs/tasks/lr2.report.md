# Code report: lr2

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_loop_hold_streak.py::test_hlf_ac16_three_failing_passes_over_threads_give_one_line_and_a_member` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_loop_hold_streak.py::test_hlf_ac17_the_rules_of_the_streak` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_loop_report_hold.py::test_hlf_ac18_the_line_and_member_appear_whatever_the_window` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_loop_report_hold.py::test_hlf_ac19_a_good_pass_removes_the_line_and_nothing_is_written` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_loop_report_reads.py::test_imd_ac10_each_record_file_is_opened_once` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_loop_report_fixes.py::test_imd_ac9_filed_and_no_fix_says_no_fix_recorded_yet` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_loop_hold_streak.py::test_hlf_ac16_three_failing_passes_over_threads_give_one_line_and_a_member` (every test of the change runs the CLI on fixture state roots written as files, with no code host and no network) |

## Verification

- `cd plugins/tempergraph/engine && python -m pytest <the 31 test files of the plan's first command>`: the phases ran their own files as plain commands and all passed (phase 1: `test_loop_report_fixes.py`, 8 passed; phase 2: `test_loop_hold_streak.py`, `test_loop_summary.py`, `test_schedule_attention.py`; phase 3: `test_loop_report_reads.py` and 15 neighbouring files; phases 4 and 5: `test_loop_report_hold.py`, `test_loop_report_reads.py`, `test_improving_guide_reports.py` and `test_released_change_notes.py`, 45 passed for the last two). The whole command was run once, through the preview, at the end of the visit.
- `cd plugins/tempergraph/engine && python -m pytest`: run by the preview or left to the gate; not run as a plain command.
- `cd plugins/tempergraph/engine && ruff check src tests`: clean after phase 3; run again through the preview.
- `cd plugins/tempergraph/engine && mypy`: clean after phase 3; run again through the preview.

Specs outside the plan's front matter that were read for step 7 (searched for `issue_precision`, `precision:`, `not enough runs`, `Nothing is waiting`, `hold_unavailable`, `loop[]`, `once per`, `at most once`, the changed function names): `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md` (SIL-B54, SIL-B62: the loop block of `attention` is unchanged, the hold line follows it), `cause-rates-by-version.spec.md` (CRV-B14, CRV-B16: one read of a workflow's logs and the window filters are unchanged, the golden output holds them), `filed-finding-recurrence.spec.md` (FFR-B14: `improve filed` writes nothing, unchanged; its "no fix recorded" is its own listing state, not the precision line), `loop-report-conditions.spec.md`. None is made false.

## Deviations

- Phase 2: the hold line is printed right after its workflow's loop block, not in one batch after all loop blocks; the plan says "after the items", which holds.
- Phase 3: `improve/loop_reads.py` has an extra `run_lines()` parse (the `_jsonl` style, no `seq` filter) beside `run_records()`, because `_repeat_cost` keeps its existing parse; `run/events.py` got a shared `_complete()` helper under `parse_records`.
- Phase 4: the hold line is formatted inline in `loop_report.text` with the wording of `attention.hold_line`, without an import from `observe`, to keep `improve` independent of `observe`.
- Phases 1 and 4: tests were written before the code, but not run in a failing state first (phase 2 and the golden of phase 3 were).
- The phase 2 test of HLF-AC19 for `attention` is checked inside the HLF-AC16 and HLF-AC17 tests, without that id in a comment; `test_loop_report_hold.py` carries HLF-AC19 for `report --loop`.
- After the gate's first refusal: the `line` of change note `E0.12.1-17` had more than 25 words and failed `tests/test_version_places.py::test_the_engine_change_notes_hold_their_release_content`; it is shortened. The tests of AC 1, 2, 3, 4 and 6 now carry `AC <n>` in their comments beside the spec id. `tests/test_version_places.py`, `tests/test_released_change_notes.py` and the three test files above pass as plain runs.
- After the review of IMD-AC10: `tests/test_loop_report_reads.py` no longer writes a golden file from the report's output when it is missing; it only reads the committed goldens. A new test, `test_imd_ac10_the_golden_files_are_what_the_fixture_holds`, builds the text and the document from the fixture's own numbers (the cluster ids from `cluster_key`) and compares them to the two golden files. The golden files themselves (rows 3.1, 3.2) are unchanged. `attention.py` line 175 (a long line) is split in two, with no change of behaviour.
- After the operator's send-back on IMD-AC7: `plugins/tempergraph/docs/specs/improvement-data.spec.md` IMD-AC7 (line 240) already names findings filed with no fix for time to fix only, and ends "issue precision with findings filed and no fix is IMD-B31 and IMD-AC9"; no further edit was needed this visit. `test_loop_report_fixes.py::test_imd_ac7_nothing_to_state_says_not_enough_runs_and_no_rate` decides it as written (no finding filed gives precision `not enough runs`; findings filed and no fix gives time to fix `not enough runs` over 0 fixes and precision `no fix recorded yet`, which IMD-AC9's test also pins), and `test_imd_ac7_a_fix_with_too_few_runs_since_waits_and_the_text_gives_counts_not_a_rate` the effect case. The guide (line 191), IMD-B27 and IMD-B31 hold the same split; no other spec or the command reference carries the stale sentence.
- After review finding 1 (blocking): the three `now=NOW` arguments that commit `b50ee7ada` had added to `decide(...)` in `plugins/tempergraph/engine/tests/test_filing.py::test_pattern_rule` (lines 57, 60, 62) are removed, so the file is as it was before that commit and the change rewrites no existing assertion but the one at `test_loop_report_fixes.py` line 94 (criterion 6). The plan's hand-off line that says "the plan keeps them" is the plan's defect, not this change's: criterion 6 ranks above the plan.
- Known failure that comes with that revert and is not caused by this change: `tests/test_filing.py::test_pattern_rule` fails on any date after 2026-12-20, because the pattern rule's 30-day window runs from the real clock and its fixture findings are dated 2026-11-20 (seen on 2026-12-22: `d.counts["requests"]` is 1, not 2). It fails the same way at the run's base commit on this date. The fix (`now=NOW`, as on the integration branch, `99d5f943c`) is a change of its own that a person may land in its own pull request; the gate's whole-suite command will list this test until then.
- No plan row is left unmarked. No file outside the plan's rows was changed, besides `test_filing.py` as said above (restored to its earlier content).
