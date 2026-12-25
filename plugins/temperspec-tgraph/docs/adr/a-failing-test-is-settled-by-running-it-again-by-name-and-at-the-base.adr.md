# A failing test is settled by running it again by name and at the base

Stands beside [`a-command-whose-runner-did-not-start-is-environmental`](a-command-whose-runner-did-not-start-is-environmental.adr.md), which decides the case in which the command's runner did not start.

## Context

A failing verification command is compared with the run's base commit by running the whole command there, so a test that fails by chance decides the verdict. In stored temperspec runs, 125 of 412 whole-suite runs at the gates failed, 68 with one to three failing tests, and in 86 of 106 reported failures the step saw only the last 120 characters of the output (`batch-queue/tasks/fr1-a-failed-test-suite-is-settled-by-running-its-failing-tests-again-and-the-step-is-told-every-name.md`, lines 11-14). The task's rerun by name contradicts the accepted record. The operating agent, not the owner, answered the pause for following the criteria, so this record is proposed until the owner accepts or refuses it; the owner approved its merge to the integration branch on 2026-12-25, which is no acceptance of the record. It replaces [`a-failure-is-environmental-only-when-the-same-tests-fail-at-the-base`](a-failure-is-environmental-only-when-the-same-tests-fail-at-the-base.adr.md) whole. It does not replace the record named above.

## Current state

- A failing command runs once a visit as a whole at the base commit and, with a declared reading, is environmental only when every name failing at the gate also fails there (`plugins/temperspec-tgraph/workflow/temperspec/checks.py` on the base branch, lines 3324-3427).
- Where that base run exits 0, does not start or does not finish, the finding ends with the last 120 characters of output and names no test (`checks.py` there, lines 3352-3393).
- On the base branch `tempergraph.commands.json` declares no reading of failing test names (RCM-B16 of `plugins/temperspec-tgraph/docs/specs/failing-test-declarations.spec.md`).
- The engine refuses a command word with a shell metacharacter, a parent path or an absolute path (CHK-B11 of `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`).
- This repository's outside source answers a whole suite with CI job conclusions and no test name (`.github/ci-suite-source.py`, lines 313-334).

## Forces

- C1 (constraint): A command with no declared reading of failing test names is judged and reported as before. Source: criteria 1 and 2 of the task named in Context
- C2 (constraint): A test that failed once and passed once is named, counted and shown to a person at the outcome, and sends the code step to look for no defect. Source: CHK-B14 and criterion 3 of the task
- C3 (constraint): The package reads a tool's output only by a pattern the repository declares. Source: RCM-B15 and RCM-B16
- C4 (constraint): A command runs at the base only when it fails at the gate, each base run at most once a visit, and the whole command only where names cannot be read or passed on, or are more than the stated number. Source: OGT-B17 and criterion 4 of the task
- C5 (constraint): Names are read from the whole output, not the last lines alone. Source: RCM-B16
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
For: F5, F7. Against: F4, since every chance failure waits for a person.

### D. As B, carrying the command's further words into the named run

How it works: each word after the entry's command that names no file or folder is added to the named run.
For: F4, F5. Against: F3, since an option's value can itself be a file or folder; only a parser for each tool tells them apart, and a lost value changes what runs.

## Decision

We will take option B. The code check runs every verification command itself, whatever the step reported, and judges one that finished at the gate with a non-zero exit as follows; the outcome gate does the same (`failing-test-comparison.spec.md`, `code.spec.md`, OGT-B16).

- With a declared reading and named run, up to ten failing tests run once more by name; one that passes is named as failed once and passed once, and a command whose tests all pass passes. Each that fails twice runs alone at the base, and one that does not fail there is the change's own. A second run with no result fails the check with no base run.
- The named run is built from the entry's command, so a command with a further word that names no file or folder, such as an option, has no named run (RCM-B22). A repository keeps an option by listing the command with it ahead of the one without.
- The outcome gate takes what the code gate's runs of the tests read from a run it is given, and starts none of them again (VCG-B2, FTC-B18).
- Otherwise, where a reading is declared, one run of the whole command at the base, once a visit, decides by names: environmental when every test failing at the gate fails there, whatever the exit codes, and otherwise a retry that names up to five of the tests that stay failing, leaving out first those that fail there, and counts the others. A gate output that names no failing test is a retry that says so.
- With no declared reading a command is environmental when the base run exits non-zero and either the exit code is the gate's or no path the run changed appears in the gate's last lines; the evidence says that only exit codes were compared.
- A command is retried when it exits 0 at the base or could not be compared; a comparison not made for lack of time says so and does not ask the step to change code. A command killed at its own limit at the gate is told to find out whether the change makes it hang (`ts-code-hang`). A command that ran no test is "verified nothing".
- The check is environmental only when every failing finding is; otherwise it lists only what the code step can fix, and its evidence still names the environmental command.
- A `proceed` answer stands at a later gate, for a command with a declared reading, only for tests that stayed failing when it was given.
- A failing outside answer is settled by its names in the same way. One that names none is compared by the whole command at the base, after any run-first command of its folder (VCG-B13).

## Decision rationale

- C1, C2 and C3 are met: with no declared reading nothing changes, the test is named and counted up to the outcome, and names and named runs follow the repository's text.
- C4 is met: a base run is of one test, or of the whole command only where names do not serve. C5 is met. C6 is met: the package asks the engine for runs it already makes.
- F1 is met: a test failing at the gate and not at the base fails the check. F2 and F6 are met: finding, evidence and counts name what was compared. F3 is met. F4 and F5 are met where tests run by name and given up elsewhere.
- F7 is given up in part: an intermittent defect passes the gate that saw it, with its name shown. C is turned down against F4 and D against F3.

## Consequences

- A command can pass a gate although its first run failed; the finding, the outcome evidence and the facts say so.
- A second run that gives no result retries a failure the base may also show.

## Risks

- A defect that shows only sometimes, or only after another test, passes its second run. Limited by: the test is named at the gate and the outcome and counted. Noticed by: the same name in several runs, or a failure where the whole suite runs.
- A command that also fails for a reason no test name shows, such as a coverage threshold, is passed. Limited by: the run must end as declared for a failed test (RCM-B15), and a repository declares no named run for a command with another verdict. Noticed by: the repository's own checks outside the gate.
- A named run that runs other tests, or stops at the first failure, reads tests that did not run as passed once. Limited by: the declaration is reviewed with the code. Noticed by: such a name failing again.
- A runner that skips or deselects a named test without saying so reads it as passed once. Limited by: an output that says tests were skipped and counts fewer passed and failed tests than names settles nothing by name (FTC-B8). Noticed by: the same name failed once and passed once in several runs.
- A test run alone at the base fails for another reason, or cannot run there, and is judged wrongly. Limited by: an environmental result pauses a person, and a retry names the test. Noticed by: a person who finds the base failing differently.

## Assumptions

- A1: the operating agent's answer to the pause stands until the owner decides. Check: the owner reads this record. If wrong: the record is not accepted and the run stops for a changed request
- A2: a runner runs exactly the tests it is given by name and prints a failing one as the first run did. Check: this repository's named run on a test made to fail. If wrong: names read as new or as passed once
- A3: names a command cannot be given, such as names with brackets, and commands with further words are few among the failures. Check: the counts of whole comparisons over runs. If wrong: many failures still cost a whole run at the base

## Revisit when

- A person reports a defect that a run passed after its test passed the second run
- The outcome evidence of 3 runs names the same test as failed once and passed once
- The evidence of 3 runs with a declared reading says that no failing test was read
