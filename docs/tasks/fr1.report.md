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

The plan's three commands were not run by the phases. In one visit the gate's preview was started once and was stopped at the session shell's background time limit, after about 20 minutes, with no output, so it gave no result for either suite. The gate runs the three commands itself.

The phases' own runs, as their notes give them:

- Phase 1: the package's repository-command tests, 21 passed; ruff clean on the two changed files.
- Phase 2: the five failing-test files of the comparison run, second run, base by name, no time and outside answer, 67 passed, then 25 passed for the no-time file after one added assertion.
- Phase 3: the counts and comparison-answer test files, 15 passed; ruff clean on the package.
- Phase 4: the run-first test file, 15 passed; ruff clean on the package.
- Phase 5: the package's gate-criteria, code-base and own-declaration test files, 2861 passed; the engine's form test with the other files of the run-first command, 81 passed in 72 s, under the 120 s of the plan.

This visit:

- The no-time, change-note content and traceability-brief test files of the package: 29 passed and 1 failed, the change-note content test (see Deviations). The change-note content test passed after the fix.
- The engine's release-content and version-places test files: 64 passed.
- `ruff check plugins/temperspec-tgraph`: passed.

The visit after the gate's failed suites:

- The package's comparison-outcome, comparison-run, no-time, base-failures and outcome-pause test files: 71 passed, after the OGT-AC31 case failed first.
- `ruff check plugins/temperspec-tgraph plugins/tempergraph/engine/tests`: passed.

The visit after the review of the passed-again findings:

- The new long-name cases of `test_failing_test_second_run.py` failed first (3 failed, 13 passed).
- The package's second-run, base-by-name, no-time, counts, comparison-run, comparison-outcome, comparison-answer, outside-answer and run-first test files: 103 passed.
- After the added `RCM-AC19` case, the repository-commands and second-run test files: 39 passed.
- `ruff check plugins/temperspec-tgraph plugins/tempergraph/engine/tests`: passed.

The visit after the review of the run-alone evidence:

- The package's base-by-name test file: 13 passed, with no source change.
- `ruff check plugins/temperspec-tgraph plugins/tempergraph/engine/tests`: passed.
- The gate's preview was started once and was stopped after one hour, its background time limit, with no output, so it gave no result for either suite.

The visit after the review verdict (two blocking findings):

- The four new `VCG-AC2` cases of `test_failing_test_second_run.py` failed first: the outcome check started a second run by name on an unchanged tree, and with the output files removed it ran the whole command at the base. With the fix of the kept second run, one case still failed (a test run alone at the base has no output left either) until that verdict was kept too.
- The package's second-run, base-by-name, no-time, counts, comparison-run, comparison-outcome, comparison-answer, outside-answer, run-first, outcome-pause, verification-commands-run and repository-commands test files: 178 passed.
- `ruff check plugins/temperspec-tgraph plugins/tempergraph/engine/tests`: passed.
- The gate's preview was started once and was stopped after 40 minutes, its background time limit, with no output, so it gave no result for either suite.

## Deviations

- Review finding 1 is open, and the fault is upstream, in discovery: RCM-B19 (`failing-test-declarations.spec.md`) has a named run put the entry's command in place of `{command}`, and its first scenario and RCM-AC19 drop `-q tests`. An option of the verification command that changes a test's verdict (`-W error`, `--runxfail`, `--doctest-modules`, `-o`, `-p`) is therefore lost, and a test that always fails under it passes the second run and is counted as failed once and passed once (rows 1.8 and 2.21). Sending such a command to the whole comparison makes RCM-B19, RCM-AC19 and FTC-B7 false, so no code was changed for it.
- Review finding 2, row 2.21 and section 0 of the plan: the second run is still asked for with no reuse, and the package keeps what it read in `.tempergraph/verification/second.json` (`verification.py`), by the identity of the gate run. The outcome gate, answered with that run, takes the kept reading and the kept verdicts of the runs alone at the base and starts none of them (VCG-B2). The hand-off's U5 says that each gate judges its own runs; on an unchanged tree the outcome gate now judges the code gate's.
- Seen and not changed: with `observe.check_output = off`, a whole run at the base that is answered from an earlier run has no output file, so no failing test is read there and the command is not judged environmental.
- Join: in `test_failing_test_base_by_name.py`, the `FTC-AC10` test of two tests that each fail twice now carries `FTC-AC5` and asserts the whole evidence line of the environmental result, with a long command and long test ids. A new `FTC-AC3` case there has 7 failures run alone at the base, with none and with 2 of them failing there; the seven-failure cases for those two base results ran the whole command only.
- Phase 2: a failing command with tests that passed again also gets a pass finding that names them (FTC-B9). The second-run test helper has a `base_files` option. The phase had also dropped the new names from the message of a failure compared by a whole base run; the join put them back (below).
- Phase 4: the per-command body of `_run_commands` moved into a helper `_run_one`. When a command is held back, `code_check` replaces the finding of the base runs for `ts-code-without` with a "not decided" one that names the failed run-first command, so it reads as the other two criteria do.
- Phase 5: the README section heading is now "A command that fails at the gate". `stamp.json` was not regenerated, because no row names it.
- Join: the previous review found that the release summary and highlights of `plugins/temperspec-tgraph/changes/0.11.0.json` did not mention the no-time wording (row 5.7). The highlights now state it, with the counts and the `run_first`, `long_commands`, `names` and `run_named` declarations.
- Join: the `line` of entry `E0.11.0-2` in the same file had more than 25 words and failed `test_change_notes_content.py`; it is shortened.
- Join: every no-time test entered at a private function, so one test through the code gate's check was added to `test_failing_test_no_time.py` (the file of rows 2.7 and 2.12 to 2.17) for AC 5.
- Join: the gate's suites failed on `test_failing_test_comparison_outcome.py` (OGT-AC31), a file no row names and no phase ran. The run log cuts the outcome check's evidence before the names line, so the failing test was no longer named there. The message of a failure compared by a whole base run names the new tests again, counted as on the names line (`checks.py`, row 2.20).
- Join: the engine keeps 200 characters of a finding's message, so the findings that name the passed-again tests lost the names of a long command or test id. Their messages now start with the names and leave the command to the finding's place. FTC-B9 says "a finding"; names too long for one message are spread over several findings of the same criterion, in order, with the count of the others on the last (`checks.py`, rows 2.21 and 4.6).
- Join: `test_repository_commands.py` has one more `RCM-AC19` case, which asserts what the code check asks to run and not only the built command, and the `FTC-AC8` test also carries `ts-code-verify`.

## Specs read outside the plan

No behaviour found in them is made false by the change.

- `proving-tests-at-the-base.spec.md` (PTB-B18, PTB-AC15): a command whose failing tests all pass the second run is counted as passed (FTC-B10), so it has not failed in the code check and PTB-B18 does not apply to it. The words of PTB-AC15, "a verification command that exits non-zero", describe a fixture with no `run_named`.
- `runner-not-started.spec.md`, `check-commit-reads.spec.md`, `file-removal.spec.md`, `plan-rows.spec.md`, `prepare.spec.md`, `regeneration.spec.md`, `file-spec-index.spec.md`, `traceability-matrix.spec.md`: the lines that name the base commit, the declaration file or the changed files.
- Engine specs `command-turns.spec.md` (TRN-B27), `command-turn-short.spec.md`, `long-commands-warning.spec.md`, `ci-suite-results.spec.md` (CIS-B26): the lines that name the keys of `tempergraph.commands.json`.
