# Regeneration failures

## Purpose

How a regeneration that fails reaches the code step, once: what the code step is given, which step runs, and the pause when the trip did not help or the failure is not one the code step can fix. A regeneration *fails* when its command ends with an exit code other than 0; it fails *for the environment* when its command does not start, is ended by a signal or does not finish in time, or when it fails on another source than its entry declares (RGF-B12). The engine's rule that sends a run back from a gate with no judge, bounded by a loop budget, is [HUM-B15](../../../tempergraph/docs/specs/gate-and-human.spec.md) to [HUM-B17](../../../tempergraph/docs/specs/gate-and-human.spec.md), and the unit uses it. The owner who reads a run's pause and the maintainers of a repository's generated files depend on it. Part of the [overview](overview.spec.md); the unit is [regeneration](regeneration.spec.md).

## Depends on

- `regeneration.spec.md`: the unit, what makes a regeneration due, the commands it refuses (RGN-B10), the python path of an entry (RGN-B3) and the engine and source of a row of the regeneration report (RGN-B20)
- `../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: the last lines of a command's output that the engine's command run keeps (CHK-B12), the head commit a check reads (CHK-B10) and the place, message and evidence of a check's result (CHK-B14)
- `../../../tempergraph/docs/specs/engine-identity.spec.md`: the engine build and the source that a report names (EID-B1, EID-B2)
- `../../../tempergraph/docs/specs/gate-and-human.spec.md`: a gate with no judge sends the run back with its findings, bounded by its loop budget (HUM-B15 to HUM-B17)
- `../../../tempergraph/docs/specs/repeated-block-pause.spec.md`: the pause for a block that repeats, and what it shows (RBP-B1, RBP-B5)
- Outside: the JSON reports of `tempergraph author verify` and `tempergraph upgrade-check`

## Does not own

- Which regenerations run, when, and what is committed: `regeneration.spec.md`
- The python path of an entry, its refusal and what a row of the regeneration report holds: `regeneration.spec.md`

## Behaviours

### RGF-B1 A failed regeneration sends the run back to the code step

WHEN a due regeneration fails and the failure is not one of the environment THE workflow SHALL send the run back to the code step ([HUM-B15](../../../tempergraph/docs/specs/gate-and-human.spec.md)), giving it as the reason of its visit one numbered finding for each failure the command reported (RGF-B3, RGF-B4), in the order it reported them.

- GIVEN a due regeneration whose command exits 2 after it reported three findings WHEN the unit ends THEN the code step has a second visit whose reason lists three findings, numbered 1 to 3 in the order the command reported them
- GIVEN a regeneration that fails once and passes after the code step's second visit WHEN the run goes on THEN the unit runs a second time, passes, and the run goes on with no pause
- GIVEN a due regeneration whose command exits 0 WHEN the unit ends THEN no trip back is made

### RGF-B2 One trip carries the findings of every regeneration that failed

WHEN a due regeneration fails and the failure is not one of the environment THE regeneration unit SHALL run the due regenerations that follow it as well, so that the one trip back carries the findings of every regeneration that failed, in the order the declaration lists the regenerations.

- GIVEN two due regenerations that both fail WHEN the unit ends THEN one trip back is made and its reason lists the findings of the first regeneration, then those of the second, numbered from 1 in one run
- GIVEN two due regenerations of which only the second fails WHEN the unit ends THEN one trip back is made with the findings of the second alone

### RGF-B3 A report of the engine's two commands makes one finding for each failure it lists

WHEN a failed regeneration command printed the JSON report of `tempergraph author verify` or of `tempergraph upgrade-check` THE workflow SHALL make one finding for each failure the report lists (each finding of a failed rung, each error finding, each failed check), holding the rung or check, the code, the unit, the message and the remedy as the report gives them.

- GIVEN an `author verify` report whose failed rung `compare` holds one finding with the code `blueprint-difference`, the unit `plan`, a message and a remedy WHEN the regeneration fails THEN one finding holds `compare`, `blueprint-difference`, `plan`, that message and that remedy
- GIVEN an `author verify` report whose failed rung `compare` holds two findings WHEN the regeneration fails THEN two findings come in the order the report lists them
- GIVEN an `upgrade-check` report with one failed check that gives evidence for the failure WHEN the regeneration fails THEN one finding holds that check and that evidence

### RGF-B4 Any other failed command makes one finding

WHEN a failed regeneration command printed no report of those two commands, or a report that lists no failure, THE workflow SHALL make one finding for it, holding the command, its exit code and the last 40 lines of its output as the engine's command run keeps them ([CHK-B12](../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md)).

- GIVEN a command `make docs` that prints three lines of errors and exits 2 WHEN the unit ends THEN one finding holds `make docs`, the exit code 2 and the three lines
- GIVEN a command that prints JSON of another form and exits 1 WHEN the unit ends THEN one finding holds the command, the exit code 1 and the last lines of its output
- GIVEN an `upgrade-check` report that lists no failed check and no error finding, and a command that exits 2 WHEN the unit ends THEN one finding holds the command, the exit code 2 and the last lines of its output

### RGF-B5 The code step is told to fix those findings and nothing else

WHEN the code step is entered with the findings of a failed regeneration as its reason THE workflow SHALL tell its session to fix those findings and to change nothing else.

- GIVEN the code prompt WHEN it is read THEN it says that a visit whose reason lists the findings of a failed regeneration fixes those findings, changes no file that fixing them does not need and edits no generated file by hand
- GIVEN a visit that follows a failed regeneration WHEN its brief is rendered THEN the brief holds the numbered findings under the reason of the visit
- GIVEN a visit that follows a failed regeneration whose command printed a report and a long output WHEN its brief is rendered THEN each numbered finding names its regeneration, its rung or check and its code, and the brief holds no text of the output beyond what the findings of RGF-B3 and RGF-B4 hold

### RGF-B6 Only the code step runs a second time

WHEN a failed regeneration sends the run back THE workflow SHALL run the code step and no step before it, whether the plan was built at once or one phase at a time.

- GIVEN a run that built its plan one phase at a time and a regeneration that fails once WHEN the run goes back THEN one more code session runs and neither the expand step nor a phase item starts
- GIVEN a run that built its plan at once and a regeneration that fails once WHEN the run goes back THEN one more code session runs and neither the plan step nor the discovery step runs
- GIVEN the code step's second session has ended WHEN the run goes on THEN the regeneration runs a second time, before the code gate reads the tree ([RGN-B1](regeneration.spec.md))

### RGF-B7 A failure after the trip pauses the run as a repeated block

WHEN a regeneration fails after the run has gone back to the code step once for a failed regeneration THE workflow SHALL pause the run with the reason `block_repeat` instead of sending it back a second time, listing the findings left and naming the criterion `ts-rgn-passed` and each visit of the regeneration unit that blocked on it with its cost ([RBP-B1 and RBP-B5](../../../tempergraph/docs/specs/repeated-block-pause.spec.md)).

- GIVEN a regeneration that fails on the first pass and on the second pass after the code step's visit WHEN the unit ends the second time THEN the run pauses with the reason `block_repeat`, the pause lists the findings of the second failure and names `ts-rgn-passed` with the visits 1 and 2 of the unit and the cost of each, which reads as not complete and not as 0 because the unit starts no session ([RGN-B2](regeneration.spec.md)), and when an operator set the unit's `on_budget_spent` to `stop` the process exits 3 with the same pause and does not exit 5
- GIVEN a regeneration that fails the first time and passes after the visit WHEN the unit ends the second time THEN the run does not pause
- GIVEN a run that the review sent back to the code step and a regeneration that fails for the first time after that visit WHEN the unit ends THEN the run goes back to the code step

### RGF-B8 A failure of the environment pauses the run at once

WHEN a due regeneration is refused for its command or its `python_path`, or its command does not start, is ended by a signal, or has not finished after 600 seconds THE workflow SHALL pause the run at once and send nothing back.

- GIVEN a command whose program does not exist, a command the unit refuses ([RGN-B10](regeneration.spec.md)) or a `python_path` the engine refuses ([RGN-B19](regeneration.spec.md)) WHEN the unit runs it THEN the run pauses at the unit with kind `escalation`, no trip back is made and the check's evidence names the command
- GIVEN a command that has not finished after 600 seconds WHEN the limit passes THEN it is ended, the run pauses and nothing is sent back
- GIVEN a command that exits with 1 WHEN the unit runs it THEN the failure is sent back as [RGF-B1](regeneration-failures.spec.md) says and the run does not pause

### RGF-B9 A finding begins its place with the regeneration's name

WHEN the check makes a finding for a regeneration that failed or could not run THE workflow SHALL put the regeneration's `name` as the first word of the finding's `place` ([CHK-B14](../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md)), before the unit that the command's report gave or, where it gave none, before the command.

- GIVEN a regeneration named `diagram` whose `author verify` report lists a finding of the unit `plan` WHEN the check makes the finding THEN its place reads `diagram plan`
- GIVEN a regeneration named `diagram` whose command `make docs` exits 2 and prints no report WHEN the check makes the finding THEN its place reads `diagram make docs`
- GIVEN a regeneration named `diagram` whose command is refused, does not start, is ended by a signal or times out WHEN the check makes its finding THEN the first word of its place is `diagram`

### RGF-B10 A finding states the exit code, the rung or check, the code and the build

WHEN a regeneration fails with an exit code other than 0 and not for the environment THE workflow SHALL begin the `message` of each of its findings with the command's exit code, then the failed rung or check and the finding's code where the command's report gave them, then the engine build of its row ([RGN-B20](regeneration.spec.md), [EID-B1](../../../tempergraph/docs/specs/engine-identity.spec.md)), in that order.

- GIVEN an `author verify` report of the build `1.2.3-0123456789ab` whose failed rung `compare` holds a finding with the code `blueprint-difference`, and a command that exits 1 WHEN the check makes the finding THEN its message holds `1`, `compare`, `blueprint-difference` and `1.2.3-0123456789ab`, in that order
- GIVEN a command that prints no report and exits 2 WHEN the check makes its finding THEN its message holds `2` and then `not reported`, followed by the last lines of the output
- GIVEN an `upgrade-check` report of the build `1.2.3-0123456789ab` with a failed check `diagram` that has no code WHEN the check makes the finding THEN its message holds the exit code, `diagram` and the build, in that order

### RGF-B11 The check's evidence lists the failed regenerations

WHEN due regenerations fail and not for the environment THE check SHALL list in its evidence ([CHK-B14](../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md)) each regeneration that failed, in the order the regenerations ran, by its name with its exit code and the number of its findings.

- GIVEN two due regenerations `a` and `b` of which `a` exits 2 with three findings and `b` exits 1 with one WHEN the check fails THEN its evidence lists `a` with exit code 2 and 3 findings, then `b` with exit code 1 and 1 finding
- GIVEN the same two regenerations of which only `b` fails WHEN the check fails THEN its evidence lists `b` alone

### RGF-B12 A failure on another source than the declared one is a failure of the environment

WHEN a due regeneration whose entry holds a `python_path` with at least one folder fails and the `source` of its row (RGN-B20, EID-B2) is neither `not reported` nor the first folder of that `python_path` (RGN-B3), both written relative to the repository without a leading `./` or a trailing `/`, THE workflow SHALL treat the failure as one of the environment (RGF-B8), pausing the run at once with nothing sent back.

- GIVEN a regeneration whose `python_path` is `["lib/src"]` that fails with a report whose `source` is `installed` WHEN the unit ends THEN the run pauses at the unit with kind `escalation` and no trip back is made
- GIVEN the same regeneration failing with a report whose `source` is `lib/src`, whatever build it names WHEN the unit ends THEN the failure is sent back as [RGF-B1](regeneration-failures.spec.md) says and the run does not pause
- GIVEN the same regeneration failing with a report that names no `source`, or a command that printed no report WHEN the unit ends THEN the failure is sent back as RGF-B1 says

### RGF-B13 The finding of a failure on another source names what ran

WHEN the check makes the finding of a failure that RGF-B12 treats as one of the environment THE workflow SHALL name in it the regeneration, the engine build and the source that ran, the first folder of the entry's `python_path` and the workspace's head commit, the commit that a check reads as `git.head` ([CHK-B10](../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md)).

- GIVEN a regeneration `diagram` with `python_path` `["lib/src"]` that fails with a report of the build `1.2.3-0123456789ab` and the `source` `installed` WHEN the check makes its finding THEN the finding names `diagram`, `1.2.3-0123456789ab`, `installed`, `lib/src` and the commit that the workspace's head names

## Acceptance criteria

- RGF-AC1 (RGF-B1): A fixture run whose regeneration fails once with three findings enters the code step a second time with a reason that lists three numbered findings in the order reported, the regeneration passes on the second visit, and the run goes on with no pause
- RGF-AC2 (RGF-B2): A fixture run with two due regenerations that both fail makes one trip back whose reason lists the findings of the first, then those of the second, numbered from 1 in one run, and one whose only second regeneration fails makes one trip back with its findings alone
- RGF-AC3 (RGF-B3): Fixture reports of `author verify` (one whose failed rung lists one finding, one whose failed rung lists two findings) and of `upgrade-check` (one with one failed check and its evidence, one with two failed checks) each give one finding for each failure listed, with the rung or check, code, unit, message and remedy the report gives, so that a file the report names is named
- RGF-AC4 (RGF-B4): A fixture command that exits 2 with errors printed, one that prints JSON of another form and exits 1, and one that prints an `upgrade-check` report that lists no failure and exits 2, each come back as one finding holding the command, its exit code and the last lines of its output
- RGF-AC5 (RGF-B5): The code prompt says that a visit whose reason lists the findings of a failed regeneration fixes those findings and changes nothing else, and the brief of such a visit holds the numbered findings under its reason, each naming its regeneration, its rung or check and its code, and holds no text of the command's output beyond what the findings of RGF-B3 and RGF-B4 hold
- RGF-AC6 (RGF-B6): In a fixture run on each arm the trip back starts one code session and no expand step, no phase item, no plan step and no discovery step, and the regeneration runs a second time, after that session and before the code gate reads the tree
- RGF-AC7 (RGF-B7): A fixture run whose regeneration fails twice pauses after the second failure with the reason `block_repeat`, and the pause lists the findings left and names `ts-rgn-passed` with the visits 1 and 2 of the unit, each with a cost marked not complete, the same run with the unit's `on_budget_spent` set to `stop` pauses the same way and the process exits 3 and not 5, a run whose second pass succeeds does not pause, and a run that the review sent back is sent back to the code step by a first regeneration failure
- RGF-AC8 (RGF-B8): A fixture command whose program does not exist, one the unit refuses, a regeneration whose `python_path` the engine refuses and a command that has not finished after 600 seconds each pause the run at the unit with kind `escalation` and send nothing back, and a command that exits with 1 is sent back and does not pause
- RGF-AC9 (RGF-B9): The findings that a fixture regeneration gives for a finding of a report's unit, for a command that printed no report and for a command that is refused, does not start, is ended by a signal or times out each hold the regeneration's name as the first word of their place
- RGF-AC10 (RGF-B10): The message of a finding made from a fixture report of a rung or a check, with a code and a build, holds the exit code, the rung or check, the code and the build in that order, and the message of a finding of a command that printed no report holds the exit code and `not reported` in that order before the last lines of its output
- RGF-AC11 (RGF-B11): The evidence of a fixture check over two failed regenerations lists each by name with its exit code and its number of findings, in the order they ran, and lists none that passed
- RGF-AC12 (RGF-B12, RGF-B13): A fixture run whose regeneration holds a `python_path` and fails with a report that names another `source` pauses at the unit with kind `escalation`, sends nothing back and makes a finding that names the regeneration, the build and the source that ran, the declared folder and the workspace's head commit, and the same failure with the declared `source` and one whose report names no `source` are each sent back once, as RGF-AC1 says
