# Stop document

## Purpose

The stop document holds what an operator reads to answer a pause or report an end of a thread that is not running: why it stopped, what it cost and ran, and the command that continues it. The `why` verb prints it as text or JSON, so no second read is needed.

## Depends on

- `ask-unit.spec.md`: the questions of an ask pause (ASK-B8)
- `budgets-and-failures.spec.md`: the retry, loop and infrastructure counters (BUD-B8); the run cost cap (BUD-B9); causes that escalate at once (BUD-B11); the same check failure twice (BUD-B16)
- `check-contract-and-command-runs.spec.md`: the check record names the criteria that failed (CHK-B26)
- `compiler-and-flow.spec.md`: the attempt cap (CMP-B5)
- `contracts.spec.md`: a fact that is missing is not recorded, never zero (CON-B1)
- `decision-reasons.spec.md`: the six words of `--reason` (CLI-B24)
- `durability-and-resume.spec.md`: what an observer creates (DUR-B4); the status document (DUR-B11); an unfinished thread's resume command (DUR-B15); a wait for the machine's turn on the row (DUR-B21)
- `gate-and-human.spec.md`: the pause kinds (HUM-B7 to HUM-B10, HUM-B14); decisions (HUM-B12); the lines of a blocker (HUM-B16); the resume command of a pause (HUM-B20); blockers and their bound (HUM-B21, HUM-B22); the guard and a refused tool (HUM-B23, HUM-B25)
- `improvement-data.spec.md`: the lost-runner window (IMD-B23)
- `judge-and-verdict.spec.md`: the statement a judgement that set the gap flag keeps (JDG-B27)
- `killed-commands.spec.md`: a killed command pauses the gate (KIL-B4)
- `local-observability-store.spec.md`: the output a check's commands leave in the run folder (LOS-B8); the logs verb (LOS-B14)
- `run-control.spec.md`: a drain stop (RCT-B1)
- `run-detail-document.spec.md`: the records placed on an attempt (RDD-B10); text and clipping (RDD-B15); a contest's winner (RDD-B20); the pause block (RDD-B23)
- `run-events.spec.md`: the `run_exit` record (EVT-B15)
- `runs-without-a-final-exit.spec.md`: a lost runner is a final exit (SIL-B29)
- `subworkflow-unit.spec.md`: a child's pause and records (SWF-B2, SWF-B8)

## Does not own

- The facts a pause carries, their shapes and their bounds: `gate-and-human.spec.md`
- The detail document of one thread: `run-detail-document.spec.md`
- The hand-off of a lost runner to the loop: `runs-without-a-final-exit.spec.md`
- The verb words, and what the other read verbs write: `engine-cli.spec.md`
- The status document: `durability-and-resume.spec.md`

## Behaviours

### STD-B1 The verb prints the stop document

WHEN `why <selector> [--json]` names a thread that is not running THE engine CLI SHALL print its stop document as text, or with `--json` as one JSON document with `schema_version` 1 and the keys `thread_id`, `workflow`, `state`, `exit_code`, `exit_reason`, `unit`, `item`, `runner_lost`, `hand_over`, `pause`, `last_pause`, `attempt`, `cost`, `units`, `budgets`, `run`, `events`, `resume` and `left_out`, and exit 0.

- GIVEN a thread paused at an escalation WHEN `why <thread>` runs THEN it prints the text form and exits 0
- GIVEN that thread WHEN `why <thread> --json` runs THEN it prints one JSON document whose first key is `schema_version`
- GIVEN a finished thread WHEN `why <thread>` runs THEN it prints the state `finished` and the exit code 0, and exits 0

### STD-B2 A running thread has no stop document

WHEN `why` names a thread whose run lock is held THE engine CLI SHALL print that the thread is running, print no stop document, and exit 0.

- GIVEN a thread whose run lock is held WHEN `why <thread>` runs THEN it prints one line that says the thread is running and holds no pause, check or judgement fact
- GIVEN that thread WHEN `why <thread> --json` runs THEN the document holds `schema_version`, `thread_id`, `workflow` and the state `running`, and no other key but the `turn_wait` of STD-B24

### STD-B3 The verb writes nothing and starts nothing

WHEN `why` runs, whatever the thread's state, THE engine CLI SHALL open the checkpoint read-only and probe the lock without creating it as [DUR-B4](durability-and-resume.spec.md) says of `status`, write no file, folder or record, and start no process.

- GIVEN a state root with a running, a paused, a stopped and a finished thread WHEN `why` names each THEN every file of the state root and of the home folder keeps its hash and size
- GIVEN a thread whose runner was lost WHEN `why` names it THEN the ledger, the run log and the loop's tickets are as they were and no process starts

### STD-B4 A lost runner is reported

WHEN `why` names a thread whose lock is not held and whose newest segment has a `run_started` record and no `run_exit` record THE stop document SHALL say that the runner was lost.

- GIVEN a thread whose process was killed during a unit WHEN `why` runs THEN the text says the runner was lost and the JSON holds `runner_lost` true
- GIVEN a thread whose newest segment has a `run_exit` record WHEN `why` runs THEN `runner_lost` is false

### STD-B5 The verb that hands a lost runner over is named

WHEN the stop document says that the runner was lost and the thread's newest record is at most `lost_runner.window_days` ([IMD-B23](improvement-data.spec.md)) old THE stop document SHALL name `tempergraph status <thread>` as the verb that hands the runner to the loop ([SIL-B29](runs-without-a-final-exit.spec.md)), and name no verb otherwise.

- GIVEN the window at its default of 7 days and a lost runner whose newest record is 6 days old WHEN `why` runs THEN the text names `tempergraph status <thread>` and `hand_over` holds that command
- GIVEN the same window and a lost runner whose newest record is 8 days old WHEN `why` runs THEN the document names no verb and `hand_over` is null

### STD-B6 State, exit code and exit reason

WHEN the stop document is built THE engine SHALL state the thread's state, the exit code and the exit reason word that the `run_exit` record of its newest segment carries ([EVT-B15](run-events.spec.md)), the code and the word as not recorded when that segment has no such record.

- GIVEN a thread a person stopped at a gate WHEN built THEN the state is `stopped`, the exit code 4 and the exit reason `person`
- GIVEN a thread paused at an approval WHEN built THEN the state is `paused` and the exit code 3
- GIVEN a thread resumed after a pause whose new process was then killed WHEN built THEN the exit code and the exit reason are not recorded, and are not those of the pause

### STD-B7 The unit and item the thread stopped at

WHEN the stop document is built THE engine SHALL name the unit at which the thread stopped and, when it stopped at one item of a map, that item: the unit that the pause of its first pending gate names when paused, the unit the stop recorded when stopped, the unit of the next pending step when unfinished, and none when finished.

- GIVEN a thread paused at the item `i2` of a map WHEN built THEN the unit is the map's and the item is `i2`
- GIVEN a thread stopped at the unit `a` by a spent retry budget WHEN built THEN the unit is `a` and there is no item
- GIVEN a thread stopped at the unit `a` of a parallel block whose newest record names the unit `b` WHEN built THEN the unit is `a`

### STD-B8 The kind, reason and decision words of a pause

WHEN the thread is paused THE stop document SHALL give in `pause` the kind and the reason of its first pending gate and the decision words that gate accepts, from the first source that holds the pause ([RDD-B23](run-detail-document.spec.md)).

- GIVEN a thread paused at a gate escalation WHEN built THEN `pause` holds the kind `escalation`, that gate's reason and that gate's decision words
- GIVEN a thread paused before a unit by an operator's breakpoint WHEN built THEN `pause` holds the kind `breakpoint`, the reason `breakpoint` and the decision words `proceed` and `stop`
- GIVEN a thread whose pause was answered and which then stopped WHEN built THEN `pause` is null and the document holds no blocker, refused tool access or question

### STD-B9 The commands that continue the thread

WHEN the thread can be continued THE stop document SHALL give in `resume` each exact command that continues it: the command of each pending gate of a paused thread as HUM-B20 gives it, the `resume` command of the row of an unfinished one (DUR-B15), `tempergraph resume <workflow> <task> --decision <retry|back:<unit>|rewind:<unit>>` with `--reason` and its six words (CLI-B24) for a stopped one, and none for a finished one.

- GIVEN two gates of a parallel block pending WHEN built THEN `resume` holds the command of each, each naming its unit
- GIVEN a thread that a stop request left unfinished WHEN built THEN `resume` holds its row's command, which carries no `--decision`
- GIVEN a finished thread WHEN built THEN `resume` is empty

### STD-B10 Each blocker is one line

WHEN a paused thread's pause holds blockers THE stop document SHALL give each as one numbered line in `pause.blockers` with its criterion, place, problem and fix as HUM-B16 shapes them, in the order the pause holds them.

- GIVEN blockers that are a finding with a criterion, a place, a problem and a fix, and a finding with a criterion and a problem only WHEN built THEN two numbered lines, the first with four parts and the second with two
- GIVEN a thread paused at an approval WHEN built THEN there is no blocker line

### STD-B11 Refused tool access and the guard

WHEN a paused thread's pause holds refused tool access or a guard THE stop document SHALL give each refused tool access in `pause.tool_access` with its name, class and, where they apply, path class and prefix, and the guard in `pause.guard` with its reason and, where they apply, tool, subagent flag and prefix (HUM-B23, HUM-B25).

- GIVEN a read refused outside the workspace WHEN built THEN `pause.tool_access` holds an entry with the tool's name, the class `outside_workspace` and the path class `outside`
- GIVEN a judgement the guard discarded because a judge called a tool outside its view set WHEN built THEN `pause.guard` holds the reason `outside_call`, the tool's name and the subagent flag
- GIVEN a pause that holds neither WHEN built THEN `pause` has no `tool_access` key and no `guard` key

### STD-B12 The questions still open

WHEN a thread is paused at an ask THE stop document SHALL give in `pause.questions` each question not yet answered with its name, text, choices, default and whether it is required (ASK-B8), and no question already answered.

- GIVEN an ask of three questions, one with choices and a default, one optional and one answered WHEN built THEN the two unanswered are given, the first with its choices and default and the second marked not required
- GIVEN a thread paused at an escalation WHEN built THEN `pause` has no `questions` key

### STD-B13 The newest attempt of the unit

WHEN the stop names a unit THE stop document SHALL give in `attempt` the unit's newest attempt, its number in `attempt.number`: the last attempt of its last visit, the last of the item the stop names when it names one, and, for a contest, the one of the slot its pick kept (RDD-B20) or of the first slot when the pick kept none, with the records that RDD-B10 places on it; `attempt` is null when the unit has no attempt and STD-B23 gives none.

- GIVEN a unit whose attempt 1 was judged and whose attempt 2 failed for an infrastructure cause WHEN built THEN `attempt.number` is 2
- GIVEN a map paused at its item `i2` after the item `i1` ran later WHEN built THEN the attempt is the newest one of `i2`
- GIVEN a pause inside a sub-workflow's child ([SWF-B2](subworkflow-unit.spec.md)) WHEN built THEN the attempt is the newest one of the child's unit, found by the records that carry the child ([SWF-B8](subworkflow-unit.spec.md))

### STD-B14 The check of that attempt

WHEN the newest attempt has a check record THE stop document SHALL give in `attempt.check` its `result`, its `environmental` mark, the criterion ids it names as failed in `failed` (CHK-B26), its `evidence` clipped as STD-B20 says and, when the check ran a command (LOS-B8), in `output` the command `tempergraph logs <thread> --kind check --session <unit>.<attempt>` that prints the full output (LOS-B14), within STD-B31.

- GIVEN an attempt whose check FAILed the criteria `c1` and `c2` after running a command WHEN built THEN `attempt.check` holds the result `FAIL`, the ids `c1` and `c2` in `failed`, its evidence clipped to 200 characters and the logs command of that attempt in `output`
- GIVEN a check that ran no command WHEN built THEN `attempt.check.output` is null

### STD-B15 The judgement of that attempt

WHEN the newest attempt has a judgement record THE stop document SHALL give in `attempt.judge` its `met` count of its `total` criteria and, in `unmet`, each criterion that is neither MET nor N/A with its id, or its number when it has none, and its status.

- GIVEN a judgement of six criteria in which `c3` is UNVERIFIABLE and `c5` is UNMET WHEN built THEN `attempt.judge` gives 4 met of 6 and lists `c3` UNVERIFIABLE and `c5` UNMET in `unmet`
- GIVEN a judgement that met every criterion WHEN built THEN it gives 6 met of 6 and `unmet` is empty

### STD-B16 What the attempt lacks is said

WHEN the newest attempt has no check record, or no judgement record, THE stop document SHALL say `no check recorded`, or `nothing was judged`, in the text form and hold null in `attempt.check`, or in `attempt.judge`, in the JSON form.

- GIVEN a thread that stopped with exit 5 after the infrastructure tries of an attempt were spent WHEN built THEN it says `no check recorded` and `nothing was judged`
- GIVEN a check FAIL marked environmental, for which no judge runs, WHEN built THEN it gives the check and says `nothing was judged`
- GIVEN a thread that stopped with exit 5 on a spent retry budget after a judged attempt WHEN built THEN it gives the judgement and does not say `nothing was judged`

### STD-B17 The cost so far

WHEN the stop document is built THE engine SHALL give in `cost` the reported cost, the estimated cost and whether the figure is incomplete, as the thread's status row holds them ([DUR-B11](durability-and-resume.spec.md)).

- GIVEN a thread whose sessions reported their cost WHEN built THEN `cost.reported` is the figure of its status row
- GIVEN a thread whose sessions reported no cost WHEN built THEN `cost.reported` is not recorded

### STD-B18 The two forms hold the same facts

WHEN a stop document is printed in both forms THE engine CLI SHALL give the JSON form every fact the text form holds, with the same values and the same left-out counts, and no fact the text form lacks.

- GIVEN a pause with three blockers WHEN printed both ways THEN the three blocker lines of the JSON form equal those of the text form and the left-out counts agree
- GIVEN an ask with two open questions WHEN printed both ways THEN the name, text, choices, default and required flag of each question are in both forms

### STD-B19 A fact that is not recorded

WHEN a fact the document names is not recorded THE engine SHALL show it as not recorded, the words `not recorded` in the text form and null in the JSON form, and never as zero, an empty text or a default ([CON-B1](contracts.spec.md)).

- GIVEN a thread whose newest segment has no `run_exit` record WHEN built THEN `exit_code` is null in the JSON form and the text says `not recorded` for it
- GIVEN a status row with no cost figure WHEN built THEN the cost is shown as not recorded and not as 0

### STD-B20 Text is scrubbed and clipped

WHEN text taken from a run, a payload or an evidence file is put in the document THE engine SHALL scrub it as [RDD-B15](run-detail-document.spec.md) does and clip it to 200 characters, a clipped text ending in `…`, except a command the document gives, which it prints whole as the engine built it.

- GIVEN a blocker whose problem holds a token that matches an API key pattern WHEN built THEN its line holds no part of the token
- GIVEN a question whose text is 500 characters long WHEN built THEN the document holds its first 199 characters and `…`
- GIVEN a resume command of 300 characters WHEN built THEN it is printed whole

### STD-B21 What is left out is counted

WHEN the document does not show every item of a list THE engine SHALL give in `left_out`, under the list's name (`resume`, `failed`, `unmet`, `blockers`, `tool_access`, `questions`, `budgets`, `units`, `earlier` or `events`), the number of items it does not show, those past a list's own bound included, counting among the blockers those the pause itself left out ([HUM-B22](gate-and-human.spec.md)), and end the text form with one line that gives the same counts.

- GIVEN a pause whose payload lists 20 blockers and left 5 out, and a text form that holds all 20 WHEN built THEN `left_out.blockers` is 5 and the last line of the text says so
- GIVEN a document that shows every item of every list WHEN built THEN `left_out` is empty and the text has no such line

### STD-B22 The text form stays within 4,000 characters

WHEN the text form would take more than 4,000 characters THE engine SHALL leave items out of both forms, one at a time from the end of the list whose items then take the most characters in the text form (the one named last in STD-B21 among equals), until the text form takes at most 4,000 characters.

- GIVEN a pause of 20 blockers of 200 characters each WHEN built THEN the text form has at most 4,000 characters, shows the first blockers and `left_out.blockers` is the number not shown
- GIVEN 12 blockers and 12 refused tool accesses that each take 200 characters in the text form WHEN built THEN items are left out of the two lists in turn, the refused tool accesses first
- GIVEN a document of 1,500 characters WHEN built THEN no item is left out

### STD-B23 The check of a gate that has no attempt

WHEN the last visit of the unit the stop names has no attempt and a check record THE stop document SHALL give in `attempt` the newest check record of that visit as STD-B14 gives a check, with `attempt.number` and `attempt.judge` null and `attempt.check.output` as STD-B31 gives it.

- GIVEN a thread paused at a gate that has no step, whose check FAILed the criteria `c1` and `c2` WHEN built THEN `attempt.check` holds the result `FAIL` and the ids `c1` and `c2`, and the text says the attempt's number is not recorded
- GIVEN a unit whose last visit has neither an attempt nor a check record WHEN built THEN `attempt` is null

### STD-B24 A running thread says that it waits for the machine's turn

WHEN `why` names a thread whose run lock is held and whose status row holds `turn_wait` ([DUR-B21](durability-and-resume.spec.md)) THE engine CLI SHALL say in its one line that the thread waits for the machine's turn, with the command's `prefix`, its `cwd` when it has one, the instant the wait began and, when the row holds them, its place and the holder's thread id and prefix, and with `--json` add the key `turn_wait` holding the keys of the row's `turn_wait`.

- GIVEN a thread whose long command has waited 5 s for the machine's turn behind another run's command WHEN `why <thread>` runs THEN it prints one line that says the thread is running and waits for the machine's turn, with the command's prefix, the instant the wait began, its place and the holder's thread id and prefix
- GIVEN that thread WHEN `why <thread> --json` runs THEN the document holds `turn_wait` with `prefix`, `cwd`, `since`, `place`, `ahead`, `holder` and `holder_prefix` besides `schema_version`, `thread_id`, `workflow` and the state `running`
- GIVEN a running thread that waits for no turn WHEN `why <thread> --json` runs THEN the document holds no `turn_wait` key

### STD-B25 What the judge could not reach

WHEN a judgement the engine read for the newest attempt sets the gap flag THE stop document SHALL give in `attempt.judge.gap_statement` the statement that the judgement's record holds ([JDG-B27](judge-and-verdict.spec.md)), scrubbed and clipped as STD-B20 says, or `not recorded` when the record holds none, and give no `gap_statement` for any other judgement.

- GIVEN a thread paused at an unresolved gap whose newest judgement set the gap flag, kept the statement "the build log could not be opened" and graded `c3` UNVERIFIABLE WHEN built THEN `attempt.judge.gap_statement` holds that statement and `unmet` lists `c3` UNVERIFIABLE
- GIVEN a judgement that set the gap flag and whose record holds no statement WHEN built THEN `gap_statement` reads `not recorded` in the text form and is null in the JSON form
- GIVEN a judgement that did not set the gap flag, and one the engine could not read WHEN built THEN `attempt.judge` has no `gap_statement` key

### STD-B26 The cost by unit and the budgets

WHEN the document is built THE engine SHALL give in `units` each unit that ran a session with its cost and session count, the 4 costliest shown largest first (a cost not recorded last), the session count in `cost.sessions`, and in `budgets` each counter with its use, limit and recorded cause (BUD-B8) and the run cost cap with the cost so far (BUD-B9).

- GIVEN six units that ran sessions WHEN built THEN four are shown, largest first, and `left_out.units` is 2

### STD-B27 The engine and the last records

WHEN the document is built THE engine SHALL give in `run` the newest segment's engine version and number, the newest record's sequence number and in `read_on` the command `tempergraph events <thread> --since <n>` that prints from the first record shown, and in `events` the 6 newest records, one line each.

- GIVEN a log of 30 records WHEN built THEN 6 are shown and `left_out.events` is 24
- GIVEN no run log WHEN built THEN those facts are not recorded

### STD-B28 The gate of the newest attempt

WHEN the newest attempt has a gate record THE stop document SHALL give in `attempt.gate` its verdict and route and in `attempt.repeat_cause` the cause RDD-B10 gives a RETRY.

- GIVEN a third attempt whose judge left `c1` unmet WHEN built THEN the gate is RETRY and the cause `blocker:c1`

### STD-B29 Earlier attempts

WHEN the newest attempt has attempts before it in its visit and item THE stop document SHALL give in `attempt.earlier` the 2 newest of them, newest first, each one line of its number, check result, failed ids, met count of total, gate verdict, route and repeat cause.

- GIVEN five attempts of one visit WHEN built THEN 4 and 3 are shown and `left_out.earlier` is 2

### STD-B30 The last answered pause

WHEN the thread is not paused THE stop document SHALL give in `last_pause` the unit (`<unit>/<child unit>` in a child), kind and reason of the newest `pause` record a decision answered, null and the text `none` when there is none.

- GIVEN a thread stopped at a budget pause WHEN built THEN `last_pause` names its unit, `budget` and `retry_budget`

### STD-B31 An output command names that check's output only

WHEN the document gives a check THE stop document SHALL give a `logs` command in `output` only when the check's folder holds files and no check of an item, another child or the parent with the same unit name writes there; for a gate with no step it names the unit.

- GIVEN a gate with no step whose check ran a command WHEN built THEN `output` prints that output
- GIVEN a child's unit whose name a parent unit's check shares WHEN built THEN `output` is null

### STD-B32 A criterion marked N/A

WHEN the judgement marks criteria N/A THE stop document SHALL count them in `attempt.judge.not_applicable` and list none in `unmet`.

- GIVEN one MET, one UNMET and two N/A WHEN built THEN `unmet` lists one and `not_applicable` is 2

### STD-B33 A thread that cannot be read

WHEN `why` names a thread whose checkpoint cannot be read THE engine CLI SHALL print the state `unreadable` and the error's name as `status` does, in one line or with `--json` beside `schema_version`, `thread_id` and `workflow`, and exit 1 with no traceback.

- GIVEN a checkpoint that holds no database WHEN `why` runs THEN it prints `unreadable` and exits 1

## Acceptance criteria

- STD-AC1 (STD-B1, STD-B2): `why` prints the text form of a fixture paused, stopped, unfinished and finished thread with exit 0 and, with `--json`, one JSON document whose first key is `schema_version`; for a fixture running thread it prints one line that says so and, with `--json`, no key beyond `schema_version`, `thread_id`, `workflow` and `state`
- STD-AC2 (STD-B3): With the hash and size of every file of a fixture state root and home folder taken before and after, `why` on a fixture running, paused, stopped, finished and lost-runner thread leaves them unchanged, adds no line to any log and starts no process
- STD-AC3 (STD-B4, STD-B5): A fixture thread killed before its `run_exit` is reported as a lost runner; the document names `tempergraph status <thread>` when its newest record is 6 days old and no verb when it is 8 days old, and a later `status` still hands it over once
- STD-AC4 (STD-B6, STD-B7): Fixture threads paused at a gate and at one item of a map, stopped by a person, left unfinished by a stop request (RCT-B1), lost after a resume and finished show the state, exit code, exit reason, unit and item that STD-B6 and STD-B7 give, the lost one showing no exit code and no exit reason
- STD-AC5 (STD-B8, STD-B9): Fixture threads paused at each pause kind, with two gates pending, stopped by a person, left unfinished by a stop request and finished show the `pause` and `resume` that STD-B8 and STD-B9 give, and a fixture thread whose pause was answered and which then stopped has `pause` null
- STD-AC6 (STD-B10, STD-B11, STD-B12): A fixture pause with two findings gives two numbered lines, one on a refused read gives its name, class and path class, one on a discarded judgement gives its guard, one at an ask gives its unanswered questions only, and one at an approval gives none of them
- STD-AC7 (STD-B13, STD-B14, STD-B15, STD-B16): A fixture unit whose attempt 1 was judged and whose attempt 2 failed for an infrastructure cause gives attempt 2 with `no check recorded` and `nothing was judged`; an attempt whose check failed two criteria and whose judgement left two unmet gives the result, the two ids, its clipped evidence, the logs command and the two criteria; a spent retry budget after a judged attempt does not say `nothing was judged`
- STD-AC8 (STD-B17, STD-B19): The document of a fixture thread gives the reported and estimated cost of its status row and whether it is incomplete, and shows the exit code of a thread with no `run_exit` and the cost of a thread whose sessions reported none as not recorded, never as 0
- STD-AC9 (STD-B18): For a fixture pause with blockers and for a fixture ask, every fact of the text form is in the JSON form with the same value, and the JSON form holds no other fact
- STD-AC10 (STD-B20): A canary token in a blocker, a question and an evidence line is in no output of `why`, a 500-character text is cut to 200 characters ending in `…`, and a 300-character resume command is printed whole
- STD-AC11 (STD-B22): The text form of a fixture thread paused at an escalation of each reason that HUM-B7, HUM-B14, HUM-B21, HUM-B23, BUD-B11, BUD-B16 and KIL-B4 give, at a budget (HUM-B8), an approval (HUM-B9), an event wait, an ask and a breakpoint (HUM-B10) has at most 4,000 characters, also when its pause holds 20 blockers of 1,000 characters, or 20 questions of 500 characters
- STD-AC12 (STD-B22): The text form of a fixture thread stopped by a person (HUM-B12), at a spent retry or loop budget or after spent infrastructure tries (BUD-B8), at the attempt cap (CMP-B5) or at the run cost cap (BUD-B9), left unfinished by a stop request (RCT-B1), lost (SIL-B29) or finished has at most 4,000 characters
- STD-AC13 (STD-B21, STD-B22): For a fixture pause of 25 blockers of 1,000 characters, of which the gate lists 20, and for a fixture ask of 20 questions of 500 characters, `left_out` plus the items shown equals the items the pause holds and the last line of the text form gives the counts, and a fixture document that fits has no `left_out` entry and no such line
- STD-AC14 (STD-B13): The attempt of a fixture map paused at its item `i2` after `i1` ran later is the newest of `i2`; that of a fixture contest whose pick kept its second slot is that slot's, and the first slot's when the pick kept none; and that of a fixture pause inside a sub-workflow's child is the newest of the child's unit
- STD-AC15 (STD-B23): A thread a real run paused at a gate that has no step gives that gate's check result in `attempt.check` with a null `attempt.number`; fixture records of such a gate whose check failed two criteria give the two ids; and a visit with no attempt and no check record gives a null `attempt`
- STD-AC16 (STD-B24): `why` on a fixture running thread whose long command waits for the machine's turn prints one line that says so with the command's prefix, the instant the wait began, its place and the holder, `--json` adds `turn_wait` with the keys and values of its status row's `turn_wait`, a fixture running thread that waits for no turn gets neither, and the state root keeps its hashes (STD-B3)
- STD-AC17 (STD-B25): The document of a fixture thread paused at a blocker graded UNVERIFIABLE by a scripted judge that set the gap flag with a statement holding a planted API key pattern gives, in both forms, `attempt.judge.gap_statement` with that statement scrubbed and clipped to 200 characters beside the criterion in `unmet`; a judgement that set the flag with no statement gives `not recorded`; and a judgement that did not set the flag, and an unparsed one, give no `gap_statement`
- STD-AC18 (STD-B26, STD-B27): A real finished run gives its units by cost, session counts, engine, segment, newest sequence number and 6 last records, `read_on` printing from the first; a real spent retry budget gives its counter
- STD-AC19 (STD-B28, STD-B29, STD-B30): A real pause on spent retries gives the RETRY gate, route, cause and two earlier attempts; stopped, it gives that pause; a real thread with none says `none`
- STD-AC20 (STD-B14, STD-B23, STD-B31, STD-B32): A real gate with no step whose check ran a command gives a command that prints that output; a fixture child's is null when a parent check shares its unit name; N/A is counted apart
- STD-AC21 (STD-B7, STD-B33): A real and a fixture stopped thread name the unit their stop recorded, also when a later record names another; `why` on a real corrupted checkpoint prints `unreadable` in both forms, exits 1 and changes no file
- STD-AC22 (STD-B3, STD-B18, STD-B21, STD-B22): A fixture with every list long fits 4,000 characters, shown plus left out adding up per list; it and a real paused and stopped thread hold the same facts in both forms
