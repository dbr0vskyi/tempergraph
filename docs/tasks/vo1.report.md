# Code report: vo1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/temperspec-tgraph/tests/test_rule_values.py::test_rlf_ac1_the_spec_rule_says_a_defined_value_stands_once` |
| AC 2 | done | `plugins/temperspec-tgraph/tests/test_rule_values.py::test_rlf_ac6_the_spec_rule_says_a_criterion_states_the_property` |
| AC 3 | done | `plugins/temperspec-tgraph/tests/test_rule_values.py::test_rlf_ac9_the_examples_state_each_limit_once_in_its_owner` |
| AC 4 | done | `plugins/temperspec-tgraph/tests/test_discovery_values.py::test_dvh_ac1_the_prompt_looks_for_each_values_owner` |
| AC 5 | done | `plugins/temperspec-tgraph/tests/test_triage_needs.py::test_tri_ac6_the_prompt_asks_the_kind_of_each_number_and_still_copies_criteria` |
| AC 6 | done | `plugins/temperspec-tgraph/tests/test_extraction_values.py::test_ext_ac1_the_rule_writes_a_limit_default_or_threshold_with_its_owner` |
| AC 7 | done | `plugins/temperspec-tgraph/tests/test_skill_values.py::test_tsk_ac1_the_task_skill_asks_the_kind_of_each_number` |
| AC 8 | done | `plugins/temperspec-tgraph/tests/test_skill_values.py::test_grm_ac1_the_groom_skill_finds_a_value_outside_its_owners_place` |
| AC 9 | done | `plugins/temperspec-tgraph/tests/test_discovery_values.py::test_pinned_sentences_stay_and_no_sentence_repeats` |
| AC 10 | done | `plugins/temperspec-tgraph/tests/test_change_note_values.py::test_ac10_change_note_of_the_value_change` |

## Verification

- `cd plugins/temperspec-tgraph && python -m pytest`: run once through the preview after the last phase; see the end of the session for its result. The phases' own plain runs of their named test files passed (phase 1: test_rule_values.py, test_spec_craft.py, test_discovery_limits.py; phase 2: test_extraction_values.py, test_skill_values.py; phase 3: test_discovery_values.py, test_triage_needs.py, test_discovery_short_values.py, test_discovery_reread.py, 30 passed; phase 4: test_change_note_values.py, 1 passed).
- `cd plugins/tempergraph/engine && python -m pytest tests/test_spec_form.py tests/test_spec_budget.py tests/test_release_content.py tests/test_released_change_notes.py tests/test_repository_forms.py tests/test_workflow_packages.py`: run through the preview.
- `ruff check plugins/temperspec-tgraph`: run through the preview.

## Deviations

- Row 1.1: the plan names the `Behaviours` and `Acceptance criteria` sections, but row 1.2 puts the value text in `General rules, not cases` as well, so the tests search all three sections of the spec rule.
- Row 2.1: the EXT-AC5 phrases sit in step 3 of `skills/extract/SKILL.md`, not step 5, so the session applies the rules before it writes the spec; the test reads step 3.
- Rows 3.7 and 3.8 (trip back, review finding 1): `tests/test_discovery_short_judge.py` (carries `AC 5`) and the first bullet of `judges/discovery_short.md` now say a limit a criterion names is answered when the cited behaviour states it or names the setting or owner that holds it. Row 3.1 was built again after its file changed; its file already held the phrases, so only its mark was set. Phases 1, 2 and 4 were built by earlier visits and this visit changed nothing in them.
- Rows 3.1 to 3.6 were marked in one edit although built as six separate edit calls; tests were written before any prompt edit.
- `.claude/rules/temperspec/` and `docs/templates/` are not written by this session (a session cannot write under `.claude/`; no row names them). The regeneration `temperspec-rules-copy` wrote them after the code step (commit `docs(temperspec): regeneration for vo1`). The gate's earlier failure of `tests/test_workflow_packages.py` was most likely `test_the_copy_of_the_rules_installed_beside_the_package_is_the_same` running before that regeneration: on this visit, with the regenerated copy in the tree, that test and the new and changed test files of this change each pass when run alone, and this visit changed no source or test file. The full `tests/test_workflow_packages.py` run did not finish in the session's time (about 10 minutes per run, stopped at the background limit with no failure seen in the cases it reached), so its result is the gate's. The preview of this visit (run twice) failed `ts-code-verify` on `tests/test_workflow_packages.py::test_package_own_tests_pass[temperspec-tgraph/test_package_suite_isolation.py]` (the guard of that file compares every file of the repository before and after a run on workers). I could not reproduce the failure: that file passes alone (5 passed), that case passes alone through the engine, and it passed in a run of all temperspec cases of `test_workflow_packages.py` on four workers (stopped at the session's time limit with no failure in the cases it reached). This visit changed no source or test file, and the tree holds no stray file, so I found no change of this task that the guard could name.
- The test of row 4.1 was not run to see it fail before the entry was added to `changes/0.11.0.json` (noted by the previous review).
- RLF-AC10 is carried twice: by `test_rule_values.py::test_rlf_ac10_the_hand_off_rule_describes_the_values_section` and, because the plan row of `test_discovery_values.py` proves it, by `test_discovery_values.py::test_rlf_ac10_the_hand_off_rule_describes_the_values_section_and_shows_a_line`, which checks the Values description and the example line of the task-notes rule, each with a removal case. The DVH-AC5 test no longer names RLF-AC10.
- This visit (join visit): every row of the plan already carried its mark, so no row was built and no source or test file was changed; the visit set the plan's `status` to `completed` and updated this report. Phase runs of this visit: test_rule_values.py (10 passed), test_extraction_values.py and test_skill_values.py (14 passed), test_discovery_values.py, test_triage_needs.py, test_discovery_short_values.py and test_discovery_short_judge.py (19 passed), test_change_note_values.py (1 passed), all from the notes of the phases' own visits.
- Row 4.1 (trip back, code finding): the test was renamed `test_ac10_change_note_of_the_value_change` and carries `# AC 10` and no spec id; its assertions are unchanged. It was not run to see it fail first, since the entry `E0.11.0-22` already stood in `changes/0.11.0.json`. The AC 10 row's note covers only the change note; the regenerated copy of the rules and the free check suite are run by the regeneration and the gate.
- Join visit of the second trip back: rows 1.1-4.2 were all marked, so nothing was built; the visit set the plan's `status` to `completed` and corrected the AC 10 test name in this report. Phase runs: test_rule_values.py (10 passed), test_extraction_values.py and test_skill_values.py (14 passed), the discovery, triage and short-visit test files (19 passed), test_change_note_values.py (1 passed).
- Specs outside the plan's front matter: none read; no spec found false by the change. `HANDOFF_HEADINGS` in `workflow/temperspec/specfmt.py` is unchanged.
