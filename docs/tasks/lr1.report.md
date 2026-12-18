# Code report: lr1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_improve_filed.py::test_ffr_ac4_the_count_comes_first_and_the_later_filing_first` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_improve_fix.py::test_ffr_ac1_a_commit_a_version_or_both_append_one_record_that_holds_no_text` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_improve_filed.py::test_ffr_ac5_a_fix_counts_only_the_real_runs_that_ended_strictly_after_it` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_filed_filing_unchanged.py::test_ffr_ac7_a_finding_seen_after_a_fix_files_and_comments_as_with_none` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_loop_report_fixes.py::test_imd_ac6_precision_counts_a_fingerprint_once_and_only_in_the_window` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_loop_report_fixes.py::test_imd_ac8_no_host_no_canary_and_the_report_writes_nothing` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_improve_filed.py::test_ffr_ac6_no_host_no_canary_and_the_listing_writes_nothing` |
| AC 8 | done | `plugins/tempergraph/engine/tests/test_improve_fix.py::test_ffr_ac2_a_missing_option_or_a_form_that_is_not_a_fix_exits_2_and_writes_nothing` |

## Verification

The phases ran only the test files their rows name, as plain commands:

- Phase 1: `tests/test_filed_filing_unchanged.py`, `tests/test_improve_fix.py` and `tests/test_improve_filed.py` (25 tests passed, `-n 0`); `ruff check` was clean on the changed test file. This visit extended the row 1.7 test (FFR-AC7, AC 4) to three cases: open, closed completed and closed not_planned (muted). Each runs with and without a fix record and asserts the same `loop.jsonl` row kinds, issue states and reasons and comment count as the no-fix baseline.
- Phase 2: `tests/test_loop_report_fixes.py` and `tests/test_autonomy.py` (31 passed, `-n 0`).
- Phase 3: `tests/test_release_content.py` passed, run to check the changelog edit.
- The plan's verification commands (the engine's whole suite, the three package suites, `ruff check src tests`, `mypy`) are run once through the self-check preview at the end of this visit. The gate runs them again after the session.
- The preview's last result for `cd plugins/temperspec-tgraph && python -m pytest` was 1 failed, 3885 passed in 1604.50s: `tests/test_package_suite_runner.py::test_pts_ac7_the_twenty_slowest_tests_are_listed_with_their_seconds`, a test that starts scratch pytest runs and counts the slowest-test lines of their output. This change touches no file that test or the package's runner reads; this visit did not re-run it alone (the visit's rules allow only the phases' own test files), so whether it is a timing failure under the load of a 26-minute run is not confirmed.

Specs read for step 7 (outside the plan's front matter): `loop-report-conditions.spec.md`, `engine-cli.spec.md`, `cause-rates-by-version.spec.md`, `loop-held-findings.spec.md`, `feedback-and-judge-reliability.spec.md`. A search of the spec folder for `issue_precision`, `time_to_fix`, `improve filed`, `improve fix`, `effect.window_runs`, `fixes.jsonl`, `improve held`, `improve rates` and `not derived` found no behaviour that this change makes false. `improvement-data.spec.md` already states the new figures (IMD-B3, B25 to B29, AC6, AC7). Tests outside the change that name the edited report (`tests/test_autonomy.py`) were run in phase 2 and pass unchanged.

## Deviations

- `improve/loop_report.py` (row 2.5) reads the private helpers `fixes._ended` and `fixes._findings` from phase 1's `improve/fixes.py`, because `fixes.py` is not a row of phase 2 and no public name for them exists.
- The earlier attempt on phase 2 was refused on the phase's test-first check (`ts-phs-order`). That rests on history this visit cannot rewrite. The earlier attempt reported that its tests failed with `KeyError 'with_fix'` before the change; this visit did not re-check it.
- No row is left unmarked. Every row of the plan carries `✓ 2026-12-18`, and the plan's status is `completed`.
