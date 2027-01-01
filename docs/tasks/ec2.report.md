# Code report: ec2

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_check_evidence_count.py::test_cev_ac5_a_run_with_evidence_over_the_limit_shows_the_true_count_once_AC1` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_check_evidence_count.py::test_cev_ac4_a_run_with_marker_shaped_evidence_shows_nothing_left_out_AC2` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_check_evidence_stored.py::test_cev_ac7_a_stored_attempt_with_no_count_and_marker_shaped_text_shows_nothing_left_out_AC3_AC6` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_check_evidence_stored.py::test_cev_ac6_a_rerun_after_a_usage_limit_keeps_the_count_of_its_retry_inputs_AC4_AC6` |
| AC 5 | done | The criterion is about the text of a specification document, which no public entry point of the engine reaches; the test file `test_check_evidence_changelog.py` checks that the sentence of RDR-B11 names RDR-B20. |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_check_evidence_stored.py::test_cev_ac4_cev_ac5_a_result_keeps_its_count_across_the_check_worker_AC1_AC2_AC4_AC6` |
| AC 7 | done | The criterion is about the ids, byte size and line count of specification documents and a changelog file, which no public entry point of the engine reaches; the test file `test_check_evidence_changelog.py` checks them. |

## Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_check_evidence.py tests/test_check_evidence_record.py tests/test_check_evidence_count.py tests/test_check_evidence_stored.py tests/test_check_evidence_changelog.py tests/test_detail.py tests/test_gate_readers.py tests/test_gate_readers_prompt.py tests/test_gate_readers_resume.py tests/test_prompt.py tests/test_prompt_limits.py tests/test_calibration.py tests/test_calibration_case_intake.py tests/test_usage_limit.py`: run by the self-check preview at the end of the session (the phases' own runs of the files their rows name passed: phase 1, 23 tests; phase 2, the new stored-count tests with the neighbouring files; phase 3, 46 tests).
- `cd plugins/tempergraph/engine && python -m pytest tests/test_spec_form.py tests/test_spec_budget.py tests/test_release_content.py tests/test_audit_history_rules.py tests/test_antigravity_optin.py tests/test_cause_bindings_documents.py tests/test_check_back_target_documents.py tests/test_contract_tables.py tests/test_engine_names_no_workflow_setting.py tests/test_improvement_aims.py tests/test_loop_own_proposals.py tests/test_prompt_audit_name_sets.py`: run by the self-check preview at the end of the session.
- `cd plugins/tempergraph/engine && ruff check src tests`: clean in phase 2; final result from the preview.
- `cd plugins/tempergraph/engine && mypy`: clean in phase 2; final result from the preview.

## Deviations

- Row 1.1 (e): the plan says to call the record write of `nodes.py` directly, but that write is inline in the check step's callers. The test reaches it through a run with `nodes.run_in_worker` patched to run the check in process. Row 2.1 (f) covers the same cases through the real check worker.
- Row 2.1 (e): the calibration case goes through `cal.score`, not the `evals score` command, and rewrites the case's labels after adding `check.json`.
- Step 7 (search of other specs for commands, files, fields and messages the changed files give outside) was not done in phase 2; no spec outside the plan's front matter was found false by the phases' work.
- Retagged after review: the pointer, budget and changelog-entry tests of `test_check_evidence_changelog.py` carry only the task criteria (`AC 5`, `AC 7`), because they decide no behaviour of RDR-AC12 or CEV-AC8. The retry-count test in `test_check_evidence_stored.py` now carries CEV-AC8, which it asserts (2,000, 5,000 and 15,000 characters). The calibration test there carries CEV-AC6 and CEV-AC7 and no longer CEV-AC8. Tests were renamed to match.
- Plan row 3.1 lists `RDR-AC12, CEV-AC8` under Proves, and the gate wants a test of its file for each. I added two tests to `test_check_evidence_changelog.py` that assert those results: the judge prompt's markers of 1,040 and 2,040 (`test_the_judge_prompt_cuts_evidence_and_reader_results_at_4000_RDR_AC12`) and the retry prompt's counts after 2,000, 5,000 and 15,000 characters (`test_the_retry_prompt_after_2000_5000_and_15000_characters_of_evidence_CEV_AC8`). They start below the entry point and repeat cases of `test_gate_readers_prompt.py` and `test_check_evidence_stored.py`, which reach the same results through a run.
- The budget test in `test_check_evidence_changelog.py` repeats what `tests/test_spec_budget.py::test_every_spec_within_budget` already checks; it stays because row 3.1 names it.
- Every row is marked; none is left unmarked.
