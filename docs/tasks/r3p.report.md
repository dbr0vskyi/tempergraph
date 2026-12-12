# Code report: r3p

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/temperspec-tgraph/tests/test_verification_commands_run.py::test_vcg_ac2_ac3_only_a_note_changed_since_the_code_gate_starts_no_process_and_the_evidence_says_reused` |
| AC 2 | done | `plugins/temperspec-tgraph/tests/test_verification_commands.py::test_vcg_ac1_no_path_is_a_generated_file_a_spec_a_test_or_a_source_and_none_is_a_pattern` |
| AC 3 | done | `plugins/temperspec-tgraph/tests/test_verification_commands_run.py::test_rgn_ac1_ac21_a_due_regeneration_runs_and_commits_before_the_code_gate_once_on_each_arm` |
| AC 4 | done | `plugins/temperspec-tgraph/tests/test_verification_commands_run.py::test_vcg_ac4_ogt_ac24_a_plan_with_one_command_fewer_fails_ts_verify_naming_it_and_pauses` |
| AC 5 | done | `plugins/temperspec-tgraph/tests/test_verification_commands_run.py::test_vcg_ac5_the_outcome_facts_state_the_starts_of_the_run_and_a_reused_command_counts_none` |

## Verification

- `cd plugins/temperspec-tgraph && python -m pytest tests/test_temperspec.py tests/test_regeneration.py tests/test_regeneration_records.py tests/test_outcome_pause.py tests/test_outcome_pause_run.py tests/test_code_base.py tests/test_package_neutrality.py`: the phases ran their own rows' test files only. Phase 1: `test_verification_commands.py`, `test_verification_commands_run.py`, `test_side_by_side_runs.py` (74 passed). Phase 2: `test_verification_commands_run.py`, `test_regeneration_run.py`, `test_regeneration.py` (103 passed, 1 failed: my own judged-report test, whose tamper commit subject broke the run chain; fixed and passed alone). Phase 3: `test_temperspec.py` (118 passed; the new test failed first for the missing line). The whole command is run by the gate; the join's one run is the preview of `tempergraph self-check`.
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_verification_commands.py tests/test_verification_commands_run.py tests/test_regeneration_run.py tests/test_independent_review.py tests/test_code_mode.py tests/test_quick_lane_runs.py tests/test_gate_criteria.py tests/test_side_by_side_runs.py tests/test_package_facts.py`: as above for the three files of phases 1 and 2; the join ran it once through the preview.
- `cd plugins/temperspec-tgraph && ruff check .`: run through the preview.

Specs outside the plan's front matter that the join read for a behaviour the change might make false (step 7): `code-join.spec.md` (receives the run after the regeneration: the unit order is unchanged), `overview.spec.md` (ts-verify "exits 0 on the branch head": a reused result is of the same content), `judge-reading.spec.md` (JRD-B1 leaves out the regeneration commit by its subject, which still names the regeneration), `repository-commands.spec.md` (both gates still run the plan's declared commands), `phase-coding.spec.md` (PHC-B13: the join's gate still fails an unfinished plan before any command), `code-mode.spec.md`, `file-removal.spec.md`, `plan-rows.spec.md`, `plan-document-list.spec.md`. None is made false.

## Deviations

- The note list follows VCG-B1 (triage, setup, hand-off, report, review), not row 1.1's "plan": the spec outranks the plan, and the plan is not one of the five notes.
- Rows 1.3 and 1.4 are check-level fixture runs (real code and outcome checks, a command store, a counting pytest script), not full engine runs.
- `verified-digest` also holds the command count, so a stale `verified-<n>` row of an earlier pass in the engine's merged facts is ignored.
- A refused list starts no command at the outcome gate and gives one environmental finding for each added or removed command; the outcome check passes the command evidence lines to the result.
- The code gate records its list facts only outside a preview and when `ts-code-verify` did not fail.
- The plan's row 2.2 says no existing assertion pins the moment of the pass; checked against `test_regeneration_run.py`, it holds. `test_regeneration_run.py` gained tests only; no existing assertion changed.
- Added `regenerate_before_gate` and the `_AsRegeneration` view of the context in `regeneration.py`; `regenerate` marks an unjudged report judged and starts no command.
- Fakes of `ctx.run` without `**kw` in `test_conversation.py`, `test_delivery_level.py` and `test_temperspec.py` were not run by the phases; they already lack `reuse=`, so they are likely unaffected, and the gate's commands cover `test_temperspec.py`.
- At the join: one whitespace slip of phase 1 in `checks.py` (`there ="none"`) was corrected.
- Every row of the plan carries its mark from the phases; the join marked none and built none. No row is left unmarked.
- After the gate sent the code step back (the first gate: `test_outcome_pause_run.py` failed four tests, `test_code_base.py` one), two fixes, found by running those test files:
  - `plugins/temperspec-tgraph/tests/conftest.py` (a file no row names): the engine starts a check as a worker process (`python -m tempergraph.run.check_worker`), which imported the installed engine, an older copy with no `leave_out` on `CheckContext.run`, so every outcome check of a run through `start` raised `TypeError`. The conftest now also puts the repository's engine source first on `PYTHONPATH`, which the worker inherits; the in-process path it already set is unchanged.
  - `plugins/temperspec-tgraph/workflow/temperspec/verification.py` (row 1.2's file): `record_start` writes a `.gitignore` of `*` beside the tally, as `regeneration.py` does for its state folder, so a gate check leaves the workspace clean (`test_a_command_that_fails_the_same_at_the_base_is_environmental`).
  - After the fixes: `test_outcome_pause_run.py` and `test_outcome_pause.py` (19 passed), `test_code_base.py`, `test_verification_commands.py`, `test_verification_commands_run.py`, `test_side_by_side_runs.py` (88 passed).
- After the gate sent the code step back a second time (`tests/test_independent_review.py::test_the_specs_define_each_behaviour_with_a_criterion_and_the_documents_show_the_unit` failed): `plugins/temperspec-tgraph/tests/test_independent_review.py` (a file no row names) pinned the number of behaviours of `pull-request-description.spec.md` at 10, and the spec now defines PRD-B11 (the plan's own spec edit). The pinned count is now 11; no assertion was weakened. After the fix, `test_independent_review.py` and `test_regeneration_run.py` ran together: 94 passed.
