# Gate normalising step

## Purpose

A gate may declare a normalising step: kinds of repair, supplied by a workflow as functions, which the engine runs on the unit's file artifacts after the unit's work and before the gate's check, so that a failure of pure form costs no retry and no model session. A repair changes form only: with each kind the workflow declares an `extract`, a function that says what the artifact means, and the engine applies a change only when the extract is the same before and after it. A refused repair leaves the artifact as it was and is a finding of the check. What the step repaired or refused is recorded by kind, artifact, place and count, with no text of the artifact, and is counted per kind for a thread and for a period. The check stays a function that writes no state, and the repaired files are what the check, the judge and every later unit read. The engine knows no kind: each comes from a workflow's own declaration. Workflow authors and operators depend on it.

## Depends on

- `budgets-and-failures.spec.md`: a failing check spends a retry (BUD-B8); the same failing finding twice (BUD-B16)
- `check-contract-and-command-runs.spec.md`: what a check returns (CHK-B14); a check past its limit (CHK-B15); the check worker and its limit (CHK-B16); the check preview (CHK-B17)
- `contracts.spec.md`: the declaration of kinds (CON-B17)
- `observability-and-cost.spec.md`: the model-free report (OBS-B15)
- `run-detail-document.spec.md`: the detail document's blocks (RDD-B7)
- `run-events.spec.md`: the record envelope (EVT-B8)
- `script-units-and-hybrid-steps.spec.md`: the order of a hybrid step's scripts (SCR-B2); their artifacts (SCR-B14)
- `workspace-and-concurrency.spec.md`: the checkpoint commit before writers start (WSP-B19)

## Does not own

- What a check receives, returns and may do, and the preview's command and limit: `check-contract-and-command-runs.spec.md`
- The other fields of a gate and of a step: `contracts.spec.md`
- What a hybrid step's scripts may run and when: `script-units-and-hybrid-steps.spec.md`
- What the engine may know of a workflow: `engine-workflow-boundary.spec.md`
- The retry, loop and repeat counters: `budgets-and-failures.spec.md`
- The other blocks of the detail document: `run-detail-document.spec.md`
- The other figures of the report: `observability-and-cost.spec.md`

## Behaviours

### NRM-B1 The step runs before the gate's check

WHEN a gate that declares a normalising step ([CON-B17](contracts.spec.md)) is about to run its check THE engine SHALL first run the step on the unit's `file` artifacts that its kinds name, after the unit's session and its `after` scripts ([SCR-B2](script-units-and-hybrid-steps.spec.md), [SCR-B14](script-units-and-hybrid-steps.spec.md)) and in the same attempt.

- GIVEN a hybrid step whose `after` script produces the file artifact `notes` and whose gate declares a kind for `notes` WHEN the session ends ok THEN the step runs on the file as the script left it and the check runs after the step
- GIVEN a gate that declares no kind WHEN its check is about to run THEN no step runs and no `repair` record is written
- GIVEN an attempt whose session ended not ok WHEN the gate decides THEN the step does not run

### NRM-B2 A repair that keeps the extract is applied

WHEN a kind's `repair` changes an artifact's text and the kind's `extract` of the changed text equals, as a JSON value, its `extract` of the text before THE engine SHALL apply the change, kinds in the order declared and each on the text the earlier kinds left, and leave the result in the artifact's file, so that the check, the judge and every later unit read it.

- GIVEN a kind whose `repair` strips the spaces that end a line and whose `extract` is the text with those spaces stripped, and a file whose lines 4 and 5 end in spaces WHEN the step runs THEN the file holds the lines without the spaces and the check reads them without
- GIVEN that file, a judge that opens it and a later unit that reads it WHEN they run after the step THEN each reads the repaired lines
- GIVEN that file and a parallel block with a writer branch that follows the unit WHEN the block is entered THEN the checkpoint commit ([WSP-B19](workspace-and-concurrency.spec.md)) holds the repaired lines

### NRM-B3 A repair that changes what the artifact means is refused

WHEN a kind's `repair` changes an artifact's text and the kind's `extract` of the changed text differs from its `extract` of the text before, or cannot be computed for it, THE engine SHALL not apply that kind's change, leave the text as the earlier kinds left it and record the refusal with the reason `meaning`.

- GIVEN a kind that strips the spaces that end a line and also deletes a line, with an `extract` that ignores those spaces WHEN the step runs THEN the file is as it was and a `repair` record has the outcome `refused` and the reason `meaning`
- GIVEN a kind whose `repair` leaves text that its `extract` cannot read WHEN the step runs THEN the file is as it was and the reason is `meaning`
- GIVEN two kinds on one file, the first refused WHEN the step runs THEN the second's change is applied to the text as it was before the first

### NRM-B4 A repair is written only when a second pass leaves it as it is

WHEN a second pass of the artifact's kinds over the repaired text, run as NRM-B2 and NRM-B3 say, would apply a change THE engine SHALL write no repaired text, leave the artifact as it was and record a refusal with the reason `unstable` for each kind whose change that pass would apply.

- GIVEN a kind whose `repair` appends a line each time it runs WHEN the step runs THEN the file is as it was and a refusal with the reason `unstable` is recorded for the kind
- GIVEN a file that the step repaired and a retry attempt that leaves it as it is WHEN the step runs on it THEN it changes nothing and writes no `repair` record

### NRM-B5 A repair that fails is refused

WHEN a kind's `repair` raises, returns anything but text, or its change cannot be written to the file, THE engine SHALL leave the artifact as the earlier kinds left it and record a refusal with the reason `failed`, and for a raise the type of the exception and never its message.

- GIVEN a `repair` that raises an error whose message holds a planted word WHEN the step runs THEN the file is as it was, the record names the error's type and no field of it holds the word
- GIVEN a `repair` that returns no text WHEN the step runs THEN the file is as it was and the reason is `failed`
- GIVEN a repair whose write to the file fails WHEN the step runs THEN the file is as it was, no temporary file is left and the reason is `failed` with the error type `OSError`

### NRM-B6 No repair when the meaning of the text cannot be read

WHEN an artifact is no file inside the workspace that decodes as UTF-8 text, or a kind's `extract` of the text its `repair` is to change raises or returns no JSON value, THE engine SHALL apply no change of that kind to the artifact and record nothing for it.

- GIVEN a file that a kind's `extract` cannot read WHEN the step runs THEN the file is as it was, no `repair` record is written and the check judges the file as it is
- GIVEN an artifact whose path leaves the workspace WHEN the step runs THEN nothing is read, nothing is written and no `repair` record is written

### NRM-B7 A refusal is a failing finding of the check

WHEN the step has refused a repair THE engine SHALL add to the findings of the gate's check ([CHK-B14](check-contract-and-command-runs.spec.md)) one failing finding for each refusal, naming the kind and the reason in its `message`, giving the artifact's path, and the line of the change when it has one, as its `place`, with no criterion and no text of the artifact, and leave the findings the check returned as they are.

- GIVEN a refusal and a check that returns PASS WHEN the gate decides THEN the check's result is FAIL with one finding that names the kind and the reason, and the unit is retried as for any failing check ([BUD-B8](budgets-and-failures.spec.md))
- GIVEN a refusal and a check that returns a failing finding of its own WHEN the gate decides THEN both findings are listed, the check's first
- GIVEN the same refusal on two attempts in a row, the second attempt's step having changed a file WHEN the gate decides THEN the run pauses with cause `check_repeat` ([BUD-B16](budgets-and-failures.spec.md))

### NRM-B8 What a repair record names

WHEN the step applies or refuses the repair of a kind on an artifact THE engine SHALL write one `repair` record with the envelope of [EVT-B8](run-events.spec.md), `artifact` (the declared key), `kind` (the kind's `name`), `outcome` (`repaired` or `refused`), for a refusal `reason` (`meaning`, `unstable` or `failed`), for a raise `error` (the exception's type), and no text of the artifact.

- GIVEN a step that repaired one file with two kinds WHEN the run log is read THEN it holds two `repair` records in the order the kinds ran, each with the artifact's key, its kind and the outcome `repaired`
- GIVEN a file that holds a planted word and a repair of another line WHEN the records are read THEN no field of any `repair` record holds the word
- GIVEN a gate whose step changed and refused nothing WHEN the run log is read THEN it holds no `repair` record for the gate

### NRM-B9 The place and the count of a repair

WHEN a `repair` record is written THE engine SHALL give it `place`, the number from 1 of the first line at which the text before and the text after the change differ, and `count`, the larger of the number of lines the change removed and the number it added, and for a refusal with the reason `failed` `place` null and `count` 0.

- GIVEN a repair that replaces lines 4 and 5, each replaced line counting as one removed and one added WHEN its record is written THEN `place` is 4 and `count` is 2
- GIVEN a repair that removes line 2 and adds none WHEN its record is written THEN `place` is 2 and `count` is 1
- GIVEN a repair that raises WHEN its record is written THEN `place` is null and `count` is 0

### NRM-B10 A repaired form costs no retry and no step session

WHEN the check that runs after the step returns PASS on files the step repaired THE gate SHALL decide on the attempt as for any passing check: it spends no retry for the attempt and starts no further step session for it.

- GIVEN a gate with no judge whose check fails a file with spaces at the end of a line, a kind that strips them and a session that writes such a file WHEN the session ends THEN the gate proceeds on attempt 1, no retry is spent and the stand-in executor ran one step session
- GIVEN the same gate and a file that also holds a defect no kind repairs WHEN the session ends THEN the check's findings name that defect alone and the unit is retried with them as for any failing check

### NRM-B11 The preview reports what would be repaired

WHEN the check preview ([CHK-B17](check-contract-and-command-runs.spec.md)) runs for a unit whose gate declares a normalising step THE preview SHALL print, besides the check's findings, one line for each repair or refusal the step would make on a file that the unit's artifacts name as they stood when the attempt began, giving the kind, the artifact, the place, the count and, for a refusal, the reason.

- GIVEN a retry attempt whose artifacts name a file whose lines 4 and 5 end in spaces and a kind that strips them WHEN the step previews its gate THEN the preview prints the check's findings and one line that gives the kind, the artifact, place 4 and count 2
- GIVEN a first attempt whose artifacts name no file for the kind's artifact WHEN the step previews its gate THEN the preview prints no line for the kind
- GIVEN a kind whose repair would change what the file means WHEN the step previews its gate THEN the line gives the reason `meaning`

### NRM-B12 The preview applies nothing

WHEN the preview prints what the step would repair THE engine SHALL change no file of the workspace, write no `repair` record and no state, and count no repair.

- GIVEN a preview that printed a line for a kind WHEN it ends THEN the file's bytes and the state's digest equal those at its start, the run log holds no `repair` record and the thread's counts of repairs are unchanged

### NRM-B13 A thread's counts per kind

WHEN the detail document ([RDD-B7](run-detail-document.spec.md)) is built for a thread that has `repair` records THE engine SHALL give it `repairs`: for each kind with a record, `repaired`, the sum of the `count` of its records with the outcome `repaired`, and `refused`, the number of its records with the outcome `refused`.

- GIVEN a thread whose kind `a` repaired 3 lines in one attempt and 2 in another and was refused once WHEN the detail is built THEN `repairs` holds `a` with `repaired` 5 and `refused` 1
- GIVEN a thread whose records name the kinds `a` and `b` WHEN the detail is built THEN `repairs` holds each with its own figures
- GIVEN a thread whose gates declare no kind WHEN the detail is built THEN it has no `repairs`

### NRM-B14 A period's counts per kind

WHEN an operator runs `report` ([OBS-B15](observability-and-cost.spec.md)) THE engine SHALL show, for the period and for each thread in it that has a `repair` record, each kind's `repaired` and `refused` as NRM-B13 counts them, and no repair figure when the period holds no such record.

- GIVEN two threads in the period, one whose kind `a` repaired 5 lines and one whose kind `a` repaired 2 lines and was refused once WHEN `report` runs THEN the period shows `a` with `repaired` 7 and `refused` 1 and each thread shows its own figures
- GIVEN a period that holds no `repair` record WHEN `report` runs THEN it shows no repair figure

### NRM-B15 What is refused before a run

WHEN a workflow is validated THE engine SHALL refuse, each with its own finding code, a gate that declares `normalise` and has no `check`, a kind whose `name` is no slug or repeats another kind's in the gate, a kind with no `repair` or no `extract`, and a kind whose `artifact` is no key that the gate's unit produces as a `file`.

- GIVEN a gate that declares a kind and has no `check` WHEN the workflow is validated THEN it is refused with its own finding code
- GIVEN a kind that names an artifact the unit produces as a `value` WHEN the workflow is validated THEN it is refused with its own finding code
- GIVEN a gate that declares two kinds of distinct slugs for a file artifact of its unit and has a `check` WHEN the workflow is validated THEN it validates

### NRM-B16 A step that does not end

WHEN the step runs longer than the gate's check limit plus 30 s ([CHK-B16](check-contract-and-command-runs.spec.md)) THE engine SHALL end the process that runs it with its process tree, leave the artifacts as they were and decide the gate as it does for a check past its limit ([CHK-B15](check-contract-and-command-runs.spec.md)).

- GIVEN a kind whose `repair` never returns WHEN the check limit plus 30 s has passed THEN the process and its tree are ended, the file is as it was and the gate pauses with kind `escalation` and reason `environmental` and spends no retry

## Acceptance criteria

- NRM-AC1 (NRM-B1): In an engine fixture run, the step of a gate that declares a kind runs after the `after` script of a hybrid step wrote its file and before the gate's check read it, a gate that declares none leaves no `repair` record, and an attempt whose session ended not ok runs no step
- NRM-AC2 (NRM-B2): In an engine fixture run whose kind strips the spaces that end a line under an `extract` that ignores them, the file holds the lines without the spaces, the check, a scripted judge that opens the file and a later unit read the repaired lines, the state's digest is the same before and after the check call, and the checkpoint commit of a following writer block holds the repaired lines
- NRM-AC3 (NRM-B3, NRM-B6): A fixture kind whose repair also deletes a line and one whose repair leaves text its `extract` cannot read each leave the file as it was and a `repair` record with the outcome `refused` and the reason `meaning`, a fixture whose first kind is refused applies the second kind's change to the text before the first, and a file that its `extract` cannot read and an artifact whose path leaves the workspace each leave the file as it was and no `repair` record
- NRM-AC4 (NRM-B4): A fixture kind whose repair appends a line each time it runs leaves the file as it was and a refusal with the reason `unstable`, and a retry attempt on a file the step repaired changes nothing and writes no `repair` record
- NRM-AC5 (NRM-B5, NRM-B8): A fixture repair that raises an error whose message holds a planted word leaves the file as it was and a record with the reason `failed` and the error's type, one that returns no text leaves the reason `failed`, and no field of any `repair` record of the run holds the word or any text of the artifact
- NRM-AC6 (NRM-B7): A fixture refusal beside a check that returns PASS ends the gate in FAIL with one finding that names the kind and the reason, and a retry, beside a failing finding of the check lists both with the check's first, and the same refusal on two attempts whose second step changed a file pauses the run with cause `check_repeat`
- NRM-AC7 (NRM-B8, NRM-B9): The `repair` records of a fixture run hold the artifact's key, the kind, the outcome, the reason and the error as NRM-B8 gives them, `place` 4 and `count` 2 for a repair of lines 4 and 5, `place` 2 and `count` 1 for the removal of line 2, `place` null and `count` 0 for a raise, and none for a gate whose step changed and refused nothing
- NRM-AC8 (NRM-B10): An engine fixture whose check fails a file with spaces at the end of a line passes the unit on its first attempt under a gate with a kind that strips them, with no retry spent and one step session of the stand-in executor, and a file that also holds a defect no kind repairs is retried with that defect alone as the check's finding
- NRM-AC9 (NRM-B11, NRM-B12): The preview of a fixture retry attempt prints the check's findings and one line with the kind, the artifact, the place and the count, that of a first attempt prints no such line, the line of a refusal gives its reason, and after each preview the file's bytes and the state's digest equal those at its start, the run log holds no `repair` record and the thread's counts of repairs are unchanged
- NRM-AC10 (NRM-B13): The detail document of a fixture thread whose kind repaired 3 lines in one attempt and 2 in another and was refused once holds `repairs` with `repaired` 5 and `refused` 1 for the kind, one whose records name two kinds holds the figures of each, and one whose gates declare no kind holds no `repairs`
- NRM-AC11 (NRM-B14): `report` over two fixture threads shows the period's and each thread's `repaired` and `refused` per kind, and over a period with no `repair` record shows no repair figure
- NRM-AC12 (NRM-B15): Each refusal of NRM-B15 has a fixture that fails validation with its own finding code, and a gate with two kinds of distinct slugs for a file artifact and a check validates
- NRM-AC13 (NRM-B16): A fixture kind whose `repair` never returns is ended with its process tree at the check limit plus 30 s, leaves the file as it was and pauses the gate with kind `escalation` and reason `environmental`, spending no retry
