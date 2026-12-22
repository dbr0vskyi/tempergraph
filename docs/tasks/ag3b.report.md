# Code report: ag3b

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_antigravity_command.py::test_agc_ac1_result_has_all_parts_and_depends_on_facts_alone` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_antigravity_command.py::test_agc_ac2_arguments_are_constants_and_checked_values` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_antigravity_command.py::test_agc_ac3_read_only_settings_equal_golden_and_ignore_other_facts` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_antigravity_command.py::test_agc_ac4_each_capability_alone_shapes_the_denies` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_antigravity_command.py::test_agc_ac5_confinement_refused_or_reach_listed` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_antigravity_shapes.py::test_every_spelling_the_builder_gives_has_an_observed_row_AGC_AC8` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_antigravity_containment.py::test_rule_denied_is_a_class_of_the_executor_only_and_five_fields_stay_false_AC12` |
| AC 8 | done | `plugins/tempergraph/engine/tests/test_antigravity_command.py::test_agc_ac7_no_credential_handling` |
| AC 9 | done | `plugins/tempergraph/engine/tests/test_antigravity_gate.py::test_the_pause_of_a_soft_denial_offers_the_feedback_fix_and_no_grant_RST_AC8_AC3` |
| AC 10 | done | `plugins/tempergraph/engine/tests/test_antigravity_gate.py::test_a_blocked_rule_denied_session_pauses_for_tool_access_and_spends_nothing_AGO_AC18` |
| AC 11 | done | `plugins/tempergraph/engine/tests/test_antigravity_command.py::test_agc_ac4_denies_and_unenforced_per_capability` |
| AC 12 | done | `plugins/tempergraph/engine/tests/test_antigravity_containment.py::test_rule_denied_is_a_class_of_the_executor_only_and_five_fields_stay_false_AC12` |
| AC 13 | done | `plugins/tempergraph/engine/tests/test_antigravity_shapes.py::test_the_privacy_scan_reads_the_command_goldens_AGC_AC8_AC13` |

## Verification

- Phase 1 test files (`test_antigravity_command.py`, `test_antigravity_shapes.py`, `test_antigravity_containment.py`, run with `-n 0`): passed, 41 tests.
- Phase 2 test file (`test_antigravity_gate.py`, `-n 0`): passed, 14 tests.
- `cd plugins/tempergraph/engine && python -m pytest`, `ruff check src tests`, `mypy`: run once through `tempergraph self-check` after this report; the result is the gate's evidence.

## Deviations

- None. Only test files, the plan's marks and status, and this report changed; no source file changed, as the plan states.
- Row 1.1, 1.2, 1.3 and 2.1 carry a `Guard` text, so they are not asked to fail at the base commit: each criterion already held in the source.
- The ruling on U1 (`step_allow_rules` false in `capabilities.py`) is already in the branch's code from the earlier thread; this visit did not touch it, and `test_eag_ac17_declared_capability_fields` pins it false.
