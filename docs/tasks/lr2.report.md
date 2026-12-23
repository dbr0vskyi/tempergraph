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
- By the operator's ruling of 2026-12-23, `plugins/tempergraph/engine/tests/test_filing.py::test_pattern_rule` carries `now=NOW` on its three `decide(...)` calls (lines 57, 60, 62), the same bytes as commit `99d5f943c` of the integration branch. This is the repair of a test that depends on the real date, not part of this task, and it is not counted under criterion 6 or any scope criterion.
- Why the repair is needed: `test_pattern_rule` fails on any date after 2026-12-20 at a base commit that lacks the repair, because the pattern rule's 30-day window runs from the real clock and its fixture findings are dated 2026-11-20 (seen on 2026-12-22: `d.counts["requests"]` is 1, not 2). It passes where the repair is present.
- No plan row is left unmarked. No file outside the plan's rows was changed, besides `test_filing.py` as said above.

## Related specs read against the code

Read in this visit, spec lines and code lines opened. Paths: specs under `plugins/tempergraph/docs/specs/`, code under `plugins/tempergraph/engine/src/tempergraph/`. No source, test or spec file was changed in this visit.

| Spec behaviour (file:line) | What it requires | Code that keeps it | Effect of this change |
|---|---|---|---|
| SIL-B54, `loop-summary-and-review-retries.spec.md:80-86` | the loop child writes `held_back`, the findings recorded instead of filed, counted by reason, empty when none | `improve/loop_summary.py:54-61` (`_held_back`), written at `loop_summary.py:81` | unchanged: the hold streak only reads `held_back` (`loop_summary.py:115-135`), it never writes it |
| SIL-B62, `loop-summary-and-review-retries.spec.md:142-147` | `attention` adds to the loop block each sent report, `waiting`, `withheld` and the notice, and the same four keys in `--json` `loop[]` | `observe/attention.py:166-181` (the `loop[]` entry), `attention.py:229-236` (text of the block) | unchanged: the entry gains `hold_unavailable` only when the streak holds (`attention.py:170-175`, `181`); a workflow whose only news is the streak now has an entry (`attention.py:172`) |
| CLI-B20 loop block condition | the block shows only when the summary holds something | `observe/attention.py:206-209` (`shows`), used at `cli/observe_cli.py:503` | kept as it was; the hold line is a separate print at `cli/observe_cli.py:506` (`attention.py:212-217`) |
| CRV-B14, `cause-rates-by-version.spec.md:131-137` | no rate for a cluster with no unit or a workflow with no current version: `current_rate` null in the loop report | `improve/loop_report.py:172-181` (`cluster_rows`, via `rates.current_rates`) | unchanged: `cluster_rows` is not edited |
| CRV-B16, `cause-rates-by-version.spec.md:147-152` | each cluster of the backlog listed in the backlog's order with `current_rate`, whatever the window | `improve/loop_report.py:172-181` (rows built from `prp.clusters`, no `since` argument), called at `loop_report.py:195`; text at `loop_report.py:240-` | unchanged: window filters stay on the figures only (`loop_report.py:120-129`); the clusters take no window |
| IMD-B32 (the one holder of record files) | each record file of a thread is opened once per call | `improve/loop_reads.py:20-31` (`Reads._bytes` keeps bytes), `loop_reads.py:45-68` (`run_records`, `run_lines`, `loop_records` parse the held bytes); the hold streak reads `reads.loop_records` at `loop_report.py:196-197` | this change adds `run_lines`; the report still opens each file once (test `test_loop_report_reads.py::test_imd_ac10_each_record_file_is_opened_once`) |

Tests that carry the related criteria and were run in the phases: `test_loop_summary.py::test_sil_ac72_attention_names_each_sent_report_the_counts_and_the_notice` (SIL-AC72, SIL-B62), `test_cause_rates_cli.py` (CRV-AC9 at line 100, CRV-AC11 at line 162; CRV-B14, CRV-B16). `test_loop_report_hold.py::test_hlf_ac18_the_line_and_member_appear_whatever_the_window` shows the streak is read over all passes while the figures keep the window, which does not touch CRV-B16's rule that clusters ignore the window.

`plugins/tempergraph/engine/tests/test_filing.py`: restored to the integration branch's bytes under the operator's ruling of 2026-12-23. `git diff 99d5f943c -- plugins/tempergraph/engine/tests/test_filing.py` is empty (checked in this visit), so the three `now=NOW` arguments of `test_pattern_rule` and every other byte are those of that commit. It is not a change of this task and not counted under criterion 6.
