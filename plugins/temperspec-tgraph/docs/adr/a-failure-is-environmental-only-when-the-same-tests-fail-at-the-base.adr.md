# A failure is environmental only when the same tests fail at the base

Proposed to be replaced by [`a-failing-test-is-settled-by-running-it-again-by-name-and-at-the-base`](a-failing-test-is-settled-by-running-it-again-by-name-and-at-the-base.adr.md): the operating agent proposes it; the owner approved its merge to the integration branch on 2026-12-25.

Stands beside [`a-command-whose-runner-did-not-start-is-environmental`](a-command-whose-runner-did-not-start-is-environmental.adr.md), which decides the case in which the command's runner did not start; the retry of a command whose runner started and ran no test stands as this record decides it.

## Context

A verification command that fails at a gate is compared with the run's base commit, so that a failure the change did not cause pauses the run for a person and one it caused is retried. The accepted record [`a-failing-command-the-change-did-not-cause-is-environmental`](a-failing-command-the-change-did-not-cause-is-environmental.adr.md) decided that the comparison reads exit codes. A run on this repository showed what that cannot see: the suite exited 1 at the gate and at the base with 1 failing test at the base and 5 at the gate, and the gate paused it as environmental. The owner decided to compare failures where a repository declares how to read failing test names, and to keep the exit-code rule where it declares nothing (`batch-queue/tasks/p5-a-failure-is-environmental-only-when-the-same-tests-fail-at-the-base.md`, line 9).

This record supersedes [`a-failing-command-the-change-did-not-cause-is-environmental`](a-failing-command-the-change-did-not-cause-is-environmental.adr.md) whole. It restates each part of that decision that still holds and changes one: how the comparison decides for a command whose failing test names the repository declares a way to read.

## Current state

- The code gate runs a failing verification command once per visit at the run's base commit and judges it environmental on the same non-zero exit code, or on another code when the gate's last lines name no changed path (`plugins/temperspec-tgraph/workflow/temperspec/checks.py`, lines 2998-3036; rows `ts-code-base`, `ts-code-touch` of `plugins/temperspec-tgraph/docs/specs/code.spec.md`).
- The outcome gate judges a failing command as the code gate does, through the same function (OGT-B16 of `plugins/temperspec-tgraph/docs/specs/outcome-gate.spec.md`; `checks.py`, lines 3402 and 3681).
- A command that ran no test is judged "verified nothing" before either exit-code branch (`checks.py`, lines 3015-3017; row `ts-code-empty`).
- The answer to a pause is recorded as digests of the command, its exit code and the failing ids in the gate's last lines, and a later gate passes only an equal record (`checks.py`, lines 2956-2980; rows `ts-code-signature`, `ts-code-answered`).
- A repository declares `exit_codes` and `pattern` for a command of `test_file_commands`, which say whether a test failed and not which (RCM-B15 of `plugins/temperspec-tgraph/docs/specs/repository-commands.spec.md`).
- A command run keeps the last 40 lines of its output and the whole output in a file the package already reads (CHK-B12 of `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`; `checks.py`, line 541).
- The engine keeps at most 20 facts of a check result, each clipped to 200 characters (`plugins/tempergraph/engine/src/tempergraph/run/checks.py`, lines 41 and 1095-1098).
- The replaced record set aside comparing failing lines, as they carry timings and temporary paths and only the last lines are kept (`a-failing-command-the-change-did-not-cause-is-environmental.adr.md`, option D).

## Forces

- C1 (constraint): Where a repository declares no way to read failing test names, a failing command is judged by the exit-code rule. Source: the owner's decision quoted in `batch-queue/tasks/p5-a-failure-is-environmental-only-when-the-same-tests-fail-at-the-base.md` (line 9)
- C2 (constraint): A wrong environmental result is a pause for a person and a wrong retry a spent attempt; a failure is never accepted in silence. Source: CHK-B14 of `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`
- C3 (constraint): The package reads a tool's output only by a pattern the repository declares. Source: the task, line 14, and RCM-B15
- C4 (constraint): A command runs at the base only when it fails at the gate, at most once per visit. Source: row `ts-code-spend` of `code.spec.md`, and OGT-B17
- C5 (constraint): Names are read from the whole output, never from the last lines alone. Source: criterion 1 of the task and CHK-B12
- F1: A change that breaks more tests than the base already fails is not paused as environmental
- F2: A person at a pause sees what was compared without reading two outputs
- F3: The package needs no parser for each test tool
- F4: A repository that declares nothing sees no change
- F5: A test that fails by chance does not decide a verdict alone

## Options considered

### A. Keep the exit-code comparison

How it works: the code stays as it is; a person reads two outputs when a pause looks wrong.
For: F4. Against: F1 and F2, as the live run showed.

### B. Compare the sets of failing test names read by a declared pattern, with the exit-code rule where nothing is declared

How it works: a pattern with one capture group in the `test_file_failures` entry of a listed command gives the names, read from the whole output of both runs; the failure is environmental only when every name failing at the gate also fails at the base; a repository that declares nothing keeps the exit-code rule and its evidence says that only exit codes were compared.
For: F1, F2 (counts in the evidence), F3, F4. Against: F5, since a test that fails by chance in one run decides a verdict.

### C. Compare names read by readers built into the package

How it works: the package parses the output of each tool it knows.
Against: breaks C3, and F3, since each tool needs a parser.

## Decision

We will take option B. The code check runs every verification command itself, whatever the step reported, and judges a command that finished at the gate with a non-zero exit by one more run of it at the run's base commit, once per visit, as before. Then:

- A command with a declared reading is judged by names read from the whole output of both runs: environmental when the base run exits non-zero and every test failing at the gate also fails at the base, whatever the two exit codes are; a retry, with evidence that names at most 5 of the tests failing only at the gate and then a count, when one does not; a retry, with evidence that no failing test was read, when the gate's output names none.
- A command with no declared reading is judged as the replaced record decided: environmental when the base run exits non-zero and either the exit code is the same as at the gate or no path the run changed appears in the gate's last lines; the evidence says that only exit codes were compared.
- In every case a command is retried when it exits 0 at the base, did not finish at the gate or at the base, or could not run at the base; a command that ran no test is "verified nothing" before either comparison.
- The check as a whole is environmental only when every failing finding is such a command; with another failing finding it is an ordinary failure that lists only what the code step can fix, and its evidence still names the environmental command.
- The outcome gate judges as the code gate does, and the answer to a pause stands at a later gate for a command with a declared reading only for failing names inside the set it was given for.

## Decision rationale

- C1 is met: an undeclared command keeps the replaced record's rule unchanged. C2 is met: an environmental result always pauses a person, and a name outside the answered set pauses again.
- C3 is met: the pattern is the repository's. C4 is met: the base run is the one the check already makes. C5 is met: the names come from the file of the whole output.
- F1 is met: a name failing only at the gate fails the check. F2 is met: the pause counts the tests at the gate and at the base. F3 is met: no parser is added. F4 is met by the fallback.
- F5 is given up in part: a test that fails by chance decides a verdict in either direction; the risks say what limits it.

## Consequences

- A change that breaks more tests than the base already fails is retried, not paused, where a reading is declared.
- A failure the base shows too stops the run with the evidence in hand, with no retry and no judge, and a person answers it; the step's report of failing tests does not end the check.
- The set an answer was given for is held in a form a later gate can test, within the engine's 200 characters for a fact value.

## Risks

- A test that fails at the base by chance enlarges the base set, so its failure by the change reads as environmental; one that passes at the base by chance reads as caused by the change, a retry the step cannot fix. Limited by: an environmental result always pauses a person with the counts shown, and a retry names the test. Noticed by: a person who finds a test that fails at the base passing in their own run, or a retry on a test known to be unstable
- A pattern that matches nothing makes every failure read as "no failing test was read", a retry where a pause was due. Limited by: the verdict is never environmental and the evidence says so. Noticed by: the same evidence in consecutive runs of one repository
- A name that carries the checkout's path differs between the two runs and never matches. Limited by: the capture group is the repository's to write. Noticed by: names in the evidence that differ from the base's only by a prefix

## Assumptions

- A1: the owner's decision quoted in the task answers the conflict with the replaced record. Check: the owner accepts this record at the landing review. If wrong: the record is not accepted and the run stops for a changed request
- A2: a repository can write a one-group pattern for the failure lines of its tool. Check: the declaration this repository adds for its own runner. If wrong: that repository keeps the exit-code rule and its evidence says so
- A3: a test that fails in both runs prints the same name at the gate and at the base. Check: a run whose base set and gate set share names. If wrong: names read as new and the step retries more than it should

## Revisit when

- A person reports that an environmental result by names hid a test the change broke because that test failed at the base by chance
- The evidence of 3 runs on repositories that declare a reading says that no failing test was read for a command that fails
