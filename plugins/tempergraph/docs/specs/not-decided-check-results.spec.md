# Not-decided check results

## Purpose

A check can say that it did not decide, about one requirement it checked or about its whole result, and give a reason. A gate never reads that answer as a pass and never as a failure of the step: it takes the environmental route, the judge's route (the judge's own grades then decide) or a person's, by what the check's result shows, and the check's record says what was not decided and why.

## Depends on

- `budgets-and-failures.spec.md`: causes that escalate at once (BUD-B11)
- `check-contract-and-command-runs.spec.md`: what a check returns (CHK-B14); a command run that did not start or finish (CHK-B12)
- `gate-and-human.spec.md`: what pauses as an escalation (HUM-B7); the failing findings an environmental pause lists (HUM-B21)
- `judge-and-verdict.spec.md`: the criteria a judge grades and the sentence of a mechanical one (JDG-B12)
- `map-unit.spec.md`: the joined check of a map (MAP-B12, MAP-B13)
- `run-events.spec.md`: the `check` record (EVT-B12)
- `security.spec.md`: scrubbing (SEC-B8)
- `session-contract.spec.md`: the check result a gate reads (SSN-B10)

## Does not own

- The fields of a check result, its findings and its command runs: `check-contract-and-command-runs.spec.md`
- The pause for a command killed at its limit, which comes before every route here: `killed-commands.spec.md`
- What a check preview prints for a command left to the gate: `commands-left-to-the-gate.spec.md`
- The payload of a pause and its decision words: `gate-and-human.spec.md`

## Behaviours

### NDC-B1 A check answers not decided, with a reason

WHEN a check returns ([CHK-B14](check-contract-and-command-runs.spec.md)) a finding with status `maybe` or a result `MAYBE` THE engine SHALL read it as the check's answer that it did not decide, with the finding's `message`, or the result's `reason` ([SSN-B10](session-contract.spec.md)), as its reason, and `no reason given` when that text is blank or absent.

- GIVEN a finding with status `maybe` and the message "the base commit is unknown" WHEN the gate reads the check THEN that finding is not decided and its reason is that message
- GIVEN a result `MAYBE` with the `reason` "no interpreter was found" and no finding WHEN the gate reads the check THEN the result is not decided and its reason is that text
- GIVEN a finding with status `maybe` and no message WHEN the gate reads the check THEN its reason is `no reason given`

### NDC-B2 One rule for what a gate does with it

WHEN a gate reads a check result `MAYBE` THE gate SHALL take the first route that applies: the environmental route when the result is marked environmental or a command run of it did not start or did not finish ([CHK-B12](check-contract-and-command-runs.spec.md)); the judge route when the gate has a judge that grades the criterion of each of the result's `maybe` findings, and there is one at least ([JDG-B12](judge-and-verdict.spec.md)); the person route otherwise.

- GIVEN a result `MAYBE` whose command run did not start and a gate whose judge grades the criterion of its finding WHEN the gate reads it THEN the environmental route applies
- GIVEN a gate with a judge and a result `MAYBE` whose only `maybe` finding names a criterion of that gate WHEN the gate reads it THEN the judge route applies
- GIVEN a gate with a judge and a result `MAYBE` whose `maybe` finding names no criterion WHEN the gate reads it THEN the person route applies

### NDC-B3 The environmental route

WHEN the environmental route applies THE gate SHALL pause with kind `escalation` and reason `environmental` exactly as for a check FAIL marked environmental ([BUD-B11](budgets-and-failures.spec.md)), with no judge session, no retry and nothing sent back.

- GIVEN a check that returns `MAYBE` with a command run that did not finish WHEN the gate decides THEN the run pauses with kind `escalation` and reason `environmental`, no judge session starts and the retry budget is unchanged
- GIVEN a check that returns `MAYBE` marked environmental WHEN the gate decides THEN the run pauses with reason `environmental`

### NDC-B4 The judge route puts the finding to the judge with its reason

WHEN the judge route applies THE engine SHALL show the judge, under the criterion of each not-decided finding, the finding with its place and reason and a fixed sentence that the check could not decide the criterion, and no sentence that the check's evidence for it is given ([JDG-B12](judge-and-verdict.spec.md)).

- GIVEN a mechanical criterion with a `maybe` finding whose reason is "the suite was not run" WHEN the judge prompt is rendered THEN under the criterion it shows that reason and the sentence that the check could not decide it, and not the sentence that the check's evidence is given
- GIVEN a mechanical criterion whose finding passed WHEN the same prompt is rendered THEN the criterion carries the sentence that the check's evidence is given
- GIVEN a not-decided finding of a criterion that is not mechanical WHEN the judge prompt is rendered THEN under the criterion it shows the finding, its reason and the sentence that the check could not decide it

### NDC-B5 The person route

WHEN the person route applies THE gate SHALL pause with kind `escalation` and reason `not_decided` ([HUM-B7](gate-and-human.spec.md)), with no judge session, no retry and nothing sent back.

- GIVEN a gate with no judge whose check returns `MAYBE` WHEN the gate decides THEN the run pauses with kind `escalation` and reason `not_decided` and the unit is not retried
- GIVEN a gate with a judge whose check returns `MAYBE` with a `maybe` finding that names no criterion WHEN the gate decides THEN no judge session starts and the run pauses with reason `not_decided`
- GIVEN a check that returns `MAYBE` with no finding and no reason WHEN the gate decides THEN the run pauses with reason `not_decided`

### NDC-B6 The pause lists what was not decided

WHEN a gate pauses for a result `MAYBE` with reason `environmental` or `not_decided` THE gate SHALL list in the pause's `blockers` each finding with status `maybe` as [HUM-B21](gate-and-human.spec.md) lists a failing one, with its reason as `problem`, and, when no finding has that status, one entry of criterion `check` whose `problem` is the check's reason.

- GIVEN a result `MAYBE` with a `maybe` finding of criterion `a` that has a place and a fix, a passing finding and a `maybe` finding that names no criterion WHEN the gate pauses THEN `blockers` holds two entries, the first for `a` with its place, its reason as `problem` and its fix, and the second for `check`
- GIVEN a result `MAYBE` with no finding and the reason "no interpreter was found" WHEN the gate pauses THEN `blockers` holds one entry of criterion `check` whose `problem` is that reason

### NDC-B7 The check record says what was not decided

WHEN the engine writes the `check` record of a result `MAYBE` ([EVT-B12](run-events.spec.md)) THE engine SHALL give it `not_decided`: an entry of criterion (`check` when it names none) and reason for each finding with status `maybe`, in the check's order, and one such entry for the result when it has a reason or no finding has that status, at most 20 entries, each reason scrubbed ([SEC-B8](security.spec.md)) as one line of at most 200 characters.

- GIVEN a result `MAYBE` with a `maybe` finding of criterion `a` and the message "the suite was not run", and a passing finding of `b` WHEN its `check` record is written THEN `not_decided` holds one entry, for `a` with that reason
- GIVEN a result `MAYBE` with no finding and no reason WHEN its record is written THEN `not_decided` holds one entry of criterion `check` with the reason `no reason given`
- GIVEN a result `PASS` WHEN its record is written THEN the record has no `not_decided`

### NDC-B8 The joined check of a map

WHEN the joined check of a concurrent map ([MAP-B12](map-unit.spec.md)) returns a result `MAYBE` THE engine SHALL end the map blocked as it does for a failed one ([MAP-B13](map-unit.spec.md)), with the reason `environmental` when the environmental route of NDC-B2 applies and `not_decided` otherwise.

- GIVEN a concurrent map whose joined check returns `MAYBE` with a `maybe` finding that names a criterion WHEN the check ends THEN the run pauses at the map with reason `not_decided`, no retry is spent, no item and no model session starts and the run branch still holds the merge commits

## Acceptance criteria

- NDC-AC1 (NDC-B1, NDC-B7): A fixture check that returns a `maybe` finding with a message, one that returns `MAYBE` with a `reason` and no finding, one that returns `MAYBE` with neither and one that returns `PASS` leave `check` records whose `not_decided` holds the first two reasons and `no reason given`, and the `PASS` record has no `not_decided`
- NDC-AC2 (NDC-B2, NDC-B3): A fixture whose check returns `MAYBE` with a command run that did not start, one with a command run that did not finish and one marked environmental each pause with kind `escalation` and reason `environmental`, start no judge session and leave the retry budget unchanged
- NDC-AC3 (NDC-B2, NDC-B4): A fixture whose check returns `MAYBE` with a `maybe` finding of a criterion that its judge grades starts one judge session whose prompt holds the finding, its reason and the sentence that the check could not decide the criterion, and for a mechanical criterion not the sentence that the check's evidence is given, and one whose judge grades that criterion UNVERIFIABLE pauses with reason `unresolved_gap`
- NDC-AC4 (NDC-B2, NDC-B5, NDC-B6): A fixture whose gate has no judge, and one whose `maybe` finding names no criterion, each pause with kind `escalation` and reason `not_decided`, start no judge session, spend no retry, send nothing back and list in `blockers` each `maybe` finding with its reason as `problem`
- NDC-AC5 (NDC-B8): A map fixture whose joined check returns `MAYBE` pauses at the map with reason `not_decided`, spends no retry and starts no item and no model session
