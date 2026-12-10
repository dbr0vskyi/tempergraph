# Stop document: the run facts

## Purpose

The stop document of `stop-document.spec.md` also holds what an operator reads to report the end of a thread and to check it before a resume, so no second read of the detail document or the run log is needed: the budgets used, the cost by unit and the session count, the engine, segment and sequence number, the last records, the gate and repeat cause of the newest attempt, the attempts before it, the last answered pause, the unit the stop recorded and the error of a checkpoint that cannot be read. The keys are `budgets`, `spend`, `run`, `events`, `last_pause`, `attempt.gate`, `attempt.repeat_cause` and `attempt.earlier`; the document's bound, its left-out counts and its forms are those of `stop-document.spec.md`.

## Depends on

- `budgets-and-failures.spec.md`: the counters (BUD-B8); the run cost cap (BUD-B9); the same failure twice (BUD-B16)
- `durability-and-resume.spec.md`: the engine version of the status row (DUR-B11)
- `run-detail-document.spec.md`: the placement of records on an attempt and the repeat cause (RDD-B10)
- `run-events.spec.md`: the narrated records (EVT-B15)
- `stop-document.spec.md`: the document, its lists, its bound and its text rules (STD-B1, STD-B20 to STD-B22)
- `subworkflow-unit.spec.md`: a child's records (SWF-B8)

## Does not own

- The detail document and the run log: `run-detail-document.spec.md`, `run-events.spec.md`
- The `events` verb: `engine-cli.spec.md`

## Behaviours

### STD-B26 The gate and the repeat cause of the newest attempt

WHEN the newest attempt has a `gate` record THE stop document SHALL give in `attempt.gate` its verdict and route, and in `attempt.repeat_cause` the cause the detail document gives (RDD-B10); each is null when not recorded.

- GIVEN an attempt whose judge named the blocker `c-file` and whose gate said RETRY WHEN built THEN `attempt.gate` holds RETRY and its route and `repeat_cause` is `blocker:c-file`
- GIVEN an attempt with no gate record WHEN built THEN `attempt.gate` is null

### STD-B27 The attempts before the newest and the budgets used

WHEN the newest attempt has attempts before it in the same visit and item THE stop document SHALL give in `attempt.earlier` the two nearest, oldest first, each with its number, check result and failed ids, judge's met of total and gate verdict (BUD-B16), and SHALL give in `budgets` at most six counters that were used or hold a cause, each with `name`, `used`, `limit` and `cause`, the spent first, and the run cost cap (BUD-B8, BUD-B9); null when no counter is recorded.

- GIVEN a unit whose attempts 1 to 4 each failed WHEN built THEN `earlier` holds the attempts 2 and 3 and `left_out.earlier` is 1
- GIVEN a thread that spent the retries of `draft` WHEN built THEN `budgets` holds `draft.retries` with its used, its limit and its cause

### STD-B28 The cost by unit and the session count

WHEN the run log holds sessions THE stop document SHALL give in `spend.units` the cost of the four costliest units, largest first, each as `unit` and `cost` (a child's sessions count for the unit that holds the child), and in `spend.sessions` the count of sessions; `spend.sessions` is null when there is no run log.

- GIVEN six units that each spent a different sum WHEN built THEN the four largest are given, largest first, and `left_out.units` is 2

### STD-B29 The engine, the segment and the last records

WHEN the stop document is built THE engine SHALL give in `run` the `engine` version that ran the thread (DUR-B11), the `segment` of its newest `run_started` record and the `last_seq` of its newest record, and in `events` the six newest narrated records as scrubbed lines in `last` and the command `tempergraph events <thread> --since <n>` that prints from the first of them in `since`; each is null when not recorded.

- GIVEN a stopped thread WHEN `events.since` is run THEN it prints the records of `events.last` and those after them

### STD-B30 The last answered pause

WHEN the thread is not paused THE stop document SHALL give in `last_pause` the unit, kind and reason of the newest `pause` record that a `human` record answered, null when there was none; a paused thread has null.

- GIVEN a thread a person stopped at a budget pause WHEN built THEN `last_pause` holds that pause's unit, kind and reason
- GIVEN a finished thread that never paused WHEN built THEN `last_pause` is null and the text says there was none

### STD-B31 The unit the stop recorded

WHEN a thread is stopped and its checkpoint holds the stop THE stop document SHALL name the unit that record holds, whatever unit a later record names.

- GIVEN a parallel block whose stop names `a` and whose newest record names `b` WHEN built THEN the unit is `a`

### STD-B32 A checkpoint that cannot be read

WHEN `why` names a thread whose status row or checkpoint cannot be read THE engine CLI SHALL print, as `status` marks its row, one line, or with `--json` a document of `schema_version`, `thread_id`, `workflow`, the state `unreadable` and `error` (the exception's type), print no traceback and exit 1.

- GIVEN a thread whose checkpoint file is not a database WHEN `why <thread>` runs THEN it prints that the thread is unreadable and exits 1

### STD-B33 The new lists are left out like the others

WHEN the text form would take more than 4,000 characters THE engine SHALL treat `budgets`, `units` (of `spend`), `earlier` and `events` as lists of STD-B21 and STD-B22, named after `questions` and in that order, and count what it leaves out of them under those names.

- GIVEN a document whose attempts, counters and records take more than 4,000 characters WHEN built THEN the text form takes at most 4,000 characters, `events` loses items first among equals and `left_out` counts them

## Acceptance criteria

- STD-AC18 (STD-B27, STD-B28, STD-B29): A thread a real run stopped after spent retries gives its budgets with limit and cause, the session count of its log, the costliest unit first, the engine of its status row, the segment and last sequence number of its log and the six last records, and its `events.since` command prints from them; a thread with no log gives each as not recorded
- STD-AC19 (STD-B26, STD-B27, STD-B30): That thread gives the gate verdict and route of its newest attempt, the repeat cause, the attempts 1 and 2 one line each and its last answered pause; a paused thread has none, a finished one says there was none; fixture records of four failed attempts give the nearest two and count one
- STD-AC20 (STD-B14, STD-B15, STD-B23): A judgement with an `N/A` grade lists it nowhere but counts it; a real pause at a gate with no step gives no output command until the check's folder holds output, then the command that prints it; a child's check gives none
- STD-AC21 (STD-B31): A thread a real run stopped names the unit of its checkpoint's stop, and fixture records that name a later unit do not move it
- STD-AC22 (STD-B32): A thread whose checkpoint file is overwritten with text gives the unreadable line or document and exit 1 with no traceback
- STD-AC23 (STD-B33): A fixture document whose new lists are over their size takes at most 4,000 characters in the text form, and the items shown with `left_out` equal the items held
