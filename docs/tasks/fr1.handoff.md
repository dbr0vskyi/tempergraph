# Hand-off: fr1

## Problem

A verification command that fails is settled by running the whole command again at the base commit, so one failure by load, chance or a forgotten generated file costs hours, a chance failure decides a verdict, and the step is often told only the last 120 characters of the output. The task has the failing tests named, run again by name here and alone at the base, and a short command run before a long one, in `plugins/temperspec-tgraph` and `tempergraph.commands.json` only.

## Gaps closed

- G1: `plugins/temperspec-tgraph/docs/specs/failing-test-comparison.spec.md` (FTC-B3, FTC-B5, FTC-B9)
- G2: `plugins/temperspec-tgraph/docs/specs/failing-test-declarations.spec.md` (RCM-B19, RCM-B20), a new spec that also takes RCM-B16 and RCM-B17, split from `repository-commands.spec.md` to keep it within its size budget
- G3: `plugins/temperspec-tgraph/docs/specs/failing-test-comparison.spec.md` (FTC-B7 to FTC-B10, FTC-B14, FTC-B17) and `plugins/temperspec-tgraph/docs/adr/a-failing-test-is-settled-by-running-it-again-by-name-and-at-the-base.adr.md`
- G4: `plugins/temperspec-tgraph/docs/specs/failing-test-comparison.spec.md` (FTC-B1, FTC-B2, FTC-B11, FTC-B12) and `plugins/temperspec-tgraph/docs/specs/code.spec.md` (ts-code-spend)
- G5: `plugins/temperspec-tgraph/docs/specs/code.spec.md` (ts-code-basetime, ts-code-notime, ts-code-late, ts-code-nobase, ts-code-evidence)
- G6: `plugins/temperspec-tgraph/docs/specs/verification-commands.spec.md` (VCG-B13 to VCG-B16, VCG-B10 to VCG-B12), `repository-commands.spec.md` (RCM-B21) and `code.spec.md` (ts-code-previewed, ts-code-rerun and ts-code-leftrun, which now name the held-back long command)
- G7: `plugins/temperspec-tgraph/docs/specs/failing-test-comparison.spec.md` (FTC-B15, FTC-B12)
- G8: `plugins/temperspec-tgraph/docs/specs/failing-test-comparison.spec.md` (FTC-B13)
- G9: `plugins/temperspec-tgraph/docs/adr/a-failing-test-is-settled-by-running-it-again-by-name-and-at-the-base.adr.md`, with a pointer line in the record it replaces and in the runner record

## Uncertainties closed

- U1: Answered: option a at the pause, given by the operating agent and not by the owner. `.github/ci-suite-source.py` stays as it is; criterion 7 holds for any outside answer that carries names (FTC-B15), and a failing answer that carries none is compared by the whole command at the base, as today (FTC-B15, FTC-B12)
- U2: Answered: a run-first command that fails did start, so VCG-B9 (nothing started) does not apply: it is judged as any verification command, with the second run and the base runs where declared, the verification criterion takes its failure (VCG-B16), and the long commands it holds back are named `not run` (VCG-B14, VCG-B15)
- U3: Assumed: the gate runs a run-first command before a long command of its folder whether or not the plan lists it; it counts in evidence, reuse, starts and seconds, and not in the list of passed commands of VCG-B4 (VCG-B13, VCG-B16). If wrong: it runs only when the plan lists it, and VCG-B13 and VCG-B16 change
- U4: Assumed: a test is counted as passed only when the second run finished, ran a test and exits 0 or names a given test. A finished second run that ran no test, or failed naming none, counts nothing and the whole command is compared (FTC-B8, FTC-B12); one that did not start or finish fails the check with no run at the base (FTC-B17). If wrong: a chance failure is read as a defect, or a test that did not run as passed
- U5: Assumed: each gate judges its own runs; a command passed by its second run gets no `proceed` record, a record covers only tests that stayed failing (FTC-B6), and the outcome check names every test a gate read as failed once and passed once, also when its own runs pass (FTC-B14). If wrong: the outcome gate repeats or drops what the code gate found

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
- Where the base also fails some of the tests, a failing command's evidence names those not found failing there and counts the others; an environmental result names all that stay failing (FTC-B3, FTC-B5)
- A failing outside answer with no names is compared by the whole command at the base, as today. The cheaper way on the machine, a run-first command of its folder where one is declared, runs before the source is asked (VCG-B13, FTC-B12)
- Criterion 4 names the cases for a whole run at the base. A second run that runs none of the names, or fails naming none, is read as names that cannot be passed on (FTC-B12); one that does not start or finish runs nothing at the base (FTC-B17)

## Architectural behaviours

- EWB-B6: met. The change is in the package and the repository's declaration; the engine is asked only for runs it already makes
- EWB-B7: met. Named runs and run-first commands stay in the package
- PNT-B1: met. Test names and run-first commands come from the repository's declaration; the package names no command

## Inferred behaviours

- ts-code-basetime: read in `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 3333 and 3347): the base run asks for at least the gate run's seconds (CHK-B12)
- ts-code-late: read in `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 3328-3330 and 3469-3475): a command not started is reported as "refused, or out of time"; the stated cause follows criterion 5
- FTC-B17: from the neighbouring rule ts-code-nobase, where a command that was not compared fails and retries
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
- The second run is made on the machine (FTC-B7): whether it asks for no reuse, and whether a stored one answers a later gate on the same tree
- A finding's message is clipped at 200 characters, so the names go in the evidence lines
- A named run with an option word such as `-n 0`, or with many files, is long to the engine and takes the machine's turn (TRS-B2)
- A preview in which the engine leaves a run-first command, a second run or a run by name at the base to the gate
- With the `names` pattern this repository is to declare for the engine suite (triage A1), a failing CI answer, which names no test, is a retry under FTC-B4 also where the base fails too; today, with no reading declared, exit codes judge it and can pause the run
- A second run that names a failing test it was not given; runs that stop at the first failure
- Whether the pull request description lists tests that failed once and passed once; no criterion asks
- Whether the starts and seconds of VCG-B5 count second runs and runs by name at the base
- What the code prompt has the session report as `tests_passed` for a previewed command that exits non-zero and passes by its second run (ts-code-left)
- This repository's declaration: `names` and `run_named` for its `test_file_commands`, a `run_first` entry for the engine folder's form tests (under two minutes unloaded) and a test that fails when a named file is gone
- `plugins/temperspec-tgraph/outcome.json` holds the texts of `ts-verify` and `ts-code-verify` and must follow the reworded rows; each new `ts-code-` row needs a test that carries its id
- The change note in `plugins/temperspec-tgraph/changes/0.11.0.json`, the renewed generated files and any guide that describes a failing command

## Reach

- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 3173-3194, 3254-3286, 3324-3483): the finding classes, the `proceed` records, the comparison and the run of the plan's commands
- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 3727-3890, 4106-4170): the code check, the wording for commands not started and the outcome check
- `plugins/temperspec-tgraph/workflow/temperspec/traceability.py` (lines 1-180): reads the declaration and the failing names
- `plugins/temperspec-tgraph/workflow/temperspec/verification.py` (whole file): the tally of starts, the list of passed commands and the files kept under `.tempergraph/verification/`
- `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 95-148, 440-490): how a command's words are resolved and which declaration keys are warned about; not changed

## Reading list

- `plugins/temperspec-tgraph/docs/specs/failing-test-comparison.spec.md` (FTC-B1 to FTC-B15, FTC-B17): the judgements the plan implements
- `plugins/temperspec-tgraph/docs/specs/verification-commands.spec.md` (VCG-B10 to VCG-B16): run-first commands
- `plugins/temperspec-tgraph/docs/specs/failing-test-declarations.spec.md` (RCM-B16 to RCM-B20): how names are read and tests run by name
- `plugins/temperspec-tgraph/docs/specs/repository-commands.spec.md` (RCM-B15, RCM-B21): the runner's end and the run-first commands
- `plugins/temperspec-tgraph/docs/specs/code.spec.md` (ts-code-verify, ts-code-signature, ts-code-nobase to ts-code-late, ts-code-previewed, ts-code-rerun, ts-code-leftrun): the changed rows
- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 3173-3483): where failing commands are compared
- `plugins/temperspec-tgraph/workflow/temperspec/traceability.py` (lines 1-180): where the declaration is read
- `plugins/temperspec-tgraph/outcome.json` (lines 128-141, 1660-1680): the criterion texts that follow the specs
- `tempergraph.commands.json` (all entries): the repository's declaration to extend
- `plugins/temperspec-tgraph/tests/test_failing_test_comparison_run.py` (lines 1-135): the stand-in runs of the comparison
- `plugins/temperspec-tgraph/tests/test_code_base.py` (lines 296-325): holds `outcome.json` and the code spec rows together
- `plugins/temperspec-tgraph/tests/test_gate_criteria.py` (lines 1-110): each package fact needs a test with its id
- `plugins/temperspec-tgraph/tests/test_outcome_pause.py` (lines 150-210): OGT-AC28 uses a command with no names
