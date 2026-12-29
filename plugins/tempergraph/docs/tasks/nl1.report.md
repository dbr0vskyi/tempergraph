# Code report: nl1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_loop_limits_work.py::test_ac1_srv_ac20_reviews_that_pass_todays_run_cap_are_reviewed_whole_with_no_cap` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_loop_spend_kinds.py::test_ac2_llim_ac7_an_inline_exit_names_the_loops_spend_only_when_it_is_not_zero` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_loop_parameter_kinds.py::test_llim_ac5_ac8_a_cap_prints_no_value_and_every_parameter_its_kind` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_loop_thresholds_unchanged.py::test_llim_ac4_the_rules_read_the_same_thresholds` |
| AC 5 | done | The criterion is about the text of the guide, which no command or caller runs; the test file `test_loop_limits_guide.py` reads the guide's paragraph, its keys and that no test file holds the cost figure. |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_loop_limits_work.py::test_ac1_lop_ac2_a_stable_workflow_with_no_daily_limit_drafts_whatever_it_spent` |
| AC 7 | done | The criterion is about spec ids, size limits and decision records, which no public entry point runs; the form checks of the suite read the specs and the records, and `test_loop_limits_guide.py` reads the decision index for the replacing record. |

## Verification

- `cd plugins/tempergraph/engine && python -m pytest`: not run by me in full, as the code step says. The preview named 16 failing tests of the gate's full run in 6 files that no row names (see Deviations); I fixed them and ran those six files alone, and they pass: `test_cause_rates_cli.py`, `test_artifact_loop_child.py`, `test_loop_child.py`, `test_loop_report_fixes.py`, `test_proposals.py`, `test_review_budget.py`. The phases ran their own test files and all passed (phase 1: `test_loop_limits_settings.py`, `test_loop_issue_cap_setting.py`; phase 2: `test_loop_limits_work.py`, `test_loop_own_proposals.py`, `test_session_review.py`; phase 3: `test_cause_analysis_cli.py`, `test_cause_prebinding.py`, `test_cause_candidates.py`; phase 4: `test_loop_parameter_kinds.py`, `test_loop_thresholds_unchanged.py`, `test_loop_report_reads.py`, `test_autonomy.py`, `test_cause_analysis.py`; phase 5: `test_loop_spend_kinds.py`, `test_loop_report_reads.py`, `test_autonomy.py`; phase 6: `test_loop_limits_guide.py`). The full run is the preview's and the gate's.
- `cd plugins/tempergraph/engine && ruff check src tests`, `cd plugins/tempergraph/engine && mypy`, `cd site && python -m pytest`, `python .github/check-versions.py --base origin/main --head HEAD`: left to the preview and the gate; phase 5 ran `ruff check` clean on `src` and its new test file.

## Deviations

- Phase 4: three tests in `test_autonomy.py` (`test_day_spend_and_room`, `test_daily_cap_skips_the_judges_and_records`, `test_daily_cap_leaves_a_count_met_finding_not_judged`) still assumed the removed default daily cap of 50 and were left failing by phase 2. They now give `daily_cap_usd` 50.0 and expect None when none is given. Row 4.6 names only line 349 of that file; the file is named by rows 4.x.
- Phase 6: the cost figure of the guide (527.28 USD, 2026-11-29 to 2026-12-28, 220 runs) is taken from the person's feedback, not computed from a store in the session; no test pins it.
- Row 2.1 says "New file"; the file existed from an earlier visit, so no file was created again.
- Rows 1.5, 1.7, 2.1, 2.7, 2.9, 4.1, 4.2 and 4.6 were already built by earlier visits; those visits' marks are kept (all rows carry `✓ 2026-12-29`).
- Ruling on criterion 7: the new record `the-loop-has-no-built-in-limit-on-its-work` replaces `the-loop-proposes-for-each-cause-it-finds-in-every-mode` whole; the replaced record and the two records that rely on its default gain only a pointer line, and the decision index shows the replacement. Searched the docs for the path of the replaced record: only the index, its own predecessor's pointer, the new record and task notes name it.
- `plugins/tempergraph/docs/specs/README.md` (named by no row): the preview showed `test_the_overview_names_every_spec` (OVR-AC2) failing because discovery's new `loop-limits.spec.md` was in no index; I added one line for it by hand, as no regeneration entry writes that index. The plan is at fault for naming no row for it.
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json` (row 6.4): the entry `E0.14.0-12` had a `line` of 28 words against the limit of 25 (`test_version_places.py`, `test_release_content.py` failed); I shortened it to 23 words.
- The plan's verification line `python .github/check-versions.py` exited 2 at the base and at the gate, because it needs `--base` and `--head`. On the person's instruction the line is now `python .github/check-versions.py --base origin/main --head HEAD`, the one change to the plan besides its marks and status; the engine's tests that call its content check pass after the line fix.
- The gate's full engine run failed 16 tests that pass at the base: tests that pinned a built-in value or the old `param` line. No row names these files; I changed them and nothing else in them, and the plan is at fault for naming no row for them:
  - `tests/test_review_budget.py` (11 tests): its tickets now carry the review share (0.25 for `run_ticket`; 0.1 for `signal_run`), the run cap, the count of signal sessions and the daily limit that the old built-in values stood for, as `limits` and `daily_cap_usd`; the dev-mode case of `test_the_stable_cap_is_the_lowest_of_the_share_the_run_cap_and_the_days_room` gives its own limits (a run cap of 5.0 and a share of 0.25, the dev values it relied on) and keeps its assertion of 5.0. No test of the file tests an old default itself; each gives the value it relied on.
  - `tests/test_artifact_loop_child.py::test_aln_ac8_an_estimate_that_does_not_fit_skips_as_budget` and `tests/test_loop_child.py::test_sil_ac17_a_retry_past_the_money_cap_is_skipped_and_stays_failed`: the ticket gives `limits.review_run_share` 0.25 (the share they relied on).
  - `tests/test_proposals.py::test_refusals_before_spend`: the call gives `limits={"monthly_trial_cap_usd": 500.0}` (the month cap it relied on).
  - `tests/test_loop_report_fixes.py::test_imd_ac7_...` and `tests/test_cause_rates_cli.py::test_loop_report_lists_each_cluster_with_its_rate_crv_ac11` (and the `PARAM` line it shares with two other tests of the file): the `param` line now names the kind (`threshold`).
  - `plugins/tempergraph/engine/src/tempergraph/improve/rates.py` (`param_line`, named by no row): CRV-B17 says it prints in the form `report --loop` prints its parameters, and that form now holds the kind, so the line reads `param rate.min_runs = 10 (threshold, default_no_data, CRV-B7)`. No spec states the old line.
- Specs read beyond the plan's front matter: none.
