# Code report: fr1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/temperspec-tgraph/tests/test_failing_test_comparison_run.py::test_ftc_ac3_seven_failures_name_five_whatever_the_base_did` |
| AC 2 | done | `plugins/temperspec-tgraph/tests/test_failing_test_second_run.py::test_ftc_ac7_a_failing_test_is_run_once_more_by_name_and_nothing_else` |
| AC 3 | done | `plugins/temperspec-tgraph/tests/test_failing_test_second_run.py::test_ftc_ac8_a_command_whose_only_failing_test_passes_the_second_run_passes` |
| AC 4 | done | `plugins/temperspec-tgraph/tests/test_failing_test_base_by_name.py::test_ftc_ac10_each_test_that_failed_twice_is_run_alone_at_the_base` |
| AC 5 | done | `plugins/temperspec-tgraph/tests/test_failing_test_no_time.py::test_ts_code_notime_the_code_gate_says_that_no_time_was_left` |
| AC 6 | done | `plugins/temperspec-tgraph/tests/test_run_first.py::test_vcg_ac16_a_failed_run_first_command_holds_back_the_long_one` |
| AC 7 | done | `plugins/temperspec-tgraph/tests/test_failing_test_outside_answer.py::test_ftc_ac14_the_two_names_of_an_answer_are_run_by_name_and_alone_at_the_base` |
| AC 8 | done | `plugins/temperspec-tgraph/tests/test_failing_test_counts.py::test_ftc_ac12_the_facts_give_the_counts_and_no_test_name` |
| AC 9 | done | `plugins/temperspec-tgraph/tests/test_failing_test_second_run.py::test_ftc_ac8_a_test_that_fails_twice_keeps_the_command_from_passing` |
| AC 10 | done | No test through a public entry point exists, because the criterion is about the ids and sizes of the specs, which no user or caller of the system runs. |

## Verification

The plan's commands, as the phases' own test runs showed them before the gate's preview:

- `cd plugins/temperspec-tgraph && python -m pytest`: not run whole by any phase. The test files the phases' rows name passed (repository commands and run-first 39; comparison run, second run, base by name, no time, outside answer and comparison outcome 83; comparison answer and counts 15; run-first 15; the gate-criteria, code-base, own-declaration and no-time files).
- `cd plugins/tempergraph/engine && python -m pytest`: not run whole by any phase. The form, release-content and version-places test files passed.
- `ruff check plugins/temperspec-tgraph plugins/tempergraph/engine/tests`: the phases ran `ruff check` on the package's source and test files they changed, with no finding.

The join, for the two blocking review findings:

- Finding 1 (a run by name drops the command's options): a command with a further word that is no existing file or folder has no run by name and is compared whole (RCM-B22, `traceability.run_named`; FTC-AC19 and RCM-AC22 carry the cases).
- Finding 2 (the outcome gate starts a new named run): what the code gate's second run and runs alone read is kept in `.tempergraph/verification/second.json` and the outcome gate starts neither again (FTC-B18, VCG-B2; FTC-AC18 and VCG-AC2 carry the cases, also with the output files removed).
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_failing_test_second_run.py tests/test_repository_commands.py`: 46 passed. No source or test file was edited in the join.

## Deviations

- Phase 1: one stray `python3 - --version` call was denied for approval; nothing depended on it.
- Phase 2: `test_failing_test_comparison_outcome.py`, which no row names, was run too, because OGT-AC31 depends on the reworded line.
- Rows 2.21 and 4.6: a failing command with tests that passed again also gets a pass finding that names them (FTC-B9). The engine keeps 200 characters of a finding's message, so these messages start with the names, leave the command to the finding's place, and are spread over several findings when the names are long.
- Row 5.8: the README section heading is now "A command that fails at the gate". `stamp.json` was not regenerated, because no row names it.
- Seen and not changed (section 0 of the plan): with `observe.check_output = off`, a whole run at the base that is answered from an earlier run has no output file, so no failing test is read there and the command is not judged environmental.

## Specs read outside the plan

No behaviour found in them is made false by the change.

- `proving-tests-at-the-base.spec.md` (PTB-B18, PTB-AC15): a command whose failing tests all pass the second run is counted as passed (FTC-B10), so it has not failed in the code check and PTB-B18 does not apply to it. The words of PTB-AC15, "a verification command that exits non-zero", describe a fixture with no `run_named`.
- `runner-not-started.spec.md`, `check-commit-reads.spec.md`, `file-removal.spec.md`, `plan-rows.spec.md`, `prepare.spec.md`, `regeneration.spec.md`, `file-spec-index.spec.md`, `traceability-matrix.spec.md`: the lines that name the base commit, the declaration file or the changed files.
- Engine specs `command-turns.spec.md` (TRN-B27), `command-turn-short.spec.md`, `long-commands-warning.spec.md`, `ci-suite-results.spec.md` (CIS-B26): the lines that name the keys of `tempergraph.commands.json`.
- Engine specs `blueprint-and-scaffold.spec.md` and `decision-reasons.spec.md`: the one line of each that a search for the change's words finds is about another subject.
