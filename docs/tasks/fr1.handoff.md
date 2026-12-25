# Hand-off: fr1

## Problem

A verification command that fails is settled by running the whole command again at the base commit, so one failure by load, chance or a forgotten generated file costs hours and decides a verdict, and the step is often told only the last 120 characters of the output. The task has the failing tests named, run again by name here and alone at the base, and a short command run before a long one, in `plugins/temperspec-tgraph` and `tempergraph.commands.json` only. The branch holds code for it, which the code step sent back because a run by name drops the options of the verification command (closed by RCM-B22); the code does not yet follow RCM-B22 or the choice of names in FTC-B3.

## Gaps closed

- G1: `plugins/temperspec-tgraph/docs/specs/failing-test-comparison.spec.md` (FTC-B3, FTC-B5, FTC-B9)
- G2: `plugins/temperspec-tgraph/docs/specs/failing-test-declarations.spec.md` (RCM-B19, RCM-B20, RCM-B22), a new spec that also takes RCM-B16 and RCM-B17, split from `repository-commands.spec.md` to keep it within its size budget
- G3: `plugins/temperspec-tgraph/docs/specs/failing-test-comparison.spec.md` (FTC-B7 to FTC-B10, FTC-B14, FTC-B17, FTC-B18) and `plugins/temperspec-tgraph/docs/adr/a-failing-test-is-settled-by-running-it-again-by-name-and-at-the-base.adr.md`
- G4: `plugins/temperspec-tgraph/docs/specs/failing-test-comparison.spec.md` (FTC-B1, FTC-B2, FTC-B11, FTC-B12) and `plugins/temperspec-tgraph/docs/specs/code.spec.md` (ts-code-spend)
- G5: `plugins/temperspec-tgraph/docs/specs/code.spec.md` (ts-code-basetime, ts-code-notime, ts-code-late, ts-code-nobase, ts-code-evidence)
- G6: `plugins/temperspec-tgraph/docs/specs/verification-commands.spec.md` (VCG-B13 to VCG-B16, VCG-B10 to VCG-B12), `repository-commands.spec.md` (RCM-B21) and `code.spec.md` (ts-code-previewed, ts-code-rerun and ts-code-leftrun, which name the held-back long command)
- G7: `plugins/temperspec-tgraph/docs/specs/failing-test-comparison.spec.md` (FTC-B15, FTC-B12)
- G8: `plugins/temperspec-tgraph/docs/specs/failing-test-comparison.spec.md` (FTC-B13)
- G9: `plugins/temperspec-tgraph/docs/adr/a-failing-test-is-settled-by-running-it-again-by-name-and-at-the-base.adr.md`, with a pointer line in the record it replaces and in the runner record

## Uncertainties closed

- U1: Answered: option a at the pause, given by the operating agent and not by the owner. `.github/ci-suite-source.py` stays as it is; criterion 7 holds for any outside answer that carries names (FTC-B15), and a failing answer that carries none is compared by the whole command at the base, as today (FTC-B15, FTC-B12)
- U2: Answered: a run-first command that fails did start, so VCG-B9 (nothing started) does not apply: it is judged as any verification command, with the second run and the base runs where declared, the verification criterion takes its failure (VCG-B16), and the long commands it holds back are named `not run` (VCG-B14, VCG-B15)
- U3: Assumed: the gate runs a run-first command before a long command of its folder whether or not the plan lists it; it counts in evidence, reuse, starts and seconds, and not in the list of passed commands of VCG-B4 (VCG-B13, VCG-B16). If wrong: it runs only when the plan lists it, and VCG-B13 and VCG-B16 change
- U4: Assumed: a test is counted as passed only when the second run finished, ran a test and exits 0 or names a given test. A finished second run that ran no test, or failed naming none, counts nothing and the whole command is compared (FTC-B8, FTC-B12); one that did not start or finish fails the check with no run at the base (FTC-B17). If wrong: a chance failure is read as a defect, or a test that did not run as passed
- U5: Answered: on a tree unchanged but for the run's notes the outcome gate starts no process for a command the code gate ran (`plugins/temperspec-tgraph/docs/specs/verification-commands.spec.md`, VCG-B2), so it judges a failed run it is given by what the earlier check's second run and runs alone read (FTC-B18); on a changed tree it judges its own runs. A command passed by its second run gets no `proceed` record, a record covers only tests that stayed failing (FTC-B6), and the outcome check names every test a gate read as failed once and passed once (FTC-B14)

## Changed documents

- `plugins/temperspec-tgraph/docs/specs/failing-test-comparison.spec.md`
- `plugins/temperspec-tgraph/docs/specs/failing-test-declarations.spec.md`: new, split from `repository-commands.spec.md` with RCM-B16 and RCM-B17
- `plugins/temperspec-tgraph/docs/specs/repository-commands.spec.md`
- `plugins/temperspec-tgraph/docs/specs/verification-commands.spec.md`
- `plugins/temperspec-tgraph/docs/specs/code.spec.md`
- `plugins/temperspec-tgraph/docs/specs/outcome-gate.spec.md`
- `plugins/temperspec-tgraph/docs/specs/overview.spec.md`
- `plugins/temperspec-tgraph/docs/adr/a-failing-test-is-settled-by-running-it-again-by-name-and-at-the-base.adr.md`: new
- `plugins/temperspec-tgraph/docs/adr/a-failure-is-environmental-only-when-the-same-tests-fail-at-the-base.adr.md`: one pointer line
- `plugins/temperspec-tgraph/docs/adr/a-command-whose-runner-did-not-start-is-environmental.adr.md`: one pointer line

## Decisions

- G9: answered a (by the operating agent at the pause, not by the owner): the criteria are followed, and a new record, proposed until the owner accepts or refuses it, replaces the accepted one
- U1: answered a (by the operating agent at the pause, not by the owner): the CI source is not changed; a later request of its own makes its failing answer carry test names
- Numbers: at most 5 names, each cut after 120 characters (as the code does today, FTC-B3), and at most 10 tests run by name (FTC-B7), the task's proposed design
- A command whose failing tests all pass the second run is passed with a named finding (FTC-B10), not paused (option C of the record)
- Tests are run by name only when the gate run ran tests and ended as declared for a failed test (RCM-B15), and an entry that declares no such end declares no named run (RCM-B19, RCM-B20). The failures of an interrupted or uncollected suite cannot all be read, which criterion 4 sends to the whole command (FTC-B7, FTC-B12)
- A command that holds, after its entry's command, a word that is no file or folder, such as `-W error` or `-q`, is not run by name and is compared whole (RCM-B22). The send-back allows this or carrying the words into the named run; carrying them needs a parser for each tool, since an option's value can be a path (option D of the record)
- A repository keeps an option in named runs by listing the command with it under `test_file_commands`, ahead of the command without it (RCM-B16, RCM-AC22)
- A failing test is named whatever the base did, also one the base fails, which the evidence says (criterion 1). When more than 5 stay failing, those the base fails are left out first, so that a failure of the change is not crowded out (FTC-B3)
- A failing outside answer with no names is compared by the whole command at the base, as today. The cheaper way on the machine, a run-first command of its folder where one is declared, runs before the source is asked (VCG-B13, FTC-B12)
- Criterion 4 names the cases for a whole run at the base. A second run that runs none of the names, or fails naming none, is read as names that cannot be passed on (FTC-B12); one that does not start or finish runs nothing at the base (FTC-B17)

## Architectural behaviours

- EWB-B6: met. The change is in the package and the repository's declaration; the engine is asked only for runs it already makes
- EWB-B7: met. Named runs and run-first commands stay in the package
- PNT-B1: met. Test names and run-first commands come from the repository's declaration; the package names no command

## Inferred behaviours

- ts-code-basetime: read in `plugins/temperspec-tgraph/workflow/temperspec/checks.py` at the base branch (lines 3333 and 3347): the base run asks for at least the gate run's seconds (CHK-B12)
- ts-code-late: read in `plugins/temperspec-tgraph/workflow/temperspec/checks.py` at the base branch (lines 3328-3330 and 3469-3475): a command not started is reported as "refused, or out of time"; the stated cause follows criterion 5
- FTC-B17: from the neighbouring rule ts-code-nobase, where a command that was not compared fails and retries
- FTC-B18: from VCG-B2; read in `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 3393-3397 and 3523-3525) and `verification.py` (lines 123-173), tested in `plugins/temperspec-tgraph/tests/test_failing_test_second_run.py` (lines 207-228)
- RCM-B22: from criterion 4 (names that cannot be passed on go to the whole command); read in `plugins/temperspec-tgraph/workflow/temperspec/traceability.py` (lines 154-170): a named run is built from the entry's command, so the command's other words are lost
- VCG-B16: from the neighbouring rules VCG-B1 to VCG-B5 (U3)
- RCM-B20: from the neighbouring rule RCM-B17, where a declaration that cannot be read declares nothing

## Open questions

- None

## Left to the plan

- U6: the numbers are stated in FTC-B3 and FTC-B7; the plan keeps them
- U7: how the counts of FTC-B13 fit the 20 facts of 200 characters beside the `proceed` records and the outcome check's gap facts, across attempts and trips back; the engine's `facts` verb does not print check facts (`plugins/tempergraph/engine/src/tempergraph/cli/main.py`, lines 1271-1279), so a reader takes them from the run's state
- U8: the field names are `run_named` and `run_first` (RCM-B19, RCM-B21); a name that cannot be passed on sends the command to the whole comparison (FTC-B7)
- Where the names read as failed once and passed once are kept for the outcome check (FTC-B14) without entering the facts
- The seconds a run of one test at the base needs before it starts; ts-code-basetime is about the whole command only
- How the words after the entry's command are checked for files and folders (RCM-B22), and the kept cases that run by name a command with such a word (`test_repository_commands.py`, lines 350-384: `-q tests`, `--watch=false`; their folders must exist)
- How the names are chosen where the base fails some tests (FTC-B3), and the kept case that asserts such a test is not named (`test_failing_test_base_by_name.py`, lines 56-61)
- `plugins/temperspec-tgraph/README.md` (line 84) says `{command}` stands for the command: it stands for the entry's command, and a command with other words is compared whole; the change note says the same
- A listed command that itself holds a test selection makes a named run that runs that selection too (the record's risk of a named run that runs other tests)
- A finding's message is clipped at 200 characters, so the names go in the evidence lines
- A named run with an option word such as `-n 0`, or with many files, is long to the engine and takes the machine's turn (TRS-B2)
- A preview in which the engine leaves a run-first command, a second run or a run by name at the base to the gate
- With the `names` pattern this repository declares for the engine suite (triage A1), a failing CI answer, which names no test, is a retry under FTC-B4 also where the base fails too
- A second run that names a failing test it was not given; runs that stop at the first failure
- A gate run that the engine kills at its limit may be the change's own hang; ts-code-notime speaks of a comparison that found no time
- A whole run at the base answered from an earlier run with `observe.check_output = off` has no output file, so no failing name is read there
- Whether the pull request description lists tests that failed once and passed once; no criterion asks
- Whether the starts and seconds of VCG-B5 count second runs and runs by name at the base
- What the code prompt has the session report as `tests_passed` for a previewed command that exits non-zero and passes by its second run (ts-code-left)

## Reach

- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 3178-3353): the finding classes, fix texts, `proceed` records and the no-time test
- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 3355-3586): the named run, the kept reading, the second run, the runs alone and the comparison
- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 3594-3700, 4018-4151, 4404-4491): the names lines, the tally, the run of the plan's commands, the code check and the outcome check
- `plugins/temperspec-tgraph/workflow/temperspec/traceability.py` (lines 98-216): the entry of a command, the build of a named run, run-first commands and failing names
- `plugins/temperspec-tgraph/workflow/temperspec/verification.py` (lines 97-173): the tests that failed once and passed once and the kept second run
- `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 95-148, 440-490): how a command's words are resolved and which declaration keys are warned about; not changed

## Reading list

- `plugins/temperspec-tgraph/docs/specs/failing-test-declarations.spec.md` (RCM-B16 to RCM-B22, RCM-AC19, RCM-AC22): how names are read, tests run by name, and which commands have no named run
- `plugins/temperspec-tgraph/docs/specs/failing-test-comparison.spec.md` (FTC-B1 to FTC-B18, FTC-AC18 to FTC-AC20): the judgements the plan implements
- `plugins/temperspec-tgraph/docs/specs/verification-commands.spec.md` (VCG-B2, VCG-B10 to VCG-B16): reuse at the outcome gate and run-first commands
- `plugins/temperspec-tgraph/docs/specs/repository-commands.spec.md` (RCM-B15, RCM-B21): the runner's end and the run-first commands
- `plugins/temperspec-tgraph/docs/specs/code.spec.md` (ts-code-verify, ts-code-signature, ts-code-nobase to ts-code-late, ts-code-previewed, ts-code-rerun, ts-code-leftrun): the changed rows
- `plugins/temperspec-tgraph/workflow/temperspec/traceability.py` (lines 98-175): where the entry of a command is found and the named run is built
- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 3371-3530, 3594-3637): where a run by name is chosen and made, and which failing names the evidence gives
- `plugins/temperspec-tgraph/tests/test_repository_commands.py` (lines 340-399): the RCM-AC19 and RCM-AC20 cases to adjust
- `plugins/temperspec-tgraph/tests/test_failing_test_base_by_name.py` (lines 32-61): the FTC-AC3 case and the case that asserts a test the base fails is not named
- `plugins/temperspec-tgraph/tests/test_failing_test_second_run.py` (lines 19-150, 207-228): the stand-in runner, the FTC-AC7 cases and the outcome gate cases
- `plugins/temperspec-tgraph/README.md` (lines 82-86): the section on a command that fails at the gate
- `plugins/temperspec-tgraph/changes/0.11.0.json` (lines 36-57): the change note's entries and highlights
- `plugins/temperspec-tgraph/outcome.json` (lines 128-141, 1660-1680): the criterion texts that follow the specs
- `tempergraph.commands.json` (all entries): this repository's declaration
