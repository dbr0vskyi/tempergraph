# Code report: l1c

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_loop_record_whole.py::test_ffd_ac21_a_failed_id_no_declaration_names_is_recorded_whole_and_equals_the_derived_cause` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_loop_report_closed_sets.py::test_lrf_ac9_a_canary_in_the_position_of_a_closed_field_is_in_no_report_and_the_report_is_built` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_loop_report_ids.py::test_lrf_ac10_a_canary_that_only_a_user_or_a_record_chose_is_in_no_report` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_loop_report_gate.py::test_lrg_ac1_a_credential_shape_in_a_field_of_each_type_is_in_no_report` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_loop_report_engine_words.py::test_lrf_ac11_every_entered_from_word_the_engine_writes_is_in_the_closed_list` |

## Verification

The six phases ran only the test files their rows name, each as a plain command; the plan's four verification commands were run once through the check preview after the report was written (its result is the gate's evidence).

- Phase 1 (record whole): `test_answer_issue_section.py`, `test_gate_back.py`, `test_report_withheld.py`, `test_repeat_classes_live_issues.py`, `test_filing.py`, `test_loop_child.py`, `test_loop_summary.py` passed; earlier visit: `test_loop_record_whole.py`, `test_filing_rule_from_runs.py`, `test_pause_findings_at_final_exit.py` passed.
- Phase 2: `test_loop_report_engine_words.py`, `test_loop_report_closed_sets.py` passed; ruff on src and the two files and mypy were clean.
- Phase 3: `test_loop_report_gate.py`, `test_loop_report_ids.py`, `test_loop_report_closed_sets.py`, `test_loop_report_fields.py`, `test_report_withheld.py`, `test_loop_record_whole.py` passed.
- Phase 4: `test_loop_report_gate.py`, `test_report_withheld.py` passed.
- Phase 5: `test_loop_issue_context.py`, `test_loop_failure_facts.py`, `test_loop_issues.py` passed.
- Phase 6: `test_version_places.py`, `test_package.py` passed; neither refused a change note beside engine 0.11.0.
- Join visit: `test_loop_report_engine_words.py` passed after two comment-only edits (`AC 5` added to the comments of two tests).
- Fix visit after the gate's finding (three commands failed): `ruff check src tests` and `mypy` clean; `test_filing_rule_from_runs.py`, `test_loop_issues.py`, `test_loop_report_gate.py`, `test_loop_report_closed_sets.py`, `test_loop_issue_text.py`, `test_report_withheld.py`, `test_loop_report_fields.py`, `test_loop_report_ids.py`, `test_outbox_delivery.py`, `test_version_places.py`, `test_package.py`, and every other test file of the plan's first command passed.
- Visit after the gate's second finding (`python -m pytest` exit 1: 1 failed, 5847 passed, 22 skipped in 29 min 52 s; the one failure was `tests/test_command_killed.py::test_kil_ac5_the_pause_names_each_killed_command_in_check_order`): `tests/test_command_killed.py` passed whole with `-n 0` (44 tests), and that test passed alone. No source or test file was changed on this visit.

## Deviations

- **Restored test files (rows 1.3 to 1.14, 5.1 to 5.3).** Each was compared with `git show d84d2654:<path>`. Files whose text equals trunk's, or differs only by a kept addition below, needed no edit; those rows are marked on that finding, since an earlier commit of the run changed the file. `test_environment_causes.py`, `test_friction_replay.py` and `test_loop_issue_text.py`'s trunk lines equal trunk's text; the diff of `test_loop_issue_text.py` against trunk is two added tests only.
- **Additions kept (each adds a line or test and changes no line of trunk's):**
  - `test_answer_issue_section.py`: import of `declared_names`; `Candidate(..., declared=declared_names(f))` in `_decision` (LRF-B3: a criterion no ticket declares is not published, so the fixture's ticket declares it).
  - `test_filing.py`: helper `declared_names` (LRF-AC2); `AC 1` in a comment.
  - `test_loop_child.py`: test `test_a_ticket_carries_the_runs_declared_names_and_the_candidate_reads_them` (LRF-AC2); `AC 1` comments.
  - `test_pause_findings_at_final_exit.py`: test `test_a_pause_reason_with_spaces_a_newline_and_an_at_sign_does_not_reach_the_prompt` (SIL-AC55).
  - `test_loop_summary.py`: three LRF-AC8 tests; `test_loop_issue_text.py`: two LRF-AC5 tests; `test_report_withheld.py`: three tests (LFS-AC17, LFS-AC19); `AC 1` comments on one test in each of seven files (rows 1.9, 1.11, 1.14 and the others) to carry AC 1.
- **Lines changed from trunk's text, forced by the restricted build (ruling in plan section 0):**
  - `test_filing_rule_from_runs.py` (LRF-B3): `failed c-ok` is asserted not shown, since the ticket declares no `c-ok`.
  - `test_answer_issue_section.py` (LRF-B3): `declared=declared_names(f)`.
  - `test_pause_findings_at_final_exit.py` (LRF-B21): `item=-` presence became `"item=" not in facts`.
  - `test_loop_failure_facts.py`: `_reports`, `_lines`, `_evidence` and `test_lff_ac8_a_canary_in_any_new_field_reaches_no_issue_or_comment` pass `declared=_declared(*_LOG_IDS)`, and `_LOG_IDS` adds `discarded`, `unknown`, `c`, `d`, `draft.1.judge`, `draft.2.retry`, `draft.1.step` (LRF-B3); the `item=i2`, `item=i3` presences became `item=` absences (LRF-B21); the fixture record `attempt_end` became `agent_run`, which is not in `RECORD_KINDS` (LRF-B4); the gate reason `needs_owner` became `blocked` in the ac11 judgement test (LRF-B4).
  - `test_loop_issue_context.py`: `cand()` declares `opus`, `c-file`, `c-fixture`, `demo`, `plan` (LRF-B3); the facts string drops `item=-` (LRF-B21); `workflow_version` `v1` became `1.2.0` (LRF-B2); the at-sign test declares `c-ok` and `c-list`, and `reason=ok_one` became `reason=blocked` on a new pause record (LRF-B4); `AC 1` added to the comment of `test_a_declared_criterion_a_check_names_as_failed_is_written`.
  - `test_loop_issues.py`: `workflow_version` `v1` became `1.2.0` with its assertion (LRF-B2).
- **Fix of the gate's finding (a defect of the change, found by `test_an_answer_past_a_failing_check_files_by_the_count_only_when_it_names_a_criterion`).** The gate read the `cause_detail` of a title, summary and comment as the table's type `id`, so a detail that is an enum word of its code (`answer_overrode:check`) was refused as `refused_value`; LRF-B9 gives the detail the type its code declares. `report_gate.Collector.emit` gains an optional `kind` (kept on the emission and read by `_problem` in place of the table's type), and `filing._emit_cause` passes the code's `enum` or `tool name` type with its closed list; `filing._emit` passes `kind` by keyword only when set, because `_Recorder` in `test_loop_report_closed_sets.py` reads the last positional argument as the closed list. The test's ticket was also hand-built with no `declared` names, which a real ticket always carries, so `through_the_loop` in `test_filing_rule_from_runs.py` takes an optional `spec` and puts `child.declared_names(spec)` on the ticket (LRF-B3), and the test passes `fixture()`; its failing assertion now prints the loop result. These two source edits and the test edit are beside the plan's rows. `test_loop_issues.py`: the two imports from `.test_filing` became one (ruff I001).
- **The gate's second finding is not caused by a file of this change.** The failing test starts real `sleep` commands and asserts durations (`elapsed_s >= 1`, `last_finished_s >= 1.5`), so it depends on the machine's load during a full run. This run changed nothing under `src/tempergraph/run/` and not `tests/test_command_killed.py` (`git diff 694a221a9 HEAD` on both is empty), and the run's source changes are in `improve/` and one changelog file, which the pause path of that test does not call. The failure message was not available to me, so the cause is inferred, not read. I did not edit the test.
- **Rows 1.2 and 1.15** were dropped by the plan (the cut was already absent from the worktree); row 3.5 needed no edit, because `issue_context.py` (changed in phase 2) already holds the LRF-B3 and LRF-B21 restrictions, so it is marked on that finding. The plan has no row 4.3.
- **`issue_context.build` gains a `closed` key** (reported models, catalog and granted tools, declared aliases), because `filing.py` needs it to hand the gate closed lists; `issue_context.environment` now keeps an alias only when the ticket declares it (an alias outside `names` was already refused). The `field` value `text` and the part name as `section` for text refusals in `report_gate.check` are my choice; the plan fixes only the tuple shape.
- **Phase 2 tests were written before any source edit but not run against the old source first.**
- **Lead for an issue (not edited, not made false):** EVT-B12 in `plugins/tempergraph/docs/specs/run-events.spec.md` lists fewer `entered_from` words than the engine writes.
- **Lead (CRT-B5, CRT-B6):** the refusing-`filing.body` stand-ins in `test_report_withheld.py` and `test_loop_summary.py` replace `filing.body` to force a `refused_value`, and `test_loop_summary.py::test_lrf_ac8_a_report_withheld_for_a_refused_value...` feeds hand-built result dicts to `loop_summary.build`; each is one of several proofs of LFS-AC17, LFS-AC19 or LRF-AC8, not the only proof of a task criterion.
- **Specs read for step 7** beyond the plan's front matter: `loop-issues.spec.md` (ISS-B9, ISS-AC9), `run-detail-document.spec.md`, `run-events.spec.md`, `telemetry-export.spec.md`, `observability-and-cost.spec.md`; none is made false by this change.
- `site/build.py` was not run (not an allowed command); `0.12.0` has its key in `site/blog/releases.json`, and `0.11.0` has no key there (left as it was).
