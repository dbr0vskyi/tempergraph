# A command whose runner did not start is environmental and pauses the run at once

Stands beside [`a-failure-is-environmental-only-when-the-same-tests-fail-at-the-base`](a-failure-is-environmental-only-when-the-same-tests-fail-at-the-base.adr.md): that record decides how a failing verification command is judged and that a command that ran no test is retried; this record decides the case in which the command's runner did not start.

Stands beside [`a-failing-test-is-settled-by-running-it-again-by-name-and-at-the-base`](a-failing-test-is-settled-by-running-it-again-by-name-and-at-the-base.adr.md), which the operating agent proposes as the replacement of the record named above; the owner approved its merge to the integration branch on 2026-12-25.

## Context

A verification command that fails at a gate is compared with the run's base commit, and one that ran no test is retried as "verified nothing" (Decision of [the accepted record](a-failure-is-environmental-only-when-the-same-tests-fail-at-the-base.adr.md)). A retry cannot install a runner, yet an interpreter that names a module it cannot find counts as a command that ran no test, and a program that is not on the machine is a failing finding that is never compared with the base. The owner delegated the question on 2026-12-15, the operator decided that a missing runner pauses the run at once and that a runner that started and ran no test is still retried (`batch-queue/tasks/p6-a-missing-runner-pauses-at-once-and-the-plan-checks-skip-a-criterion-the-adjustment-leaves-out.md`, lines 9 and 27), and the owner answered the pause of this run's discovery with the option of a new record beside the accepted one, limited to the missing-runner case.

This record does not replace [the accepted record](a-failure-is-environmental-only-when-the-same-tests-fail-at-the-base.adr.md). It draws a boundary inside the words "a command that ran no test", between a runner that started and one that did not, which that record's Decision does not address. What it decides for every other case stands as written there.

## Current state

- The accepted record retries a command that ran no test before either comparison and cites the row `ts-code-empty` (its Current state and Decision, named in the pointer line above).
- The row `ts-code-empty`, as the base branch holds it, counts a command "with its interpreter naming a module it cannot find" among those that ran no test, and `_compared` retries it with the fix of the collection and usage shapes (`plugins/temperspec-tgraph/docs/specs/code.spec.md`, row `ts-code-empty`; `plugins/temperspec-tgraph/workflow/temperspec/checks.py`, lines 2942-2951 and 3054-3056).
- The engine returns a command whose program the machine does not hold with `not_started`, no exit code and the reason `runner missing` (CRR-B9 and CRR-B10 of `plugins/tempergraph/docs/specs/command-run-reuse.spec.md`); the code check makes it a plain failing finding with no base run (`checks.py`, lines 3162-3165).
- The engine's check contract counts "no interpreter, command refused, program missing" among the failures of the environment, which escalate with no judge and no retry (CHK-B14 of `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`).
- A later gate passes a command only on an equal record that the code gate kept for an environmental finding, and a finding with no record keeps none (`checks.py`, lines 2997-3015 and 3521-3532; rows `ts-code-signature` and `ts-code-answered` of `code.spec.md`).
- The change that made a command that ran no test a retry gave as its reason that a `proceed` answer let a run go on with a command that tested nothing (`plugins/temperspec-tgraph/changes/0.9.0.json`, lines 205 and 408).

## Forces

- C1 (constraint): A wrong environmental result is a pause for a person and a wrong retry a spent attempt; a failure is never accepted in silence. Source: CHK-B14 of `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`
- C2 (constraint): A command whose runner started and ran no test stays "verified nothing" and is retried. Source: criterion 1 of the task named in Context, and the Decision of the accepted record
- C3 (constraint): The outcome gate judges a failing command as the code gate does. Source: OGT-B16 of `plugins/temperspec-tgraph/docs/specs/outcome-gate.spec.md`
- C4 (constraint): The engine is not changed. Source: line 3 of the task named in Context
- F1: A retry that cannot repair the cause spends attempts nobody can use
- F2: A person sees at once what is missing
- F3: A run does not go on past a command that tested nothing on one answer given at another gate
- F4: A program that only the change made missing stays a failure the code step can repair
- F5: The rule needs few new kinds of result and few new base runs

## Options considered

### A. Retry every command that ran no test, a missing runner included

How it works: the rows and the code stay as they are.
For: F5 and C2. Against: F1 and F2, since the code step spends its retries on a failure it cannot repair.

### B. A missing runner is environmental like any other failing command, with a fact and an answer that stands for later gates

How it works: a command whose runner did not start at the gate and at the base is judged environmental and recorded as any environmental command is.
For: F1, F2, F4 and F5. Against: F3, since one answer at the code gate lets the outcome gate pass a command that tested nothing.

### C. A missing runner is environmental and compared with the base, with no fact kept for it

How it works: a command whose program is not on the machine at the gate and at the base, or whose interpreter names a module it cannot find with the same non-zero exit code at both, is judged environmental; no fact is kept, so each gate that runs it pauses.
For: F1, F2, F3 and F4. Against: F5 in part, since a result with no fact is a second kind and a command that did not start at the gate gets a base run.

### D. A missing runner pauses at once whatever the base shows

How it works: a command whose runner did not start at the gate pauses the run with no base run.
For: F1, F2 and F5. Against: F4, since a program that the change removed from the repository would pause a person for a failure the step can fix.

## Decision

We will take option C. A verification command whose runner did not start at the gate and at the run's base commit is judged environmental: its program is not on the machine at both, or its interpreter names the same module it cannot find in the last lines at the gate and at the base, with no count of passed or failed tests, and it exits with the same non-zero exit code at both. The gate pauses the run at once with no retry and no judge, and the evidence names the command, says that its runner did not start and names what is missing. The code check keeps no fact for it, so no answer to an earlier pause stands at a later gate. Every other judgement stays as the rows and the accepted record hold it. The behaviours are RNS-B1 to RNS-B4 in `plugins/temperspec-tgraph/docs/specs/runner-not-started.spec.md`.

## Decision rationale

- C1 is met: the result is a pause for a person at each gate that runs the command. C2 is met: only a runner that did not start leaves the retry. C3 is met: both gates take the judgement from one comparison. C4 is met: the signals are the engine's `not_started` run (CRR-B9) and the interpreter's own line.
- F1 and F2 are met: the run stops at its first attempt and the evidence names what is missing. F3 is met: no fact is kept. F4 is met: the base run stays, and a program that runs at the base is a retry.
- F5 is given up in part: a result with no fact is a second kind, and a command that did not start at the gate gets one base run.

## Consequences

A run on a machine without its runner stops for a person at its first attempt, and the code step's retries go only to failures it can repair. A person who accepts the missing runner answers at each gate that runs the command, at most the code gate and the outcome gate.

## Risks

- A change that removed a module that the command's interpreter loads, with the base failing at the same non-zero exit code, reads as environmental: a pause where a retry was due. Limited by: the evidence names the module, and a base run that exits 0 is still a retry. Noticed by: a person who finds the named module in the run's diff
- A person who accepts a runner missing on purpose is asked at each gate that runs the command. Limited by: only two gates run verification commands. Noticed by: two pauses of one run that name the same command

## Assumptions

- A1: The owner's delegation and the owner's answer to this run's pause stand as the decision on the conflict of criterion 1 with the accepted record. Check: the owner reviews this record at the landing review. If wrong: the record is not accepted and the run restarts with a changed request
- A2: The words "a command that ran no test" of the accepted record mean a command whose runner started: its Context, Current state and Decision name no missing module and no missing program. Check: read those sections. If wrong: this record changes part of that decision, and a record that replaces it whole must take its place
- A3: The same non-zero exit code at the gate and at the base, with the interpreter's line in the gate's last lines, shows a module missing at both. Check: a run whose base commit lacks a module that the command loads. If wrong: a pause where a retry was due, as the first risk says
- A4: No fact for the later gates is wanted for a missing runner. Check: the owner reviews this record at the landing review. If wrong: option B is taken and a `proceed` at the code gate stands for the later gates

## Revisit when

- A person finds that a pause for a missing runner named a module or a program that the run's own change removed
- Runs on 3 consecutive threads of one repository pause at the outcome gate for the same missing runner after a `proceed` at the code gate
