# Run detail document

## Purpose

One versioned JSON document that describes a single thread in full: the declared plan, every visit and attempt of every unit, each attempt's step session, check, judge and gate, the sessions with their transcript and activity locations, the pause in front of a person, cost, and derived health. It is what a monitor draws when a person "enters" a run. It is built on demand by `status --detail <selector> --json` from the diagram model, the run log and the checkpoint opened read-only; it is never stored, calls no model and creates nothing (OVR-B15), so it never disagrees with the run log ([ADR `observers-read-files-not-sockets`](../adr/observers-read-files-not-sockets.adr.md)). The newer unit kinds add no section: scripts are attempts with no session, council members and chairs are sessions of the step with their round, contest slots are items, and an ask's questions are the pause's payload. The monitor and anyone drilling into a run depend on it; `health` fields are hints for a person, and nothing in the engine acts on them.

## Depends on

- `command-run-reuse.spec.md`: the commands a check record lists, their states, count and digest (CRR-B5, CRR-B6, CRR-B7)
- `check-contract-and-command-runs.spec.md`: the check preview (CHK-B17)
- `commands-left-to-the-gate.spec.md`: the criteria the record of a preview call names as failed (LTG-B9)
- `contest-unit.spec.md`: pick by rule (CTS-B1)
- `decision-reasons.spec.md`: the operator reason of a decision (CLI-B24)
- `criterion-selection.spec.md`: the criteria a gate did not select (CSL-B7)
- `durability-and-resume.spec.md`: cut-off attempt (DUR-B2)
- `gate-and-human.spec.md`: what pauses for a usage limit (HUM-B14); the lines of a visit's reason (HUM-B16); the pause's blockers, guard facts and refused tools (HUM-B21 to HUM-B25)
- `local-observability-store.spec.md`: the local store
- `loop-summary-and-review-retries.spec.md`: the loop's summary (SIL-B22)
- `run-events.spec.md`: units, sessions, checks and judgements (EVT-B12); ladders, risk, budgets, pauses and scripts (EVT-B13); councils, contests, workspaces, grants, rulings, stops and exits (EVT-B15); live progress file (EVT-B19); reset instant on the `pause` record (EVT-B27)
- `security.spec.md`: the publish boundary is a file boundary (SEC-B9)
- `stop-document.spec.md`: the key `map_list` and its members (STD-B29)
- `subworkflow-unit.spec.md`: a child pause (SWF-B2)
- `supervision-cost.spec.md`: supervision cost
- `supervision-metrics.spec.md`: supervision metrics

## Does not own

- The one-row-per-thread status document: `durability-and-resume.spec.md`
- The facts a pause carries and their bounds: `gate-and-human.spec.md`
- The entries and lines of a pause for a command killed at its limit: `killed-commands.spec.md`
- The continuation command: `ruling-and-continuation-words.spec.md`

## Behaviours

### RDD-B7 Document blocks

WHEN the detail document (schema version 1) is built THE engine SHALL write `schema_version`, `generated_at`, `run` (every field of the thread's status row plus `segment`, `last_seq`, local `run_dir` and `plan_digest`), `plan`, `units[]`, `pause`, `budgets` (each counter's used and limit, and the run cost cap with what is left of it), `health`, `supervision` (touches in time order with class, action, caller kind, decider, relay and wait seconds, the supervising host sessions seen so far, the level so far, and supervision cost so far with its completeness, [SUP](supervision-metrics.spec.md), [SCO](supervision-cost.spec.md)), `loop` (the thread's newest `loop_summary` record, [SIL-B22](loop-summary-and-review-retries.spec.md), `null` until a loop child has ended) and `events_tail` (the last 20 run-log records of kinds `unit_entered`, `check`, `gate`, `route`, `pause`, `human`, `budget` and `stop_requested`, one line each).

- GIVEN any thread WHEN its detail is built THEN every block is present, empty where nothing happened
- GIVEN a thread whose loop child has ended WHEN its detail is built THEN `loop` holds the counts of findings recorded and filed and at most three observations as category, unit and confidence, and no note text

### RDD-B8 Plan block

WHEN `plan` is built THE engine SHALL list the units in graph order, then the finalizer, each with `name`, `kind` (`step`, `map`, `fork`, `join`, `switch`, `human`, `sub_workflow`, `finalizer`), `gated`, declared executor and judge executor, alias, `edges` of `{target, on}` (the unit a verdict or arm takes, `human` for a pause, `end` for a stop) and `items` for map and fork, and when the diagram model's digest differs from the run's `plan_digest`, build it from the run's own records with `plan_stale = true`.

- GIVEN a diagram model whose digest differs from the run's WHEN the detail is built THEN `plan_stale` is true

### RDD-B1 Plan before any run

WHEN the detail is built for a thread that has reached unit 2 of 5 THE engine SHALL list all five units in `plan` in graph order with units 3 to 5 `not_reached`.

- GIVEN a thread at unit 2 of 5 WHEN the detail is built THEN units 3 to 5 are `not_reached`

### RDD-B9 Units, visits and attempts

WHEN `units[]` is built THE engine SHALL give each unit `state` (`not_reached`, `running`, `passed`, `failed`, `paused`, `skipped`), `visits[]`, `cost` (`reported`, `estimated`, `figure` as the run line counts it, `completeness`), `duration_s` and `share` of the run's cost figure; each visit `visit`, `entered_from` (the words of [EVT-B12](run-events.spec.md), a bare unit name in the run log reading as `back:<unit>`) and `attempts[]`; and each attempt `attempt`, `item`, `started_at`, `ended_at`, `step` (session), `check` (result, duration, `output_path`, clipped evidence), `judge` (session and verdict inputs: per criterion `{n, id, status}`, `met`, `total`, `blockers` with clipped evidence and fix from the local evidence file, `confidence` and source), `gate` (verdict, route target, guard status), `repeat_cause` on an attempt its gate sent round again (`blocker:<id>`, `check:FAIL` or `retry`), `scripts` for a script unit or a hybrid step and `council` for a council unit (`members`, the member names in the attempt's label order; `rounds[]`, per round its `round` and the counts `answered`, `spoiled`, `missing` and `changed` that [EVT-B13](run-events.spec.md) records; and `tally` and `outcome` as [EVT-B15](run-events.spec.md) records them), the unit's member, member re-ask and chair sessions standing in `step` with a `session_key` that names the member and the round.

- GIVEN a run log naming `entered_from = plan` WHEN read THEN the visit reads `back:plan`
- GIVEN a `vote` council of three members that ran round 0 and round 1 WHEN the detail is built THEN the attempt's `step` lists the six member sessions by key and its `council` shows the three members, two rounds with their `changed` counts, the `tally` and the `outcome`

### RDD-B10 Records placed by their envelope

WHEN a run-log record is placed THE engine SHALL open the attempt an `attempt_start` record's `session_key` names and put a unit's `check`, `judgement` or `gate` record in the open attempt of the `item` it names, or in the unit's open attempt when it names none, showing evidence and fix lines for the last judged attempt of each unit (kept in the checkpoint) and blocker ids only for earlier attempts until the evidence folder holds one judgement per attempt ([LOS](local-observability-store.spec.md)).

- GIVEN a unit judged twice WHEN the detail is built THEN the second attempt shows evidence and the first blocker ids only

### RDD-B2 Retry history

WHEN the detail is built for a unit whose first attempt was sent back by its judge and whose second passed THE engine SHALL show one visit with two attempts, the first with gate `RETRY`, its blockers and `repeat_cause = blocker:<id>`, the second with gate `PROCEED`.

- GIVEN attempt 1 with check PASS, judge 4/6, blockers c3 and c5 and gate RETRY, and attempt 2 with PASS, 6/6 and PROCEED WHEN the detail is built THEN both attempts show those values in one visit

### RDD-B3 Trip back

WHEN the detail is built after a gate routed `back:plan` from `code` THE engine SHALL give `plan` a second visit with `entered_from = back:code`, and end `code`'s first visit with gate `BACK` and route target `plan`.

- GIVEN a route `back:plan` from `code` WHEN the detail is built THEN `plan` has a second visit entered from `back:code`

### RDD-B19 Contest slots

WHEN the detail is built for a contest unit THE engine SHALL show every slot of each attempt as an entry of the visit's `attempts` whose `item` is the slot's name, in the order the slots are declared, holding that slot's own `step`, `check`, `judge`, `verdict` (its derived verdict), `keys` (`unmet_warnings`, `met` and `confidence`, as the pick compared them) and `cost` (as a unit's), place each record by the `item` it names, and set `skipped` true on a slot the attempt's cost cap kept from starting.

- GIVEN the three slots of the scenario of [CTS-B1](contest-unit.spec.md) WHEN the detail is built THEN the visit's `attempts` hold items `s1`, `s2` and `s3` in that order, and `s2` holds check PASS, `verdict` PROCEED, `keys` of 1 unmet warning, 6 met and confidence 0.85, and `cost` 0.40
- GIVEN `s1` and `s2` that ran at once and whose `check` and `judgement` records were written interleaved WHEN the detail is built THEN each holds only its own records
- GIVEN a slot whose check FAILs WHEN the detail is built THEN its entry shows check FAIL, no `judge` session, `verdict` null and `keys` null
- GIVEN an attempt whose cost cap kept `s3` from starting WHEN the detail is built THEN `s3` shows `skipped` true and no session

### RDD-B20 Contest winner

WHEN the detail is built for a contest unit THE engine SHALL set `winner` true on the slot the attempt's pick kept and false on every other slot of that attempt, and `winner` null on every slot of an attempt whose pick has not run or kept none.

- GIVEN the three slots of the scenario of CTS-B1 and the pick that kept `s2` WHEN the detail is built THEN `winner` is true on `s2` and false on `s1` and `s3`
- GIVEN three slots that are still running WHEN the detail is built THEN `winner` is null on each
- GIVEN every slot's check failing WHEN the detail is built THEN `winner` is null on each
- GIVEN `retry_scope: all` and a second attempt whose pick kept `s1` WHEN the detail is built THEN `winner` is true on `s1` of the second attempt and the first attempt's marks are as they were

### RDD-B11 Sessions

WHEN a step or judge session is shown THE engine SHALL give it `session_key`, `kind`, executor, alias, model, `session_id`, `transcript`, `activity_path`, `live_path`, `usage`, `tool_calls` count, `outcome` (`ok`, `timed_out`, `stalled`, `partial`, `infra_cause`, `error_kind`) and, when live, the live block.

- GIVEN a finished session WHEN shown THEN it has no live block

### RDD-B12 Live block

WHEN the detail is built with live data THE engine SHALL read from the live progress file and the activity journal ([EVT-B19](run-events.spec.md)) `open_tool` (name, capability, `input_summary`, elapsed seconds), `recent[]` (the last 10 finished calls with name, `input_summary`, `ok`, `duration_s`), `last_text` (scrubbed, clipped), `tokens_so_far` and `turns_so_far` (null until reported), `pgid` (POSIX), and `last_event_age_s`, using the previous complete read when the live file is mid-replace and never a partial JSON.

- GIVEN a live file being replaced WHEN read THEN the previous complete read is used

### RDD-B4 Live session

WHEN the detail is built with live data for a running judge whose open tool has been `Grep` for 12 s THE engine SHALL set `live.open_tool = {name: Grep, capability: search, elapsed: 12}` with up to ten earlier calls in `recent`.

- GIVEN `Grep` open for 12 s WHEN the detail is built THEN `open_tool` shows it with elapsed 12

### RDD-B13 Pause block

WHEN the thread is paused THE engine SHALL give `pause` the unit, kind, `question`, artifact keys with local paths (null for a value), decision words, exact resume commands, `waiting_since` and `waiting_s`.

- GIVEN a paused thread WHEN the detail is built THEN `pause` holds the exact resume commands

### RDD-B21 Reset instant in the pause block

WHEN the detail is built for a thread paused for a usage limit ([HUM-B14](gate-and-human.spec.md)) THE engine SHALL give the `pause` block `usage_limit_resets_at`, the value of the thread's latest `pause` record ([EVT-B27](run-events.spec.md)), null when none was reported.

- GIVEN a thread paused for a usage limit with a reported reset instant WHEN the detail is built THEN `pause.usage_limit_resets_at` is that instant
- GIVEN a thread paused for a usage limit whose executor reported no reset instant WHEN the detail is built THEN `pause.usage_limit_resets_at` is null
- GIVEN a thread paused at an approval WHEN the detail is built THEN `pause` has no `usage_limit_resets_at`

### RDD-B22 The pause block holds the facts of the pause

WHEN the detail is built for a paused thread THE engine SHALL give the `pause` block, beside the fields of RDD-B13, `item`, `reason`, `blockers` and `blockers_left_out`, and each of `tool_access`, `guard`, `repeated`, `escalation`, `winner` and `questions` that the pause holds, with the values the pause holds ([HUM-B21, HUM-B22, HUM-B23, HUM-B24](gate-and-human.spec.md)).

- GIVEN a thread paused by a check FAIL marked environmental with two failing findings WHEN the detail is built THEN `pause` holds `reason` `environmental`, `blockers` with the two entries and `blockers_left_out` 0
- GIVEN a thread paused at one item of a map WHEN the detail is built THEN `pause.item` names that item
- GIVEN a thread paused at the approval of a step WHEN the detail is built THEN `pause` has no `tool_access`, `guard`, `repeated`, `escalation`, `winner` or `questions` key

### RDD-B23 A paused thread's block is never null

WHEN the detail is built for a thread whose state is `paused` THE engine SHALL give `pause` a block that is never null, holding `unit`, `kind`, `reason` and `decisions` from the first source that holds the pause: the first payload the checkpoint holds pending, else the pause the checkpoint's state records for the unit, else the thread's latest `pause` record of the run log, a field that source lacks being null.

- GIVEN a thread paused at a gate escalation WHEN the detail is built THEN `pause` holds that gate's unit, kind `escalation`, its reason and its decisions
- GIVEN a thread paused before a unit by an operator's breakpoint, which holds no pending payload, WHEN the detail is built THEN `pause` holds that unit, kind `breakpoint`, reason `breakpoint` and the decisions `proceed` and `stop`
- GIVEN a thread paused inside a sub-workflow's child run ([SWF-B2](subworkflow-unit.spec.md)) WHEN the detail is built THEN `pause.unit` reads `<unit>/<child unit>`

### RDD-B24 The pause block reads as lines

WHEN the detail is built for a paused thread THE engine SHALL give the `pause` block `lines`: one line for each blocker (a text of several lines joined by spaces), numbered from 1 and holding its criterion, place, problem and fix as [HUM-B16](gate-and-human.spec.md) shapes them, then one line with the values of `guard` and one with the name, class and, where they apply, `path_class` and `prefix` of each `tool_access` entry ([HUM-B25](gate-and-human.spec.md)), and no line when the block holds none of them.

- GIVEN a pause whose blockers are a finding with a criterion, a place, a problem and a fix and a finding with a criterion and a problem only WHEN the detail is built THEN `pause.lines` holds two numbered lines, the first with all four parts and the second with its two
- GIVEN a pause on a judgement the guard discarded because a judge called a tool outside its view set WHEN the detail is built THEN `pause.lines` holds one line with the reason, the tool's name and the subagent flag of `guard`
- GIVEN a thread paused at the approval of a step WHEN the detail is built THEN `pause.lines` is empty

### RDD-B25 The commands of an attempt's check

WHEN the detail is built for an attempt whose `check` record lists its commands ([CRR-B6](command-run-reuse.spec.md), [CRR-B7](command-run-reuse.spec.md)) THE engine SHALL give the attempt's `check` the record's `commands`, `command_count` and `command_digest`, so that each command shows its state ([CRR-B5](command-run-reuse.spec.md)).

- GIVEN an attempt whose check asked for two commands, the second answered from an earlier run WHEN the detail is built THEN its `check` holds `commands` with two entries whose states are `run` and `reused`, `command_count` 2 and the record's `command_digest`
- GIVEN an attempt whose check record lists no commands WHEN the detail is built THEN its `check` holds none of the three keys

### RDD-B26 The list a map could not use

WHEN the detail is built for a thread whose newest `run_exit` record has the reason `map` ([EVT-B15](run-events.spec.md)) THE engine SHALL give `run` the key `map_list` holding `publisher`, `value` and `problem` as [STD-B29](stop-document.spec.md) gives them.

- GIVEN a thread stopped at a map whose list unit `a` published no value `v` WHEN the detail is built THEN `run.map_list` holds `publisher` `a`, `value` `v` and `problem` `missing`
- GIVEN a thread stopped at a map whose list unit `a` published `v` as a file that holds no JSON array WHEN the detail is built THEN `run.map_list` holds `a`, `v` and `unusable`
- GIVEN a thread stopped by a spent retry budget WHEN the detail is built THEN `run` has no `map_list` key
### RDD-B27 A unit lists the pauses a decision answered

WHEN the detail is built for a thread in which a decision answered a pause THE engine SHALL give the unit of that pause `answered_pauses[]`, one entry for each such pause in the order they were asked, holding `kind`, `reason`, `item`, `decisions` and, as RDD-B22 gives them for a paused thread, the `blockers`, `tool_access`, `guard` and `questions` that the pause held, each text scrubbed and clipped to 200 characters.

- GIVEN a unit whose gate escalated with two blockers and whose pause a person answered `retry` WHEN the detail is built THEN `answered_pauses` holds one entry with the kind `escalation`, that gate's reason and decisions and the two blockers
- GIVEN a unit whose ask held three questions that a person answered WHEN the detail is built THEN its entry holds the name and text of each of the three questions
- GIVEN a unit that paused twice and whose two pauses were answered, and a unit that never paused WHEN the detail is built THEN the first holds two entries, the earlier pause first, and the second holds an empty list

### RDD-B28 The answer of an answered pause

WHEN an entry of `answered_pauses` is given THE engine SHALL give it `answer` holding `decision`, the word that answered the pause, and `operator_reason`, the word `--reason` gave that decision ([CLI-B24](decision-reasons.spec.md)), each null when the run did not record it.

- GIVEN a pause answered by `resume --decision proceed --reason plan` WHEN the detail is built THEN its entry's `answer` holds `proceed` and `plan`
- GIVEN a pause a person answered `retry` with no `--reason` WHEN the detail is built THEN `answer.decision` is `retry` and `answer.operator_reason` is null
- GIVEN a pause a person answered `stop` WHEN the detail is built THEN `answer.decision` is `stop`

### RDD-B29 A pause whose blockers or questions cannot be read

WHEN the blockers or the questions that a pause held cannot be read THE engine SHALL give them as null in its entry, never as an empty list, and give the rest of the entry as the run log holds it.

- GIVEN an answered pause whose blockers cannot be read WHEN the detail is built THEN its entry's `blockers` is null and its `kind`, `reason`, `decisions` and `answer` are those the run log holds
- GIVEN an answered approval that held no blocker WHEN the detail is built THEN its entry's `blockers` is an empty list

### RDD-B30 An attempt lists the previews its step ran

WHEN the detail is built for an attempt THE engine SHALL give it `self_checks[]`, one entry for each call of the check preview ([CHK-B17](check-contract-and-command-runs.spec.md)) that its step made, in the order the calls ran, holding `result`, `failed` (the criterion ids that call's record names, [LTG-B9](commands-left-to-the-gate.spec.md)), `findings` (the count of its findings for each status) and `duration_s`.

- GIVEN a step that previewed its gate twice, the first call failing the criteria `b` and `a` and the second passing WHEN the detail is built THEN `self_checks` holds two entries, the first with `failed` `b` and `a` and the second with `failed` empty
- GIVEN an attempt whose step made no call of the preview WHEN the detail is built THEN its `self_checks` is empty
- GIVEN a call whose record holds no `failed` WHEN the detail is built THEN its entry's `failed` is null

### RDD-B31 An attempt lists the criteria its gate did not select

WHEN the detail is built for an attempt whose `judgement` record holds `not_selected` ([CSL-B7](criterion-selection.spec.md)) THE engine SHALL give the attempt's `judge` the same `not_selected`, so that a gate whose judge was shown no criterion is read as that and not as a gate that passed every one, and no `not_selected` when the record holds none.

- GIVEN a gate whose every criterion was left out by its conditions WHEN the detail is built THEN the attempt's `judge` holds `total` 0 and `not_selected` with each id and the condition that left it out
- GIVEN a gate whose criteria were all selected WHEN the detail is built THEN the attempt's `judge` has no `not_selected`

### RDD-B14 Health

WHEN `health` is built THE engine SHALL set `alive` from the lock probe ([DUR](durability-and-resume.spec.md)), `silent_s` since the segment's newest run-log record or activity line, `suspect_stall` when alive and the open session's `last_event_age_s` is at least 80 % of its idle limit, `orphaned` when not alive with state `running` in the checkpoint's last view and no `run_exit` for the segment, `waiting_for_person_s` since the open `pause` record, `burn_usd_per_h` as the segment's estimated cost over its wall time, and `cap_eta_min` until the run cost cap at that burn (null without a cap).

- GIVEN a live session silent for 85 % of its idle limit WHEN health is built THEN `suspect_stall` is true

### RDD-B5 Orphan

WHEN the detail is built for a thread whose process was killed without a `run_exit` THE engine SHALL set `health.orphaned` true, leave `pause` absent, and let the status document's resume command apply ([DUR-B2](durability-and-resume.spec.md)).

- GIVEN a killed process with no `run_exit` WHEN the detail is built THEN `orphaned` is true

### RDD-B15 Text, paths and size

WHEN text is put in the document THE engine SHALL scrub it and clip it to 200 characters (evidence and fix lines to 400, from the local evidence file and only in this local document, SEC-B9; the pause block's `blockers` and `lines` are not clipped, RDD-B22, RDD-B24), keep paths local, and cut a document over 1 MB by dropping `events_tail`, then the attempt detail of passed units, saying so in `truncated`; `--unit <name>` returns one unit in full and `--no-live` builds it without live blocks.

- GIVEN a document over 1 MB WHEN built THEN `events_tail` is dropped first and `truncated` says so

### RDD-B16 Errors

WHEN the run log is unreadable or missing, or the thread is unknown THE engine SHALL return `units` empty with `truncated = run_log_unreadable` and exit 0 with the status fields filled, or exit 2 for an unknown thread.

- GIVEN an unknown thread WHEN the detail is asked THEN it exits 2

### RDD-B6 Read-only

WHEN the detail of a live run is built 100 times THE engine SHALL leave the state root's file hashes and sizes as the run itself wrote them, with no wait on the reader in the run's timing records.

- GIVEN a live run WHEN the detail is built 100 times THEN the state root is as the run wrote it

## Acceptance criteria

- RDD-AC1 (RDD-B1, RDD-B2, RDD-B3, RDD-B7, RDD-B8, RDD-B9, RDD-B10, RDD-B11, RDD-B13): A fixture run with a retry, a trip back, a map of three items and a pause reproduces a hand-written expected document
- RDD-AC2 (RDD-B6): Building the detail leaves the state root unchanged, by a hash test, and, for a 5 000-record run log, takes at most a fixed multiple of the time to parse that same log, timed in the same process
- RDD-AC3 (RDD-B15): Every text field is scrubbed, by a canary test, and within its clip length
- RDD-AC4 (RDD-B15): The 1 MB cut drops blocks in the stated order and says so
- RDD-AC5 (RDD-B4, RDD-B5, RDD-B12, RDD-B14, RDD-B16): Fixtures of a live session, a killed process, a live file mid-replace, an unreadable run log and an unknown thread give the stated blocks and exit codes
- RDD-AC6 (RDD-B7): The detail of a fixture thread whose loop child has ended holds `loop` with the counts and at most three observations and no note text, and `loop` is `null` for a thread with no loop child
- RDD-AC9 (RDD-B19, RDD-B10): The detail of a fixture contest of three slots that ran at once, with their records written interleaved and one slot failing its check, shows one entry per slot named by the slot, each holding its own check result, sessions and cost, the slots that passed their check also a verdict and keys, the failed slot a null verdict and null keys, and in a second fixture a slot the attempt's cost cap kept from starting shown with `skipped` true
- RDD-AC10 (RDD-B20): In the detail of that fixture `winner` is true on the slot the pick kept and false on the others, `winner` is null on every slot of a contest still running and of one whose every check failed, and each attempt of a contest under `retry_scope: all` carries a winner of its own
- RDD-AC11 (RDD-B21): The detail of a fixture thread paused for a usage limit holds `usage_limit_resets_at` in its `pause` block equal to the reported reset, null when none was reported, and the `pause` block of a thread paused at an approval holds no such key
- RDD-AC12 (RDD-B22): The detail of a fixture thread paused by a check FAIL marked environmental with two failing findings holds in `pause` the reason `environmental`, the two `blockers` and `blockers_left_out` 0, and the `pause` blocks of fixture threads paused for a refused read, on a discarded judgement, by a repeated check failure, at a contest unit, at an ask, at one item of a map and at an offered escalation each hold their own `tool_access`, `guard`, `repeated`, `winner`, `questions`, `item` and `escalation`
- RDD-AC13 (RDD-B23): The detail of a fixture thread paused at any gate escalation that holds blockers, by any check FAIL marked environmental, at an approval, at an input pause, at one item of a concurrent map, inside a sub-workflow's child run and before a unit by an operator's breakpoint holds a `pause` that is not null with `unit`, `kind`, `reason` and `decisions` set, and the detail of a fixture thread whose checkpoint holds no pending payload gives them from the pause the checkpoint's state records for the unit, or when it records none from the thread's latest `pause` record
- RDD-AC14 (RDD-B24): The detail of a fixture thread paused with two failing findings, the first with a criterion, a place, a problem and a fix and the second with a criterion and a problem only, holds in `pause.lines` two numbered lines, the first with all four parts and the second with its two; that of a thread paused on a judgement the guard discarded holds one line with the values of its `guard`; that of a thread paused for a refused read holds one line with the entry's name, class and `path_class`; and that of a thread paused at an approval holds `lines` empty
- RDD-AC15 (RDD-B25): The detail of a thread a real run ran with a check that ran one command and answered another from an earlier run holds in the attempt's `check` two `commands` entries with the states `run` and `reused`, `command_count` 2 and the digest of the log record, and that of a fixture attempt whose check record lists no commands holds none of the three keys
- RDD-AC16 (RDD-B26): The detail of a thread a real run stopped because its map's list unit published no value, and of one stopped because that unit published a file that holds no JSON array, holds `run.map_list` with the unit, the value and the problem `missing` in the first and `unusable` in the second, and the detail of a thread stopped by a spent retry budget holds no `run.map_list`
- RDD-AC17 (RDD-B9): The detail of a thread a real run of a fixture workflow with a gated unit wrote, whose check ran, gives each attempt a `check.duration_s` that is a number of seconds equal to the `duration_s` of that attempt's `check` record, and gives null for an attempt whose check record holds none
- RDD-AC18 (RDD-B27, RDD-B28): The detail of a thread a real run paused at a gate with two blockers, answered `retry` with `--reason plan` and then let run on, gives that unit one `answered_pauses` entry with the kind, reason, decisions and two blockers of the pause and the `answer` `retry` and `plan`; that of a thread a real run paused at an ask of three questions and answered gives their names and texts; a unit whose two pauses were answered gives two entries in the order asked; and a unit that never paused gives an empty list
- RDD-AC19 (RDD-B27): A canary token planted in a blocker and in a question of an answered pause is in no part of the detail, and a text of 500 characters in either is cut to 200 characters ending in `…`
- RDD-AC20 (RDD-B28, RDD-B29): The detail of a fixture thread whose answered pause's blockers and questions cannot be read gives them as null and the rest of the entry as the run log holds it, a fixture approval that held no blocker gives an empty `blockers`, and a pause answered with no `--reason` gives `answer.operator_reason` null
- RDD-AC21 (RDD-B30): The detail of a thread a real run of a fixture step with `self_check: true` wrote, whose step called the preview twice with the first call failing the criteria `b` and `a`, gives the attempt two `self_checks` entries with those `failed` ids, the counts of findings and a `duration_s` each, an attempt with no call an empty list, and a fixture call whose record holds no `failed` a null `failed`
- RDD-AC22 (RDD-B31): The detail of a thread a real run of a fixture gate whose only criterion applies on a switch arm the run did not take, run through `start` with a scripted judge that grades nothing, gives the attempt a `judge` with `total` 0 and `not_selected` holding that criterion and its condition, and the detail of a run whose criteria were all selected has none
