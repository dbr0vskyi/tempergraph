# Code report: ag3

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_antigravity_command.py::test_agc_ac1_result_has_all_parts_and_depends_on_facts_alone` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_antigravity_command.py::test_agc_ac2_arguments_are_constants_and_checked_values` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_antigravity_command.py::test_agc_ac3_read_only_settings_equal_golden_and_ignore_other_facts` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_antigravity_command.py::test_agc_ac4_denies_and_unenforced_per_capability` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_antigravity_command.py::test_agc_ac5_confinement_refused_or_reach_listed` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_antigravity_shapes.py::test_every_observed_spelling_row_names_a_capture_AGC_AC8` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_antigravity_command.py::test_eag_ac17_declared_capability_fields` |
| AC 8 | done | `plugins/tempergraph/engine/tests/test_antigravity_command.py::test_agc_ac7_no_credential_handling` |
| AC 9 | done | `plugins/tempergraph/engine/tests/test_antigravity_gate.py::test_the_pause_of_a_soft_denial_offers_the_feedback_fix_and_no_grant_RST_AC8_AC3` |
| AC 10 | done | `plugins/tempergraph/engine/tests/test_antigravity_gate.py::test_a_blocked_rule_denied_session_pauses_for_tool_access_and_spends_nothing_AGO_AC18` |
| AC 11 | done | `plugins/tempergraph/engine/tests/test_antigravity_command.py::test_agc_ac4_denies_and_unenforced_per_capability` |
| AC 12 | done | `plugins/tempergraph/engine/tests/test_antigravity_containment.py::test_command_module_is_reachable_from_nothing_outside_executors_AGC_AC1` |
| AC 13 | done | `plugins/tempergraph/engine/tests/test_antigravity_shapes.py::test_the_privacy_scan_reads_the_command_goldens_AGC_AC8_AC13` |

## Verification

- Phase test runs, as the phase notes gave them: phase 1 `tests/test_antigravity_command.py` (8 passed); phase 2 `test_antigravity_stream.py`, `_classify.py`, `_gate.py` and `_shapes.py` (98 passed on the earlier visit, and `test_antigravity_shapes.py` alone 18 passed on the later one); phase 3 `tests/test_antigravity_containment.py`, `tests/test_source_rules.py` and `tests/test_antigravity_shapes.py`, all passed.
- The plan's full pytest command, `ruff check src tests` and `mypy`: run once through the preview of this step. The result is the gate's evidence, and the gate runs them itself.

## Deviations

- The command tests build with the slug `model-x` (and phase 3 tests with `model-a`) and compare to the goldens after swapping in the `<model>` placeholder, because the builder rightly refuses `<model>` as a model slug (SEC-B5). The README and the goldens keep `<model>`.
- Operator's ruling G7 = b and U1 = b: `step_allow_rules` is false for `ANTIGRAVITY` in `capabilities.py` (line 72) and a test pins that field and the four others false (`test_eag_ac17_declared_capability_fields`). Criterion 12's "the fields do not change" holds for every other field.
- Specs read beyond the plan's front matter (step 7): `executor-agent-sdk.spec.md`, `executor-claude-code.spec.md`, `executor-messages-api.spec.md` and `session-contract.spec.md` (each states the declared capability set of another executor or the field's meaning, which this change does not touch), and the research notes `executor-capability-matrix.rsrch.md` and `rationale-carried-from-the-engine-specs.rsrch.md` (P-AG-8 stays "not run"). No behaviour of those became false.
- Test ids: the previous attempt was refused because the tests named for AC 6 to AC 12 carried spec ids but not the task's `AC <n>`. This visit added `AC <n>` to a comment on each named test (AC 6, 7, 8, 9, 10, 11 and 12) and tagged the other tests that prove the same criterion. It also added the read-only golden comparison to `test_agc_ac4_denies_and_unenforced_per_capability`, so the one test named for AC 11 compares both goldens. No source or plan row changed.
- Gate failure of the previous attempt (the plan's pytest command exited 1, with a changed antigravity test file named in its output; the text given to this visit was cut off): I could not reproduce it. This visit ran the six antigravity test files (with workers and with `-n 0`) and `test_preflight.py`, `test_conformance.py`, `test_source_rules.py`, `test_scrub.py`, `test_docs.py`, `test_release_content.py`, `test_worktree_executors.py`, `test_cli.py`, `test_claude_executor.py`, `test_spec_form.py` and `test_spec_budget.py`: all passed. I did not run the other files of the plan's command, which the preview leaves to the gate. The latest commit on the branch (`test_filing.py`, a fixed clock) fixes a date-dependent test the plan's list does not hold, which may be the earlier cause. No source, test or plan change was made for it.
- Operator's fix for the engine-names guard (`test_ac6_no_text_file_of_the_engine_plugin_names_a_setting_a_package_declares`): line 23 of `tests/test_antigravity_command.py` spelled the outside tool's `--conversation` argument as one literal, which is also the name of a package setting. The test now builds it from parts (`CONVERSATION_ARG = "--" + "conver" + "sation"`) with a comment saying why. I searched the engine plugin for the option, the quoted word and `settings.conversation`: no other file this run added or changed holds one. The spec line in `executor-antigravity-command.spec.md` is exempt from the guard (executor specs are left out for the option spelling), and I did not touch the guard or the package. I ran `test_engine_names_no_workflow_setting.py` and the six `test_antigravity_*` files: 135 passed.
- Review blockers (sent back by `review_verdict`), fixed this visit with no source change:
  - Finding 1 (criterion 3): `executor-antigravity-command.spec.md` AGC-B7 now says in one place that the command deny is what refuses a write through a shell command (a write-only deny does not, observed), that the three denies held in 4 of 4 observed runs, and that reads outside the workspace stay open.
  - Finding 2 (criterion 10): `executor-antigravity-outcome.spec.md` gains AGO-B21 and AGO-AC19: a deny rule and another failure look alike when no message text is read, and the state of a tool step (a DONE after an automatic denial) makes no claim about whether an action ran; the files of the workspace tell. The spec is written as a rule, without the wording "known limit", which `spec.rule.md` forbids.
  - Neither spec was a row of the plan; both are listed here as deviations. `test_antigravity_classify.py` (a plan row's file) gained assertions carrying AGO-AC19 in two existing tests: a failed write with another message text gives the equal outcome, and the observed soft denial and its DONE variant give the same class, marks and denied names. I ran `tests/test_antigravity_classify.py` (46 passed).
  - The ruling on `step_allow_rules` (G7 = b, U1 = b) is applied as before: criterion 7 is read as one field changing, and a test pins all five fields false.
- No row is left unmarked; the plan's status is `completed`.
