# Code report: cc1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/temperspec-tgraph/tests/test_package_facts.py::test_ts_code_repair_the_code_prompt_states_the_four_rules_of_a_repair_visit` |
| AC 2 | done | `plugins/temperspec-tgraph/tests/test_session_record_checks.py::test_a_retry_attempt_that_edits_the_test_before_the_source_passes` |
| AC 3 | done | `plugins/temperspec-tgraph/tests/test_criterion_tests.py::test_ts_code_previewnamed_the_preview_reads_the_report_found_by_task_id` |
| AC 4 | done | `plugins/temperspec-tgraph/tests/test_criterion_tests.py::test_crt_ac21_the_naming_finding_says_which_condition_failed` |
| AC 5 | done | `plugins/temperspec-tgraph/tests/test_failing_test_no_time.py::test_ts_code_fixfiles_the_fix_of_a_failing_command_lists_the_files_of_the_failing_tests` |
| AC 6 | done | `plugins/temperspec-tgraph/tests/test_package_facts.py::test_ts_code_repair_is_a_row_of_section_7_and_the_three_specs_are_within_their_budget` |

## Verification

- `cd plugins/temperspec-tgraph && python -m pytest`: not run plainly as a whole in this session (it failed once at the gate on the fact count of `tests/test_gate_criteria.py`, mended above); the phases' own plain runs of the files their rows name passed (phase 1: `tests/test_package_facts.py`, 22 passed; phase 2: `tests/test_session_record_checks.py` and `tests/test_phase_coding.py`, 132 passed; phase 3: `tests/test_criterion_tests.py`, 15 passed; phase 4: the same file, 16 passed; phase 5: `tests/test_failing_test_no_time.py`, 32 passed). The whole command is run by the preview of the last step and by the gate.
- `cd plugins/tempergraph/engine && python -m pytest -n 0 tests/test_spec_form.py tests/test_spec_budget.py tests/test_release_content.py tests/test_docs.py`: left to the preview and the gate.
- `cd plugins/temperspec-tgraph && ruff check workflow tests`: passed ("All checks passed!") in a plain run at the join.

## Deviations

- None from the plan: every row (1.1 to 6.1) is marked 2026-12-31 and its change is in its file.
- `plugins/temperspec-tgraph/tests/test_gate_criteria.py` (no row names it): the gate's first run failed because `test_gcr_ac1_ac_1_no_gate_criterion_and_no_brief_holds_a_package_fact` pins the count of package facts at 44, and the specs of this change add three (ts-code-repair, ts-code-previewnamed, ts-code-fixfiles). The plan had read the file as holding a fixed table only. The count is now 47, with a comment naming the three; after it, that file and 12 other package test files that read specs, prompts or checks passed in plain runs.
- Repair of the previous review (`ts-code-entry`): the AC 5 test `test_ts_code_fixfiles_the_fix_of_a_failing_command_lists_the_files_of_the_failing_tests` now reaches the fix through `run_check(GATE, ctx)` of the code unit with a real repository from `test_code_base._repo`, a declared `test_file_failures` entry and scripted runs, and no longer through the private `_run_commands` with a hand-built plan. The test file passed alone after it (32 passed).
- Defect found by that test, mended in `checks.py` `_fix_files` (row 5.2's file): the engine bounds a finding's fix to 200 characters, so the closing "call the check preview once more" was cut off when two or more files were listed. The fix text now puts that instruction before the files (`...; run these alone, then call the check preview once more: <files>`), and each file's run-alone command is written in parentheses without the words "run alone:". No spec states the order of the clauses.
- Repair of the review's blocking finding 1: `_fix_files` in `checks.py` built the run-alone command with `traceability.run_named` (RCM-B19); it now uses `traceability.test_file_command` (RCM-B12), with the file written from the repository root (the folder of a leading `cd <folder> &&` prefixed), so a repository that declares `test_file_commands` and no `run_named` gets the command, and a `run_named` name filter no longer gives a command that does not run the file. `tests/test_failing_test_no_time.py` gained `test_ts_code_fixfiles_the_command_that_runs_the_file_alone_is_the_declared_test_file_command` (AC 5: no `run_named`, and a `-k {names}` filter); the file passed alone (33 passed). `changes/0.11.0.json` E0.11.0-18 `proof` now also lists `ts-code-previewnamed` and `ts-code-fixfiles` (review finding 5). The other non-blocking findings (2, 3, 4) are left as they were.
- AC 1 and AC 6 name tests that read the code prompt and the specs files directly: the prompt and the spec text are the only result those criteria state (the package's own `SAYS` / `_prove` mechanism), and no command, run or request reaches them.
- Phase notes that are no deviation but limits of the phases: in phases 3, 4 and 5 the search of the other specs (step 7) was not done by the phase; the join did it (below). In phase 5 the two new tests were written before the code but were not seen failing against unchanged code; the gate's base run of the proving test file checks that.
- The loop's drafted change (proposal `39890f422e45`) could not be read (no such branch in this checkout); the paragraph `A repair visit` of `prompts/code.md` is written from ts-code-repair, and step 6 and step 9 are reworded to read together with it. The paragraph `A failed regeneration` is word for word as it was.
- Specs read at the join, outside the plan's front matter: `verification-commands.spec.md` (VCG-B6 and its criteria: a failing `ts-code-named` withholds the commands; a preview that now decides `ts-code-named` from the report found by task id withholds them on a naming miss, which VCG-B6 already says) and `phase.spec.md` (ts-phs-order: the phase check shares `_test_first`, which now names the first source file, and ts-phs-order says nothing that this makes false). No behaviour found false.
