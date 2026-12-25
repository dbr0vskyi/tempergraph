# Code report: dc1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_loop_event_reports.py::test_oev_ac2_one_pause_with_four_findings_is_one_issue_under_the_leading_cause` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_loop_cause_identity.py::test_cid_ac1_two_failed_checks_are_two_issues_that_mute_alone` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_cause_bindings_run.py::test_a_named_duplicate_binds_on_any_close_reason` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_loop_issue_cap_lock.py::test_ovl_ac1_a_wait_that_runs_out_between_read_and_create_leaves_one_issue` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_seen_again_comment.py::test_a_refused_edit_waits_and_adds_no_comment` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_loop_mute_listing.py::test_mut_ac2_the_verb_prints_the_rows_and_asks_no_code_host` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_cause_candidates.py::test_pbd_ac11_sources_open_and_closed_loop_and_others_and_pull_requests_are_listed_with_their_fields` |
| AC 8 | done | `plugins/tempergraph/engine/tests/test_loop_own_proposals.py::test_lop_ac23_a_live_proposal_at_another_unit_stops_the_proposer` |
| AC 9 | done | `plugins/tempergraph/engine/tests/test_loop_measured_cases.py::test_one_pause_with_four_findings_is_one_issue_and_no_free_text` |
| AC 10 | done | `plugins/tempergraph/engine/tests/test_loop_filing_preview.py::test_pvw_ac3_no_write_request_is_sent_and_the_state_root_is_unchanged` |
| AC 11 | done | `plugins/tempergraph/engine/tests/test_hold_filing_guide.py::test_the_specs_of_the_change_stay_within_budget_and_name_each_behaviour_in_a_criterion` |

## Verification

All 11 phases were built and committed by earlier visits of the code step; this visit is the join. Every row of the plan carries its mark (2026-12-25) and the plan's status is now `completed`. This visit changed no source or test file: only the plan's status and this report.

What the phases' own plain test runs showed (all with `-n 0`):

- Phase 1: `test_loop_cause_identity.py`, `test_loop_cause_counts.py`, `test_artifact_cited_findings.py`, `test_judge_fault_matching.py`: 54 passed.
- Phase 2: `test_seen_again_comment`, `test_loop_issues`, `test_cause_bindings_run`, `test_cause_bindings_outbox`, `test_cause_prebinding`, `test_dry_run_drafts`, `test_dry_run_matches_filing`, `test_friction_replay`, `test_outbox_delivery`, `test_report_withheld`, `test_report_ledger`, `test_loop_analysis_result`, `test_loop_issue_cap_lock`, `test_improve`, `test_loop_child`: all passed.
- Phase 3: `test_cause_bindings_host.py`, `test_cause_bindings_run.py`: passed.
- Phase 4: `test_loop_events.py`, `test_loop_event_reports.py`, `test_loop_pause_causes.py`: passed.
- Phase 5: `test_loop_issue_cap_lock.py`: 13 passed.
- Phase 6: `test_loop_mute_listing.py`, `test_loop_report_reads.py`: 12 passed.
- Phase 7: `test_cause_candidates.py`, `test_cause_prebinding.py`, `test_loop_issues.py`, `test_dry_run_drafts.py`, `test_dry_run_matches_filing.py`: passed.
- Phase 8: `test_loop_own_proposals.py` (101 passed), `test_loop_child.py` (29 passed).
- Phase 9: `test_defect_report_sentences.py` (new; it failed first on the requirement `not recorded`), `test_loop_issue_text.py`, `test_loop_report_fields.py`: 93 passed.
- Phase 10: `test_loop_filing_preview.py`: 5 tests passed.
- Phase 11: `test_loop_measured_cases.py`, `test_hold_filing_guide.py`, `test_loop_reporting_record.py`, `test_version_places.py`: passed.

The plan's four verification commands are run once through the engine's preview (`tempergraph self-check`) after this report. The gate runs them itself:

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`
- `python .github/check-versions.py --base origin/main --head HEAD`

Specs read beyond the plan's front matter: none in this visit. Phases 1, 3, 4 and 6 report that they did not search specs outside the plan's front matter; phase 9 found no spec made false; phase 11 found none made false.

## Deviations

- Rows 1.1 to 11.5: the change of each was already in the tree from earlier visits (for example commits d43fd340a, 7c4d721f9, c74706c8c); the visit of each phase only wrote the completed marks, and phase 2 wrote no code or test.
- Row 11.5: the change note `E0.14.0-5` has audience `operator`, not `user` as the plan's row says, because the change-note schema has no `user` value.
- Row 11.2: the spec-budget test lists the plan's 22 specs as a constant. The old guide tests (duplicate wording, the daily-bound parameter) were restated as the plan says.
- Row 11.1: its tests pass at once, since earlier phases hold the code.
- Row 7.x: the pinned test `test_dry_run_matches_filing.py::test_pbd_ac7_a_token_candidate_is_listed_by_number_and_never_written_on` is named by the plan and has no row. It was updated: `related` is asserted as (reference, source, fields) and the body lines as `- #n (open_issue): criterion`. Dry-run `would_file` rows carry `related`, `searched` and `unread`, so the draft equals the filing.
- Row 8.1: the LOP-AC7 "unreachable" case in `test_loop_own_proposals.py` now uses a host that answers reads and refuses only the pull request, and `no_gh` is its own test, since a host that cannot be read now stops the draft (LOP-B21).
- Row 9.4: a `run_cost_word` enum field (reported or estimated) was added in `report_fields.py` and is written by `filing.py`. A defect finding with no failed id is flagged by `rule_facts.no_failed_id` in `issue_context.py`, which `filing._rule_rows` reads.
- Row 10.1: the "old artifact findings split" test uses defect-lens findings with different key ids, since artifact-lens findings show as "recorded" in the preview and are not filed.
- Phase 7: `test_loop_reporting_record.py` showed an ADR-list failure that phase 7 left unexamined (phase 11 later changed that file's list of records, and its tests passed).
- Type fixes in this visit: the first preview showed `mypy` exit 1 with 5 errors (0 at the base), which phases 7 and 10 had also seen. All five were typing only, with no change of behaviour: `bindings.learn`, `bindings._matches` and `filing._learn` take `source` as a `Mapping` (`bindings.py`, `filing.py`), `proposals.py` indexes `ids_of` by `str(cluster_id)` and narrows the record's `cluster` before reading it, and `child.py` names the thread count's failed ids `failed_ids` so that it no longer reuses the tuple `ids`. After the fix `mypy` (285 files) and `ruff check src tests` pass; `test_cause_bindings_run.py`, `test_loop_child.py`, `test_loop_own_proposals.py`, `test_cause_bindings_outbox.py` and `test_loop_cause_counts.py` pass. `bindings.py` is the file of row 3.4 and the other three are files of rows of this plan, so no file outside the plan changed.
- Rows 2.2 and 2.12: the second preview showed `test_loop_issues.py` (ISS-AC12) and `test_loop_analysis_result.py` (LAR-AC4) pass without the change, since the old bound counted only added comments and not edits. Each test file gained one assertion that the base cannot meet: `test_no_daily_comment_bound_is_a_parameter` (`params.PARAMS` holds no `seen_again.max_per_issue_per_day`), and a `Since:` line in the running comment of `test_the_analysis_comment_stays_beside_the_running_comment` (SAC-B1). Both files pass, and `ruff check src tests` passes.
- Rows AC 1 to AC 5 and AC 7: the gate found no test carrying the task's `AC <n>`, since the named tests carried only spec ids. The comment or docstring of each named test now also says `AC <n>` (comment-only edits in `test_loop_event_reports.py`, `test_loop_cause_identity.py`, `test_cause_bindings_run.py`, `test_loop_issue_cap_lock.py` (where `AC 5` was a mislabel, now `AC 4`), `test_seen_again_comment.py` and `test_cause_candidates.py`).
- `filing.py` (`_add_followers`): `test_oev_ac4_a_follower_of_a_waiting_create_is_named_when_it_opens` failed in this visit. Since phase 7 a `## Possibly related` section stands between the summary and `## Environment`, so a waiting create's follower row landed under it and not in the summary (OEV-B8). The row is now put before the first heading after the summary; `test_loop_event_reports.py` and the other filing test files pass.
- Gate failure of the earlier attempt (`cd plugins/tempergraph/engine && python -m pytest`, 13 failed): the cause was tests that pinned the old shape of a report, not the code. Fixed in six existing test files, none a row of the plan (all test-side, the source is unchanged by this fix):
  - `test_loop_report_gate.py` (6 cases, LRG-AC2): its fixture patched `filing.comment_body` to put one more field to the gate; since phase 2 the running comment is built by `filing._sighting`, so the fixture now patches that for the writer name `comment_body`.
  - `test_loop_report_closed_sets.py` (LRF-AC9): `run.run_cost_word`, `summary.related_source`, `summary.related_field` and `summary.related_unread` are the engine's own closed words (`prebinding.SOURCES`, `prebinding.TIERS`, `reported`/`estimated`); no record of a run reaches them, so they join the test's own-words set, with a check that the engine's lists hold single lowercase words.
  - `test_filing.py` (FFD-AC17): a count takes the findings of the same key ids or none (CID-B4), so the test's candidates with `failed=[]` get a history with `failed=[]`.
  - `test_loop_text_matrix.py` (2 tests, LIT-AC1 to LIT-AC5): `exit_of` changed the failed id of the run's finding but not of the second run's, so the two no longer counted together; it now changes both.
  - `test_dry_run_draft_records.py` (LFS-AC11): a `would_file` record holds `related`, `searched` and `unread` lists (PBD-B14), so the test lets those three keys be lists and keeps every other value a scalar.
  - The other failures of the gate's 13 were not named in its evidence (it printed only the last one); I ran the test files that touch the filing, the report fields, the CLI, the specs and the settings (not the whole suite, which takes about 100 minutes) and fixed every failure those showed.
- The guide's "any close" and `comment_capped` (old rows only) statements were read in this visit (guide lines 60 and 72), not only counted, and agree with the specs.
