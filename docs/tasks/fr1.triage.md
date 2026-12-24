# Triage: fr1

## Task

Source: `batch-queue/tasks/fr1-a-failed-test-suite-is-settled-by-running-its-failing-tests-again-and-the-step-is-told-every-name.md`. A failed test suite is settled by running only its failing tests again (here and at the base), the step is told the failing tests' names, and a short command runs before a long one. The change is in `plugins/temperspec-tgraph` and in this repository's `tempergraph.commands.json`, with no engine source change.

## Acceptance criteria

1. Every name. When a verification command with a declared reading fails, the evidence the step gets names the failing tests, up to a stated number and size and then the count of the others, whatever the base did: exited 0, failed, was not compared. The order and the clip are those of FTC-B3; no other text of the output is added. A command with no declared reading is reported as today.
2. The failing tests again, alone. When a command that the repository declares as able to run named tests fails with at most a stated number of failing tests, the check runs those tests again, and nothing else, at the gate's commit. The declaration says how a command takes test names; without it nothing changes.
3. What the second run decides. A test that passes when it runs again is reported as not settled by the change: named, counted and recorded as a test that failed once and passed once, and the command neither passes silently nor sends the step back to look for a defect: the spec chooses the result (for example passed with a named finding that the outcome gate and a person see) and says why a real defect that shows only sometimes is not hidden by it. A test that fails again fails the check with its name.
4. The base, by name too. Whether a test that failed twice is the change's own fault is decided by running that test alone at the base commit, not the whole suite; a test that does not exist at the base is the change's own. The whole command runs at the base only where names cannot be read or passed on, or there are more of them than the stated number.
5. No time left is said as such. When a comparison could not be made because no time was left, the evidence says that the cause is not known and why, and the fix does not tell the step to change code for it.
6. Seconds before hours. A repository can declare a short command that a gate runs before a declared long command of the same folder; when the short one fails, the long one is not started on that attempt, by the rule and with the evidence words that VCG-B6 to VCG-B10 already give for a criterion that failed without a command. This repository declares one for the engine's folder that holds the form tests (stamps, copied rules, change notes, spec form, generated check fixtures) and runs in under two minutes on an unloaded machine; a test fails when a named file is gone.
7. An outside source stays first. Where a source outside the machine answers a command, its failing names are read and settled in the same way; the second run of the named tests is made on the machine.
8. The records can be counted. The fact the check keeps says for a failed command how many tests failed, how many passed on the second run and how many at the base, so that tests that fail by chance can be counted over runs by a reader with no model call; names go only where evidence text goes today.
9. Tests in the package's suite, each failing at the base, with stand-in commands: seven failures of which the evidence names the stated number and counts the rest, for a base that exits 0 and for one with no time left; a failure that passes when run alone; a failure that stays; one that fails at the base too; a test that is not at the base; more failures than the stated number (whole command at the base, as today); a repository with no declaration (unchanged); the short command failing (the long one not started, the evidence says so) and passing; an outside answer with two failing names. No test starts a live model session, waits on real time or pins a fixed change note id.
10. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with the spec's own prefix and defined once; each spec stays within 30,720 bytes and 400 lines.

## Intent

- Goal: a failure made by load, by chance or by a forgotten generated file costs minutes and not hours, and the step knows which tests failed
- In scope: names in the evidence; a second run of the named tests; the base comparison by name; the wording for no time left; a short command before a long one; counts in the check's facts; the three specs, this repository's declaration, the package's tests, one change note in `plugins/temperspec-tgraph/changes/0.11.0.json`, and the renewed generated files
- Out of scope: repeating a test many times to measure how often it fails; quarantining or skipping a test; the engine's turns, reuse and outside sources; engine source changes; the outcome judge; running a test at the base inside a step for the fails-on-the-base proof
- Assumptions:
  - A1: this repository's declaration gains the `names` pattern (it declares none today) and the form for running named tests, for its `test_file_commands`. If wrong: nothing in the task acts on this repository's own suites
  - A2: a run that the check cannot compare for lack of time still fails the check and retries, as `ts-code-nobase` says, and only its evidence and fix change. If wrong: the result becomes a pause and another set of behaviours is written
  - A3: the engine's existing calls are enough: a run asked with no reuse asks no outside source (OCR-B4), and a command with test names appended is allowed by the declared prefix. If wrong: the run stops and asks, naming the missing engine capability
  - A4: "a test fails when a named file is gone" means a test fails when a test file named by this repository's short command no longer exists. If wrong: the test guards the wrong list

## Existing documents

- `plugins/temperspec-tgraph/docs/specs/failing-test-comparison.spec.md`: the judgement by failing names at both gates, the evidence of names (FTC-B3, 5 names) and of counts (FTC-B5), the `proceed` record (FTC-B6); no second run, no base run by name
- `plugins/temperspec-tgraph/docs/specs/repository-commands.spec.md`: what a repository declares (RCM-B12, RCM-B15, RCM-B16); no form for running named tests, no short command
- `plugins/temperspec-tgraph/docs/specs/verification-commands.spec.md`: when a gate starts no command and what it says (VCG-B6 to VCG-B11); a failed command is not one of its reasons
- `plugins/temperspec-tgraph/docs/specs/code.spec.md`: the base comparison and its evidence (`ts-code-base`, `ts-code-passes`, `ts-code-nobase`, `ts-code-evidence`, `ts-code-spend`, `ts-code-signature`)
- `plugins/temperspec-tgraph/docs/specs/outcome-gate.spec.md`: the outcome gate judges a failing command as the code gate does (OGT-B16, OGT-B17)
- `plugins/temperspec-tgraph/docs/specs/verification-list.spec.md`: which tests the plan's verification list must run (VFL-B2)
- `plugins/temperspec-tgraph/docs/adr/a-failure-is-environmental-only-when-the-same-tests-fail-at-the-base.adr.md`: accepted; one more run of the whole command at the base, and a retry when a failing test does not fail there
- `plugins/temperspec-tgraph/docs/adr/a-command-whose-runner-did-not-start-is-environmental.adr.md`: accepted; the runner that did not start, not touched by the criteria
- `plugins/tempergraph/docs/specs/outside-command-results.spec.md`: an outside answer is the command's run with its output in a file (OCR-B11); a call with no reuse asks no source (OCR-B4)
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: the engine takes a workflow's need only as a general mechanism

## Architectural behaviours

- EWB-B6: meets. The task changes the package and the declaration only and stops if an engine capability is missing
- EWB-B7: meets. What only this workflow needs stays in its package
- PNT-B1: meets. The short command and the test names are declared by the repository; the package's checks name none of them

## Uncertainties

- U1 scope: this repository's CI source (`.github/ci-suite-source.py`) answers with one line per CI job and no test names; must it be changed so that a suite failed in CI gets names? Shapes whether criterion 7 covers this repository's source or only an answer that carries names. Route: owner
- U2 failures: when the short command fails, is it itself run again and compared by name like any command, and what does the verification criterion say, given that VCG-B9 gives it neither pass nor failure when nothing started. Shapes the behaviours of the short command. Route: docs
- U3 side effects: does the gate start the short command when the plan does not list it, and does it count in the plan's list, the evidence and the reuse rules (VCG-B2, VCG-B4)? Shapes the behaviours of the short command. Route: docs
- U4 failures: how is "passes when it runs again" read for each name, when the second run is killed, finds no time, runs no test or names no test in its output? Shapes what the second run decides. Route: code
- U5 life cycle: what do the later gates and a `proceed` answer (FTC-B6) do with a command whose tests passed on the second run, given that the outcome gate can reuse the failed run? Shapes the result the spec chooses under criterion 3 and how the outcome gate and a person see it. Route: docs
- U6 limits: the stated number of names shown, of names run again and of names run at the base. Detail of the rules. Route: plan
- U7 data: how the counts of criterion 8 fit the facts a check keeps beside the `proceed` records (20 facts of 200 characters). Detail of the record. Route: plan
- U8 names: the declaration's field names, and what happens to a test name the engine cannot take as a command word. Detail, since criterion 4 sends names that cannot be passed on to the whole command. Route: plan

## Gaps

- G1 spec update: names of the failing tests in the evidence whatever the base did (exit 0, fail, not compared). Owner: failing test comparison; FTC-B3 names only tests failing only at the gate and FTC-B5 gives counts. Findable
- G2 spec gap: the declaration of how a command takes test names. Owner: repository commands. Searched `plugins/temperspec-tgraph/docs/specs/` for "names", "test_file_commands": only the reading of names (RCM-B16). Findable
- G3 spec gap: a second run of the failing tests alone at the gate, what it decides, and the recording of a test that failed once and passed once. Owner: failing test comparison. Searched the capability list for "run again", "rerun", "flak": nothing for the package. Findable
- G4 spec update: the base run by test name, a test that is absent at the base, and when the whole command runs there. Owner: failing test comparison (FTC-B1, FTC-B2) with `ts-code-base` and `ts-code-spend` of `code.spec.md`, which run the whole command. Findable
- G5 existing behaviour: a comparison that finds no time is reported as "could not start at the base commit" or "refused, or out of time", with a fix to change code (`workflow/temperspec/checks.py`, lines 3328-3353 and 3469-3475). Owner: `code.spec.md` (`ts-code-nobase`, `ts-code-evidence`), which does not state the cause or the fix. Findable
- G6 spec gap: a declared short command that runs before a long command of the same folder and keeps it from starting. Owner: verification commands, with the declaration in repository commands. Searched the capability list and both specs for "short command", "long command", "long_commands": nothing. Findable
- G7 spec gap: failing names of an outside answer are read and settled, the second run on the machine. Owner: failing test comparison. Searched `plugins/temperspec-tgraph/docs/specs/` for "outside": nothing about names. Findable
- G8 spec gap: counts of failed, passed-on-second-run and base failures in the check's facts. Owner: failing test comparison. Searched FTC and `code.spec.md`: only the `proceed` record (`ts-code-signature`). Findable
- G9 decision needed: criteria 2, 3 and 4 against the accepted record `a-failure-is-environmental-only-when-the-same-tests-fail-at-the-base.adr.md`, which retries the step when a test failing at the gate does not fail at the base (criterion 3 does not send the step back for a test that passes on a second run) and judges by one more run of the whole command at the base (criterion 4 runs the named tests only). Owner decision

## Owner decisions

- G9: Criteria 2, 3 and 4 contradict the record `a-failure-is-environmental-only-when-the-same-tests-fail-at-the-base.adr.md`. Which holds?
  - Options: a) follow the criteria and replace the record in the same run with a new one that restates what still holds; b) keep the record and stop for a changed request
  - Default: b
  - If wrong: the run stops and nothing is built until the request is answered or changed
- U1: The CI source of this repository reports jobs and no test names. Is it in this task?
  - Options: a) leave the source as it is: names are read from any outside answer that carries them, and a CI failure without names is judged as today; b) also change the source so that its failing answer carries the failing test lines
  - Default: a
  - If wrong: suites failed in CI on this repository are not settled by name until a later task changes the source

## Route

- Deliver: code
- Route: discovery
