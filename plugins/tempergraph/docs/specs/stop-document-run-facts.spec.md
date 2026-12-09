# Stop document run facts

## Purpose

The facts the stop document gives of the run as a whole, beside the facts of the stop itself ([STD-B1](stop-document.spec.md)): the budgets that were used, the cost by unit and the number of sessions, the engine that ran the thread and the place its run log has reached, the last records of the run with the command that reads on from them, and the last pause that was answered. A person reports an end and checks a thread before a resume from one read.

## Depends on

- `budgets-and-failures.spec.md`: the retry, loop and infrastructure counters (BUD-B8)
- `durability-and-resume.spec.md`: the cost and the engine version of the status row (DUR-B11)
- `run-detail-document.spec.md`: the detail document's budgets, run block, unit cost and last records (RDD-B7, RDD-B9)
- `run-events.spec.md`: the events verb (EVT-B22)
- `stop-document.spec.md`: scrub and clip (STD-B20)
- `stop-document-bound.spec.md`: what is left out is counted and the text form is bounded (STD-B21, STD-B22)

## Does not own

- How a fact that is not recorded is shown, and the keys and exit code of the verb: `stop-document.spec.md`
- The gate verdict, the repeat cause and the earlier attempts of the stopping unit: `stop-document-attempt-history.spec.md`
- The detail document's own blocks: `run-detail-document.spec.md`

## Behaviours

### SDR-B1 The budgets that were used

WHEN the stop document is built THE engine SHALL give in `budgets` each budget counter ([BUD-B8](budgets-and-failures.spec.md)) of the thread whose used count is above 0, in the order the workflow declares its units, each with its name, used count, limit and the cause of its newest `budget` record as the detail document gives them ([RDD-B7](run-detail-document.spec.md)), the cause as not recorded when no record gives one.

- GIVEN a unit whose check failed twice, with a retry budget of 2, and a thread stopped at it WHEN built THEN `budgets` holds that unit's retry counter with used 2, limit 2 and the cause its newest `budget` record holds
- GIVEN a thread none of whose counters was charged WHEN built THEN `budgets` is empty
- GIVEN a charged counter whose `budget` record the run log lacks WHEN built THEN the counter shows its used count and limit and its cause is not recorded

### SDR-B2 The cost by unit

WHEN the stop document is built THE engine SHALL give in `units` the four units that ran a session and whose cost figure is largest, largest first, each with its name, figure and completeness as the detail document gives them ([RDD-B9](run-detail-document.spec.md)), equal figures in the order the workflow declares its units, and count the other such units under `units` as [STD-B21](stop-document-bound.spec.md) says.

- GIVEN six units that all ran sessions WHEN built THEN `units` holds the four with the largest figures, largest first, and `left_out.units` is 2
- GIVEN a unit that ran no session WHEN built THEN it is not in `units`
- GIVEN a run log that cannot be read WHEN built THEN `units` is not recorded

### SDR-B3 The number of sessions

WHEN the stop document is built THE engine SHALL give in `cost.sessions` the number of sessions that the cost figures of the thread's status row cover ([DUR-B11](durability-and-resume.spec.md)), and not recorded when the row holds none.

- GIVEN a thread that ran four step sessions and one judge session WHEN built THEN `cost.sessions` is 5
- GIVEN a status row that holds no session count WHEN built THEN `cost.sessions` is null and the text says `not recorded` for it

### SDR-B4 The engine that ran the thread

WHEN the stop document is built THE engine SHALL give in `run.engine` the engine version that the thread's status row holds ([DUR-B11](durability-and-resume.spec.md)), and not recorded when the row holds none.

- GIVEN a thread whose last process ran on one engine version WHEN built THEN `run.engine` is that version
- GIVEN a status row that holds no engine version WHEN built THEN `run.engine` is null and the text says `not recorded` for it

### SDR-B5 Where the run log stands

WHEN the stop document is built THE engine SHALL give in `run.segment` the number of the newest segment of the run log and in `run.last_seq` the sequence number of its newest record, as the detail document gives them ([RDD-B7](run-detail-document.spec.md)), each as not recorded when the log cannot be read or does not hold it.

- GIVEN a thread resumed once after a pause, the first segment of a run being numbered 0 WHEN built THEN `run.segment` is 1 and `run.last_seq` is the sequence number of the log's last record
- GIVEN a thread whose run log cannot be read WHEN built THEN `run.segment` and `run.last_seq` are null and the text says `not recorded` for each

### SDR-B6 The last records of the run

WHEN the stop document is built THE engine SHALL give in `events` the last six run-log records of the kinds the detail document's last records hold ([RDD-B7](run-detail-document.spec.md)), newest first, one line each as that document gives it, scrubbed and clipped as [STD-B20](stop-document.spec.md) says, and no older record.

- GIVEN a run log with thirty such records WHEN built THEN `events` holds the last six, the newest first
- GIVEN a run log with three such records WHEN built THEN `events` holds the three
- GIVEN a run log that cannot be read WHEN built THEN `events` is not recorded

### SDR-B7 The command that reads on from them

WHEN `events` lists records THE stop document SHALL give in `events_command` the command `tempergraph events <thread> --since <seq>` ([EVT-B22](run-events.spec.md)), `<seq>` being one less than the sequence number of the oldest record `events` holds before [STD-B22](stop-document-bound.spec.md) leaves any out, so that it prints that record and every record after it, and null when `events` lists none.

- GIVEN a list whose oldest record has the sequence number 120 WHEN built THEN `events_command` ends in `--since 119` and, run, prints record 120 first
- GIVEN a thread whose run log holds no such record WHEN built THEN `events` is empty and `events_command` is null

### SDR-B8 The last pause that was answered

WHEN the thread is not paused THE stop document SHALL give in `last_pause` the unit, the item when it names one, the kind and the reason of the newest pause that a decision answered, a decision answering the newest earlier pause of its unit, and null when the run log records none.

- GIVEN a thread whose escalation at the unit `a` was answered by a decision and which then stopped at the unit `b` WHEN built THEN `last_pause` holds the unit `a`, the kind `escalation` and the reason of that pause
- GIVEN a thread that stopped though no pause was ever answered WHEN built THEN `last_pause` is null and the text says `last answered pause: none recorded`
- GIVEN a thread paused at a gate WHEN built THEN `last_pause` is null and the text has no such line

## Acceptance criteria

- SDR-AC1 (SDR-B1): A thread a real run of an engine fixture workflow stopped on a spent retry budget gives, in both forms, that unit's retry counter in `budgets` with the used count, limit and cause that `status <thread> --detail` gives for it; a fixture thread with no charged counter gives an empty `budgets`; and a charged counter whose `budget` record the log lacks gives its used count and limit and its cause as not recorded
- SDR-AC2 (SDR-B2, SDR-B3): A thread a real run of a fixture workflow of five units that ran sessions gives, in both forms, the four largest cost figures that `status <thread> --detail` gives, largest first, `left_out.units` 1 and `cost.sessions` equal to the number of its sessions; a fixture unit that ran no session is not listed, two fixture units with equal figures are listed in the order the workflow declares them, and a fixture thread whose run log cannot be read gives `units` as not recorded
- SDR-AC3 (SDR-B4, SDR-B5): A thread a real run stopped after one resume gives, in both forms, `run.engine` equal to the engine version of its status row, `run.segment` 1 and `run.last_seq` equal to the sequence number of the last record of its run log; a fixture thread whose run log cannot be read gives `run.segment` and `run.last_seq` as not recorded, and a fixture status row with no engine version gives `run.engine` as not recorded
- SDR-AC4 (SDR-B6, SDR-B7): A thread a real run stopped after more than six records of the kinds of the detail document's last records gives, in both forms, the last six, newest first, as `status <thread> --detail` gives them, and an `events_command` that, run, prints the oldest of them first and every record after it; a fixture thread with no such record gives an empty `events` and a null `events_command`, and a fixture record of 300 characters gives a line of at most 200 characters ending in `…`
- SDR-AC5 (SDR-B8): A thread a real run paused at a gate, answered with `retry` and then stopped at another unit gives that pause's unit, kind and reason in `last_pause`, in both forms; a thread a real run stopped with no pause answered gives null and the text `last answered pause: none recorded`; and a thread paused at a gate gives null and no such line
