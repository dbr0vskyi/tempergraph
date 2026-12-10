# Stop document: the run so far

## Purpose

The stop document also tells what led to the stop: the budgets used, the cost by unit, the engine and the place in the run log, the newest records, the gate and repeat cause of the newest attempt, the attempts before it, the last pause a decision answered, and a command for the full output of every check it gives. An operator reports the end of a thread, and checks it before a resume, from this one read.

## Depends on

- `stop-document.spec.md`: the document, its forms, what is not recorded and the size bound (STD-B1, STD-B13, STD-B14, STD-B18 to STD-B23)
- `budgets-and-failures.spec.md`: the counters (BUD-B8); the run cost cap (BUD-B9); the same check failure twice (BUD-B16)
- `run-events.spec.md`: the `run_started` record (EVT-B10); the `budget` and `pause` records (EVT-B13); the events verb (EVT-B22)
- `run-detail-document.spec.md`: an attempt's gate and repeat cause (RDD-B9)
- `gate-and-human.spec.md`: decisions (HUM-B12)
- `local-observability-store.spec.md`: a check's output in the run folder (LOS-B8); the logs verb (LOS-B14)
- `subworkflow-unit.spec.md`: a child's records (SWF-B8)

## Behaviours

### STD-B27 The budgets used

WHEN the stop document is built THE engine SHALL give in `budgets` each budget counter of the thread ([BUD-B8](budgets-and-failures.spec.md)) with its `used` count, its `limit` and the `cause` of its newest `budget` record ([EVT-B13](run-events.spec.md)), and the run cost cap ([BUD-B9](budgets-and-failures.spec.md)) with the cost so far when the workflow sets one.

- GIVEN a unit `a` whose two retries were spent on blockers WHEN built THEN `budgets` holds `a.retries` used 2 of 2 with the cause `blockers`
- GIVEN a counter the checkpoint holds and no `budget` record names WHEN built THEN its cause is not recorded
- GIVEN a thread with no counter and no cap WHEN built THEN `budgets` is empty and the text says `budgets: none recorded`

### STD-B28 The cost by unit

WHEN the stop document is built THE engine SHALL give in `units` each unit that started a session, by its name (`<unit>/<child unit>` for a child's), with the cost its sessions reported, or estimated where none was reported, and its number of sessions, the costliest first and at most 4, and in `cost.sessions` the number of sessions of the thread.

- GIVEN six units that ran sessions WHEN built THEN `units` holds the four costliest, the costliest first, and `left_out.units` is 2
- GIVEN a unit whose sessions reported no cost WHEN built THEN its cost is not recorded and it comes after the units with a cost

### STD-B29 The engine and the place in the log

WHEN the stop document is built THE engine SHALL give in `run` the `engine_version` of the newest `run_started` record ([EVT-B10](run-events.spec.md)), the `segment` it starts and in `last_seq` the sequence number of the newest record.

- GIVEN a thread paused in segment 0 and stopped by a person in segment 1 WHEN built THEN `run.segment` is 1 and `run.last_seq` is the `seq` of the log's last record
- GIVEN a run log with no `run_started` record WHEN built THEN the engine version and the segment are not recorded

### STD-B30 The newest records

WHEN the stop document is built THE engine SHALL give in `events`, newest first, one line for each of the 6 newest records that enter a unit, check, gate, route, pause, answer a pause, charge a budget, request a stop, start or end a segment, and in `run.read_on` the command `tempergraph events <thread> --since <seq>` that prints the records from the oldest of them on ([EVT-B22](run-events.spec.md)).

- GIVEN a thread stopped by a person after a pause WHEN built THEN the first line of `events` is the segment's exit and the lines hold the decision and the pause
- GIVEN that thread WHEN the `read_on` command runs THEN it prints each record `events` names

### STD-B31 The gate of the newest attempt

WHEN the newest attempt, or the check of STD-B23, has a gate record THE stop document SHALL give in `attempt.gate` its `verdict`, the `token` it routed on and the unit it routed to in `route`, and in `attempt.repeat_cause` the cause that sent the attempt round again, as [RDD-B9](run-detail-document.spec.md) names it.

- GIVEN an attempt whose judge left criterion `c1` unmet with the retries spent WHEN built THEN `attempt.gate` holds the verdict `RETRY`, the token `ESCALATE` and the route `human`, and `repeat_cause` is `blocker:c1`
- GIVEN an attempt with no gate record WHEN built THEN `attempt.gate` and `repeat_cause` are null

### STD-B32 The attempts before the newest

WHEN the unit's visit holds attempts before the newest one (of the same item for a map) THE stop document SHALL give in `attempt.earlier`, newest first, at most 2 of them, each as one line with its number, its check result and the criterion ids it failed, the judge's met count of its total and its gate verdict.

- GIVEN a visit of three attempts each judged 0 of 1 met WHEN built THEN `attempt.earlier` holds attempts 2 and 1 with their checks, their met counts and the verdict `RETRY`
- GIVEN a visit of five attempts WHEN built THEN `attempt.earlier` holds attempts 4 and 3 and `left_out.earlier` is 2
- GIVEN a contest WHEN built THEN `attempt.earlier` is empty

### STD-B33 The last answered pause

WHEN the stop document of a thread that is not paused is built THE engine SHALL give in `last_pause` the unit, the kind and the reason of the newest `pause` record that a decision ([HUM-B12](gate-and-human.spec.md)) answered, and null when no pause was answered, which the text form gives as `none`.

- GIVEN a thread paused at unit `a` for a spent budget and then stopped by a person WHEN built THEN `last_pause` holds `a`, `budget` and `retry_budget`
- GIVEN a thread that finished with no pause WHEN built THEN `last_pause` is null and the text says `last answered pause: none`

### STD-B34 The output of a gate with no step

WHEN the check of STD-B23 belongs to a unit of the thread's own workflow and its commands left output under the unit's folder of the run ([LOS-B8](local-observability-store.spec.md)) THE stop document SHALL give in `attempt.check.output` the command `tempergraph logs <thread> --kind check --session <unit>.<folder>` that prints the output of the newest folder ([LOS-B14](local-observability-store.spec.md)).

- GIVEN a thread paused at a gate with no step whose check ran a command WHEN the `output` command runs THEN it prints that command's output
- GIVEN such a check that ran no command WHEN built THEN `output` is null and the text says `output: none available`

### STD-B35 A check whose output no command can name

WHEN the check of the newest attempt, or of STD-B23, belongs to a sub-workflow's child ([SWF-B8](subworkflow-unit.spec.md)) or to one item of a map THE stop document SHALL hold null in its `output` and say `output: none available` in the text form, and name no logs command.

- GIVEN a thread paused inside a child at unit `b`, where the parent has check output of its own unit `b` WHEN built THEN `output` is null and the text names no logs command
- GIVEN a thread paused at unit `b` of its own workflow whose check ran a command WHEN built THEN `output` is the logs command of STD-B14

## Acceptance criteria

- STD-AC19 (STD-B27, STD-B28, STD-B29, STD-B30): The document of a thread a real run paused with its retries spent and a person then stopped gives the retry counter with its used count, limit and cause, the unit's cost and session count, the engine version, segment 1 and the last `seq` of its log, and six newest records whose `read_on` command prints each of them; a fixture with six costly units gives four, the costliest first, and `left_out.units` 2; a log with no `run_started` gives the engine version as not recorded
- STD-AC20 (STD-B31, STD-B32, STD-B33): The document of that real thread gives the gate `RETRY` routed to `human`, the repeat cause `blocker:<id>`, attempts 2 and 1 as earlier lines and the last answered pause's unit, kind and reason, and a real finished thread with no pause gives `last answered pause: none`; a fixture visit of five attempts gives two earlier lines and `left_out.earlier` 2
- STD-AC21 (STD-B34, STD-B35): A thread a real run paused at a gate with no step whose check ran a command gives the logs command that prints that output; a thread a real run paused inside a child, beside a planted check output of a parent unit of the same name, gives a null `output`, `output: none available` and no logs command; a map item's check gives none
- STD-AC22 (STD-B27, STD-B28, STD-B30, STD-B32): The text form of a fixture with 30 budget counters, 10 costly units, long records and four earlier attempts of 300 failed ids each, stopped on each stop kind, has at most 4,000 characters with what it leaves out counted, and the JSON form of the real stopped thread holds every fact of its text form and no other
