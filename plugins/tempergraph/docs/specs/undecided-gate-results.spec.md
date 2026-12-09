# Undecided gate results and remarks

## Purpose

What a gate does with an answer that decides nothing: a check result that is not decided, a judge's remark beside its grades, and a judge's block that names no place a retry of the step can change. None of them is a pass and none spends a retry of the step on a defect nobody named. The engine derives every verdict by rule ([ADR `independent-judge-engine-verdict`](../adr/independent-judge-engine-verdict.adr.md)); this spec adds the rules for these three answers to the derivation that [JDG-B13](judge-and-verdict.spec.md) owns.

## Depends on

- `check-contract-and-command-runs.spec.md`: what a check returns, its `MAYBE` result and `maybe` findings (CHK-B14), and the environmental result (CHK-B18)
- `judge-and-verdict.spec.md`: verdict derivation (JDG-B13), the marks of a place not opened (JDG-B15) and the one re-read (JDG-B17)
- `gate-and-human.spec.md`: what pauses as an escalation (HUM-B7) and the blockers a pause shows (HUM-B22)
- `map-unit.spec.md`: the check of a map's joined result (MAP-B12)
- `security.spec.md`: scrubbing a kept text (SEC-B8)

## Does not own

- What the judge's `gap` flag decides: `judge-and-verdict.spec.md`
- What a check counts as environmental itself: `check-contract-and-command-runs.spec.md`

## Behaviours

### UND-B1 A check's MAYBE is not decided, with its reason

WHEN a gate's check returns the result `MAYBE` ([CHK-B14](check-contract-and-command-runs.spec.md)) THE engine SHALL read it as not decided and write in the `check` record `undecided`, one entry for each finding with status `maybe` (its criterion, its place and its `message` as the reason) or, when no finding is `maybe`, one entry whose reason is the first line of the check's evidence.

- GIVEN a check whose result is `PASS` and one finding `maybe` with a message WHEN the gate reads it THEN the result is `MAYBE` and the `check` record's `undecided` holds that message as the reason
- GIVEN a check that returns `MAYBE` with no finding and two lines of evidence WHEN the gate reads it THEN `undecided` holds one entry whose reason is the first line
- GIVEN a check that returns `PASS` with no `maybe` finding WHEN its record is written THEN the record has no `undecided`

### UND-B2 A judged gate puts what is not decided to its judge

WHEN a result that is not decided reaches a gate with a judge and no command of the check could not start or proved nothing (UND-B3) THE engine SHALL start the judge session with each reason of `undecided` in its prompt, marked as neither a pass nor a failure for the judge to decide, and derive the verdict from the judge's grades as [JDG-B13](judge-and-verdict.spec.md) says.

- GIVEN a check finding `maybe` on a criterion and a judge that grades every criterion MET with evidence WHEN the gate decides THEN the run goes on, with no retry
- GIVEN the same finding and a judge that grades that criterion UNMET with a place in the step's output WHEN the gate decides THEN the step is retried, as the judge's verdict
- GIVEN a mechanical criterion whose check finding is `maybe` WHEN the judge prompt is rendered THEN it does not tell the judge the check verified the criterion

### UND-B3 A command that could not start or proved nothing takes the environmental route

WHEN a result that is not decided reaches a gate and one of the check's commands could not start, or failed in the workspace with the same exit code as the same command in the same folder at the run's base THE engine SHALL pause the run with kind `escalation` and reason `environmental`, as for an environmental result ([CHK-B18](check-contract-and-command-runs.spec.md)), with no judge session and no retry spent.

- GIVEN a check that runs a command ending with exit 128 before it runs anything, in the workspace and at the base, and returns `MAYBE` at a judged gate WHEN the gate decides THEN the run pauses with reason `environmental` and no judge session starts
- GIVEN a check whose command at the base could not start because its folder is not in the base commit, and that returns `MAYBE` WHEN the gate decides THEN the run pauses with reason `environmental`
- GIVEN a command that ends with exit 1 in the workspace and exit 0 at the base WHEN the check returns `MAYBE` at a judged gate THEN the judge session starts (UND-B2)

### UND-B4 Anything else not decided asks a person

WHEN a result that is not decided reaches a gate with no judge, or the check of a map's joined result ([MAP-B12](map-unit.spec.md)), and UND-B3 does not apply THE engine SHALL pause the run with kind `escalation` and reason `not_decided` ([HUM-B7](gate-and-human.spec.md)).

- GIVEN a script unit whose gate check returns `MAYBE` WHEN the gate decides THEN the run pauses with reason `not_decided`, and `proceed` goes on to the next unit
- GIVEN a map whose joined result's check returns `MAYBE` WHEN the gate decides THEN the run pauses with reason `not_decided` and the merge is kept

### UND-B5 Not decided is never a pass, a retry or a trip back

WHEN the engine pauses for a result that is not decided (UND-B3, UND-B4) THE engine SHALL spend no retry of the step, send no unit back, and list in the pause's `blockers` ([HUM-B22](gate-and-human.spec.md)) one entry for each entry of `undecided`, with its criterion, its place and the problem `not decided: <reason>`.

- GIVEN a script unit whose check finding is `maybe` with the message "no release matches" WHEN the run pauses THEN `blockers` holds one entry with the problem "not decided: no release matches" and no `budget` record was written

### UND-B6 A judge's answer has a remarks list beside its grades

WHEN a judge prompt is rendered THE engine SHALL ask in the answer format for `remarks`, a list of one-line suggestions that no criterion asks for, and tell the judge that a remark never blocks and that no grade falls below MET for a point that is only a remark; and WHEN a judgement is read THE engine SHALL take each text of `remarks`, or the `text` of an object there after its `place`, and ignore any other entry.

- GIVEN any judged gate WHEN its prompt is rendered THEN the answer format's template holds `remarks` and the instruction
- GIVEN a judgement whose `remarks` holds a text, an object with `place` and `text` and a number WHEN it is read THEN two remarks are kept

### UND-B7 A remark never changes the verdict

WHEN a judgement gives remarks THE engine SHALL derive the same verdict as for the same grades with no remark, spend no retry and start no pause for a remark, and pass each remark, as a note starting `remark: `, once to the prompt of the next attempt of the unit when it is retried and once to the next unit's first attempt when the run goes on.

- GIVEN a judgement that grades every criterion MET and gives one remark WHEN the gate decides THEN the run goes on with no pause and the next unit's prompt holds the remark
- GIVEN a judgement with one UNMET blocker and one remark WHEN the step is retried THEN the retry's prompt holds the remark and one retry is spent

### UND-B8 The judgement record keeps the remarks

WHEN a judgement that gives remarks is recorded THE engine SHALL write in its `judgement` record `remarks`, at most 10, each one line passed through the scrubber ([SEC-B8](security.spec.md)) and cut to 300 characters, and write no `remarks` for a judgement that gives none.

- GIVEN a remark of two lines holding a token that matches an API key pattern WHEN the record is written THEN the remark is one line and holds no part of the token
- GIVEN a judgement with twelve remarks WHEN the record is written THEN `remarks` holds the first ten

### UND-B9 A judge's block names its place and its owner

WHEN a verdict is derived THE engine SHALL give each failing blocker an `owner`: `earlier` when it names an earlier output in `defect_in`; `unknown` when it is PARTIAL or UNVERIFIABLE and marked as resting on a place the judge did not open ([JDG-B15](judge-and-verdict.spec.md)); the judge's own `owner` when it is `criterion` (the criterion as written is the defect) or `unknown` (the judge cannot tell which output holds it); and otherwise `step`, this step's output at the blocker's `place`.

- GIVEN a blocker UNMET with a place and no `owner` WHEN the verdict is derived THEN its owner is `step`
- GIVEN a blocker whose `defect_in` names an earlier output WHEN the verdict is derived THEN its owner is `earlier`

### UND-B10 A block owned by the criterion asks a person

WHEN a judgement fails a blocker whose owner is `criterion` and its blockers are neither all sent back nor all `no_change` under `escalate` ([JDG-B13](judge-and-verdict.spec.md)) THE engine SHALL pause the run with kind `escalation` and reason `criterion_defect`, spending no retry.

- GIVEN a judgement whose one failing blocker has owner `criterion` WHEN the gate decides THEN the run pauses with reason `criterion_defect` and the step is not retried

### UND-B11 A block that names no place in an output asks a person

WHEN no failing blocker of a judgement has owner `step` or `earlier`, and UND-B10 and the rules of [JDG-B13](judge-and-verdict.spec.md) for an unverifiable blocker, a trip back and `no_change` do not apply THE engine SHALL pause the run with kind `escalation` and reason `unplaced`, spending no retry, after the one re-read of [JDG-B17](judge-and-verdict.spec.md) when its condition holds.

- GIVEN a judgement whose only failing blocker is PARTIAL and marked as resting on a place not opened, beside an unmarked `gap` WHEN the gate decides THEN no re-read runs and the run pauses with reason `unplaced`
- GIVEN a re-read whose judgement marks its PARTIAL blocker again WHEN the gate decides THEN the run pauses with reason `unplaced` after two judge sessions and no retry
- GIVEN a judgement with one blocker of owner `unknown` and one UNMET blocker of owner `step` WHEN the gate decides THEN the step is retried

## Acceptance criteria

- UND-AC1 (UND-B1, UND-B4, UND-B5): A fixture script unit whose check returns a `maybe` finding, and one whose check returns `MAYBE` with no finding, each pause with reason `not_decided` before any session, with a `blockers` entry "not decided: <reason>", a `check` record whose `undecided` holds that reason and no `budget` record, and `proceed` goes on to the next unit
- UND-AC2 (UND-B1, UND-B2): A fixture judged gate whose check finding is `maybe` starts its judge with the reason in the prompt; a judge that grades MET goes on with no retry and one that grades UNMET retries the step
- UND-AC3 (UND-B3): A fixture judged gate whose check returns `MAYBE` after a command that ends the same way in the workspace and at the base pauses with reason `environmental` with no judge session and no retry; a command that could not start, or failed the same at the base, proves nothing, and one whose turn was spent, or that failed only after the change, does not
- UND-AC4 (UND-B6, UND-B7, UND-B8): A fixture judge that grades every criterion MET with two remarks goes on with no pause and no retry, its `judgement` record holds the remarks and the next unit's prompt holds them as `remark: ` notes; one that fails a blocker with a remark retries the step with the remark in the retry's prompt and one retry spent; twelve remarks, one of two lines with a token, leave ten one-line remarks with no part of the token
- UND-AC5 (UND-B9, UND-B10, UND-B11): A fixture judge whose blocker has owner `step` retries the step, one with owner `earlier` and `defect_in` goes back, one with owner `criterion` pauses with reason `criterion_defect` and one with owner `unknown` pauses with reason `unplaced`, each pause listing the blocker's owner and spending no retry; a blocker marked as not opened beside an unmarked `gap`, and one marked again by the re-read, pause with reason `unplaced`
- UND-AC6 (UND-B7, UND-B11): A fixture judge that grades a blocker UNVERIFIABLE beside remarks and the `gap` flag pauses with reason `unresolved_gap`, an answer with no parsable block pauses with reason `unparsed`, an answer with the `gap` flag and every criterion MET goes on, and a run with a passing check and a MET judgement writes no `undecided` and no `remarks`
