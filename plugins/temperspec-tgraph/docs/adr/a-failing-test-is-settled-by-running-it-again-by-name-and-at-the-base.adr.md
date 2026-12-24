# A failing test is settled by running it again by name and at the base

Stands beside [`a-command-whose-runner-did-not-start-is-environmental`](a-command-whose-runner-did-not-start-is-environmental.adr.md), which decides the case in which the command's runner did not start.

## Context

A verification command that fails at a gate is compared with the run's base commit by running the whole command there, and a test that fails by chance decides the verdict. In all stored runs of temperspec on the operator's machine, 125 of 412 whole-suite runs at the gates failed, 68 of them with one to three failing tests, and in 86 of 106 reported failures the step was told only the last 120 characters of the output (`batch-queue/tasks/fr1-a-failed-test-suite-is-settled-by-running-its-failing-tests-again-and-the-step-is-told-every-name.md`, lines 11-14). The task asks to run the failing tests again alone and to compare them by name, which contradicts the accepted record. The pause of this run's discovery was answered by the operating agent, not by the owner: follow the criteria and replace the record. This record is proposed until the owner accepts or refuses it. It replaces [`a-failure-is-environmental-only-when-the-same-tests-fail-at-the-base`](a-failure-is-environmental-only-when-the-same-tests-fail-at-the-base.adr.md) whole. It does not replace the record named above.

## Current state

- A failing command runs once a visit as a whole at the run's base commit, and with a declared reading it is environmental only when every name failing at the gate also fails there (`plugins/temperspec-tgraph/workflow/temperspec/checks.py`, lines 3324-3427).
- Where that base run exits 0, does not start or does not finish, the finding ends with the last 120 characters of the output and names no test (`checks.py`, lines 3352-3393).
- This repository declares no reading of failing test names (RCM-B16 of `plugins/temperspec-tgraph/docs/specs/failing-test-declarations.spec.md`; `tempergraph.commands.json`).
- The engine refuses a command word with a shell metacharacter, a parent path or an absolute path (CHK-B11 of `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`).
- This repository's outside source answers a whole suite with the conclusions of CI jobs and no test name (`.github/ci-suite-source.py`, lines 313-334).

## Forces

- C1 (constraint): A command with no declared reading of failing test names is judged and reported as before. Source: criteria 1 and 2 of the task named in Context
- C2 (constraint): A failure is never accepted in silence: a test that failed once and passed once is named, counted and shown to a person at the outcome, and is no reason to send the code step to look for a defect. Source: CHK-B14 and criterion 3 of the task
- C3 (constraint): The package reads a tool's output only by a pattern the repository declares. Source: RCM-B15 and RCM-B16
- C4 (constraint): A command runs at the base only when it fails at the gate, each base run at most once a visit, and the whole command runs there only where the names cannot be read or passed on, or are more than the stated number. Source: OGT-B17 and criterion 4 of the task
- C5 (constraint): Names are read from the whole output, never from the last lines alone. Source: RCM-B16
- C6 (constraint): The engine is not changed. Source: line 3 of the task named in Context
- F1: A change that breaks more tests than the base already fails is not paused as environmental
- F2: A person at a pause or at the outcome sees what was compared without reading two outputs
- F3: The package needs no parser for each test tool
- F4: A failure made by load or by chance costs minutes and not hours
- F5: A test that fails by chance does not decide a verdict alone
- F6: The code step is told the failing tests by name, whatever the base did
- F7: A defect that shows only sometimes is seen

## Options considered

### A. Keep the replaced decision

How it works: one run of the whole command at the base, compared by names.
For: F1, F2, F3. Against: breaks C4; F4, F5 and F6.

### B. Run failing tests again by name, pass a command whose tests all pass then with a named finding, and run each test that fails twice alone at the base

How it works: a repository declares how a command takes test names; up to ten failing tests run once more on the machine; the whole command runs at the base only where names do not serve.
For: F1, F2, F4, F5, F6, F7 (each such test is named and counted). Against: F7 in part, since an intermittent defect passes a gate; a repository must declare the named run.

### C. As B, but a test that passes the second run pauses the run for a person

How it works: a test that fails once and passes once makes a result that no step can change.
For: F5, F7. Against: F4, since every chance failure of a suite waits for a person.

## Decision

We will take option B. The code check runs every verification command itself, whatever the step reported, and judges a command that finished at the gate with a non-zero exit as follows; the outcome gate does the same (`failing-test-comparison.spec.md`, `code.spec.md`, OGT-B16).

- With a declared reading and a declared run of named tests, up to ten failing tests run once more by name. A test that passes then is named as failed once and passed once, and a command whose tests all do passes. Each test that fails twice runs alone at the base, and one that does not fail there is the change's own. A second run that does not start or finish fails the check with no run at the base.
- Otherwise, where a reading is declared, one run of the whole command at the base, once a visit, decides by names: environmental when every test failing at the gate fails there, whatever the exit codes, and otherwise a retry that names up to five of the tests not failing there and counts the other failing ones. A gate output that names no failing test is a retry that says so.
- With no declared reading a command is environmental when the base run exits non-zero and either the exit code is the same as at the gate or no path the run changed appears in the gate's last lines; the evidence says that only exit codes were compared.
- A command is retried when it exits 0 at the base or could not be compared; a comparison not made for lack of time says so and does not ask the step to change code. A command that ran no test is "verified nothing".
- The check as a whole is environmental only when every failing finding is; otherwise it lists only what the code step can fix, and its evidence still names the environmental command.
- A `proceed` answer stands at a later gate, for a command with a declared reading, only for tests among those that stayed failing when it was given.
- A failing answer of an outside source is settled by its names in the same way. One that names no failing test is compared by the whole command at the base: the cheaper check, a run-first command of its folder, ran before the source was asked (VCG-B13).

## Decision rationale

- C1 is met: with no declared reading nothing changes. C2 is met: the test is named in a finding and in the outcome evidence and counted, and the step is not asked to fix it. C3 is met: names are read by the repository's pattern, and the named run is the repository's text.
- C4 is met: a base run is of one test, or of the whole command only where names do not serve. C5 is met. C6 is met: the package asks the engine for runs it already makes.
- F1 is met: a test failing at the gate and not at the base fails the check. F2 and F6 are met: finding, evidence and counts name what was compared. F3 is met. F4 and F5 are met: a chance failure costs the named runs, and one run does not decide alone.
- F7 is given up in part: an intermittent defect passes the gate that saw it, with its name shown. C is turned down against F4.

## Consequences

- A chance failure in a long suite costs the named runs and not a run of the whole suite at the base.
- A command can pass a gate although its first run failed; the finding, the outcome evidence and the facts say so.
- The check keeps counts that a reader can total over runs.
- A second run that gives no result retries a failure the base may also show.

## Risks

- A defect that shows only sometimes, or only after another test, passes its second run. Limited by: the test is named at the gate and at the outcome and counted. Noticed by: the same name in several runs, or a failure where the repository runs the whole suite.
- A command that also fails for a reason no test name shows, such as a coverage threshold, is passed. Limited by: the run must end as declared for a failed test (RCM-B15), and a repository declares no named run for a command with another verdict. Noticed by: the repository's own checks outside the gate.
- A named run that runs other tests, or stops at the first failure, reads tests that did not run as passed once. Limited by: the declaration is reviewed with the repository's code. Noticed by: such a name failing again.
- A test run alone at the base fails for another reason, or cannot run there, and is judged wrongly. Limited by: an environmental result pauses a person, and a retry names the test. Noticed by: a person who finds the base failing differently.

## Assumptions

- A1: the operating agent's answer to the pause stands until the owner decides. Check: the owner reads this record. If wrong: the record is not accepted and the run stops for a changed request
- A2: a runner runs exactly the tests it is given by name and prints a failing one as the first run did. Check: this repository's named run on a test made to fail. If wrong: names read as new or as passed once
- A3: names a command cannot be given, such as test names with brackets, are few among the failures. Check: the counts of whole comparisons over runs. If wrong: many failures still cost a whole run at the base

## Revisit when

- A person reports a defect that a run passed after its test passed the second run
- The outcome evidence of 3 runs names the same test as failed once and passed once
- The evidence of 3 runs on repositories that declare a reading says that no failing test was read for a command that fails
