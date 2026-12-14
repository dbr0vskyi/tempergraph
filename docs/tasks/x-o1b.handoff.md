# Hand-off: x-o1b

## Problem

The stop document that `tempergraph why` prints still lacks facts an operator reads from the operator script `why.sh`: the budgets used, the cost by unit, the engine, the place of the run log, the last records and the command that reads on, the gate verdict and repeat cause, the earlier attempts of the unit and the last answered pause. It also lists a criterion graded `N/A` as unmet, gives no command for the output of a gate with no step, may name another check's output for a pause inside a sub-workflow's child, takes the unit of a stopped thread from the newest record instead of the recorded stop, and ends in a traceback on an unreadable checkpoint. Discovery wrote the missing behaviours as rules of the stop document. The stop spec was near its 30 KB budget, so it was split by capability into four specs.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/stop-document-run-facts.spec.md` (SDR-B1 to SDR-B7, SDR-AC1 to SDR-AC4): budgets used, cost by unit, sessions, engine, segment and newest record, last records, the `events` command; the new keys are named in STD-B1 of `plugins/tempergraph/docs/specs/stop-document.spec.md`
- G2: `plugins/tempergraph/docs/specs/stop-document-attempt-history.spec.md` (SDH-B1 to SDH-B3, SDH-AC1, SDH-AC2): the gate verdict with its route target, the repeat cause, the two attempts before the newest
- G3: `plugins/tempergraph/docs/specs/stop-document-run-facts.spec.md` (SDR-B8, SDR-AC5): the last answered pause, read from existing records. It is not in `stop-document.spec.md`, the owner the note names, because that spec had too little room left under its 30 KB budget
- G4: `plugins/tempergraph/docs/specs/stop-document.spec.md` (STD-B15, STD-AC7): `N/A` leaves `unmet` and is counted in `attempt.judge.not_applicable`
- G5: `plugins/tempergraph/docs/specs/stop-document.spec.md` (STD-B23, STD-AC15): a gate with no step whose check ran a command gives the command that prints its full output
- G6: `plugins/tempergraph/docs/specs/stop-document.spec.md` (STD-B14 pointer clause, new STD-B27, new STD-AC19): the output command names one check's output, and says `not recorded` when another unit of the same name shares the output folder
- G7: `plugins/tempergraph/docs/specs/stop-document.spec.md` (STD-B7 scenario, STD-AC4): the rule "the unit the stop recorded" is unchanged; a scenario and a criterion now cover a parallel unit that wrote a later record. No new behaviour: the code departs from the spec (`plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` lines 245-249)
- G8: `plugins/tempergraph/docs/specs/stop-document.spec.md` (STD-B26, STD-AC18): `why` on an unreadable checkpoint prints one `unreadable` line with the error name, no traceback, exit 0
- G9: `plugins/tempergraph/docs/specs/stop-document-bound.spec.md` (STD-B21, STD-B22, STD-AC11 to STD-AC13): moved from the stop spec with their ids, the four new lists named in STD-B21 after the six old ones

## Uncertainties closed

- U1: Answered: the stop is in the checkpoint, not the run log. Every stop route writes `run.stopped` = `{reason, unit, detail}` (`plugins/tempergraph/engine/src/tempergraph/run/gate.py` lines 409, 415, 421, 424, 427, 442, 495, 654, 760); `resume` reads `run.stopped.unit` and falls back to the last of `run.path.units` (`plugins/tempergraph/engine/src/tempergraph/run/runner.py` lines 1290-1291, 1591-1593); `why` takes `last_unit` of the folded log, the unit of the last record that names one (`plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` lines 245-249; `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` lines 177-184). `assemble` already receives the snapshot (`stop_document.py` line 266), so no record is needed and A1 holds for criterion 4. STD-B7 already says "the unit the stop recorded"
- U2: Answered: a child's check output is kept in the parent thread's own `checks/` folder under the child's bare unit name; the reading session's finding that it sits under the child workflow's name is not right. `applied` gives the child's spec the parent's name (`plugins/tempergraph/engine/src/tempergraph/run/subrun.py` lines 109-117), `build` keeps the task id (lines 144-149), and the check's `out_dir` is `runs/<spec.name>/<task_id>/checks/<unit>[.<item>]/<attempt>` (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 1964-1965). So `logs --kind check --session <child unit>.<attempt>` prints it (`plugins/tempergraph/engine/src/tempergraph/store/logs.py` lines 130-135) and the lookup in `stop_document.py` line 212 reads the right folder. Nothing in the folder names the child, so a parent's unit of the same name shares it: STD-B27 gives the command only when no other unit of that name ran a check, and otherwise says `not recorded`
- U3: Answered: for the new keys, CON-B15 (`plugins/tempergraph/docs/specs/contracts.spec.md` line 142) bumps the version for renaming, removing or reinterpreting a key, and CON-B1 (line 135) makes a reader ignore an unknown key; adding keys does neither, so STD-B1 keeps `schema_version` 1 (`plugins/tempergraph/engine/src/tempergraph/constants.py` line 40) and names the new keys. Assumed: leaving `N/A` out of `unmet` narrows the list to criteria that failed and is not a reinterpretation. If wrong: `SCHEMA["stop"]` becomes 2 and STD-B1 and STD-AC1 say `schema_version` 2
- U4: Assumed: `why` exits 0 and prints one `unreadable` line with the error's class name, as `status` marks the row (`plugins/tempergraph/engine/src/tempergraph/durability/status.py` lines 279-286) and ends 0 (`plugins/tempergraph/engine/src/tempergraph/cli/main.py` lines 964-979). Every document `why` can print ends 0 (STD-B1, STD-B2), and the other codes of CON-B13 name other outcomes (1 an internal error, 2 a refusal with nothing created). Today the read error reaches the catch-all and ends 1 with `internal error` (`cli/main.py` lines 1492-1495). If wrong: the number in STD-B26 and STD-AC18 changes and `cmd_why` returns it
- U5: Assumed: the task's proposed 4 costliest units, 6 last records and 2 earlier attempts (SDR-B2, SDR-B6, SDH-B3). The four new lists follow the six old ones in STD-B21, in the order `budgets`, `earlier`, `units`, `events`, so that among lists of equal size the last records are cut first. The `units` and `earlier` items beyond the shown ones are counted in `left_out`; `events` is the last six by definition and is counted only when the size bound cuts it, newest records last to go (the list is newest first). If wrong: the numbers and the order change in those behaviours and STD-B21
- U6: Answered: "where it routed" is the attempt's route target in the detail document (`plugins/tempergraph/docs/specs/run-detail-document.spec.md` lines 49, 66-68; `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` lines 326-343), so SDH-B1 links RDD-B9. Assumed: "counted apart" is a count `attempt.judge.not_applicable`; `met` and `total` keep their values (`detail.py` lines 316-321: `met` counts MET only, `total` counts every graded criterion). If wrong: the name or place of the count changes in STD-B15 and STD-AC7
- U7: Answered: the run log keeps the history and `assemble` already walks it. A `pause` record carries unit, item, kind and reason (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 2457-2469, 2500-2502; `plugins/tempergraph/engine/src/tempergraph/run/runner.py` lines 772-774); a `human` record carries the unit and the decision (`nodes.py` line 2490); `stop_document.py` lines 281-286 drop the open pause at a `human` record. So the last answered pause is the newest `pause` record of the unit before a `human` record of that unit, and no record changes (A1 holds). A log that is missing or cannot be read leaves it not recorded (`stop_document.py` lines 454-458; STD-B19)

## Changed documents

- `plugins/tempergraph/docs/specs/stop-document.spec.md`: edited. STD-B1 names the new keys; STD-B7 gains a scenario; STD-B14 gains a pointer to STD-B27; STD-B15 and STD-B23 are reworded; STD-B26 and STD-B27 are new; STD-B21, STD-B22 and STD-AC11 to STD-AC13 moved out; STD-AC1, STD-AC4, STD-AC7 and STD-AC15 reworded; STD-AC18 and STD-AC19 new; three `Does not own` rows added and the `Depends on` rows of the moved criteria removed
- `plugins/tempergraph/docs/specs/stop-document-bound.spec.md`: new, split from the stop spec; STD-B21 and STD-B22 with four list names added and one scenario, STD-AC12 and STD-AC13 reworded for the new lists
- `plugins/tempergraph/docs/specs/stop-document-run-facts.spec.md`: new (SDR-B1 to SDR-B8, SDR-AC1 to SDR-AC5)
- `plugins/tempergraph/docs/specs/stop-document-attempt-history.spec.md`: new (SDH-B1 to SDH-B3, SDH-AC1, SDH-AC2)
- `plugins/tempergraph/docs/specs/README.md`: three lines, one for each new spec

Collateral edits: none beyond the moves and the `Depends on` rows that followed them.

## Decisions

- The triage note lists no owner decision, so none was answered or taken on a default.
- The run's conversation setting and the owner's answers were not given to this step (the prompt carried an unresolved placeholder for each), so it ran as an unattended step: no question was asked, and each question the files could not answer is closed as `Assumed` above and listed under Open questions.
- No decision record is written: no accepted record is contradicted, and the choices are rules of the capability. The task's rule to stop and ask when a criterion conflicts with an accepted decision record was checked: `plugins/tempergraph/docs/adr/observers-read-files-not-sockets.adr.md` keeps read verbs over files, which every new fact does, and `plugins/tempergraph/docs/adr/exit-codes-as-caller-contract.adr.md` fixes the codes of CON-B13, which STD-B26 does not change.
- Taken by discovery, as the task allows: the numbers 4, 6 and 2 (the task's proposal), the key names `budgets`, `units`, `run`, `events`, `events_command`, `last_pause`, `attempt.gate`, `attempt.repeat_cause`, `attempt.earlier` and `attempt.judge.not_applicable`, lists that run newest or largest first so that the cut of STD-B22 takes the end, and a split of the stop spec into four specs (the stop spec had too little room under its 30 KB budget; the rules that moved are the two the new lists change).
- Not in `budgets`: the run cost cap. The detail document keeps it beside the counters (RDD-B7); the stop document keeps the cost and the exit reason `cost_cap`.
- The last answered pause is shown for a thread that is not paused only, as criterion 2 says.

## Inferred behaviours

- SDR-B1: the counters listed are those with a used count above 0, in the order of the workflow's units: read in `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (lines 685-697) and `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 2472-2485, the `budget` record with its cause)
- SDR-B2: units that ran a session, ties in the order of the workflow: `detail.py` (lines 405-428, 503-540)
- SDR-B3: the session count of the cost figures: `plugins/tempergraph/engine/src/tempergraph/run/log.py` (lines 56-95, `CostTotals.sessions` in the row's `cost.counters`)
- SDR-B4, SDR-B5: the engine of the status row and the newest segment and record of the log: `plugins/tempergraph/engine/src/tempergraph/durability/status.py` (lines 232-236) and `detail.py` (lines 544-545)
- SDR-B6, SDR-B7: the kinds of the last records are the detail document's (`plugins/tempergraph/engine/src/tempergraph/run/events.py` lines 22, 171-172); the order newest first and `--since` one less than the oldest listed record are discovery's design from "records from shortly before the stop"; `events --since` prints records after a sequence number (`plugins/tempergraph/engine/src/tempergraph/cli/main.py` line 187; `events.py` lines 52-55)
- SDR-B8: the pairing of an answer with the newest earlier pause of its unit: `nodes.py` (lines 2457-2502); no spec states it
- SDH-B2, SDH-B3: the repeat cause is the detail document's (`detail.py` lines 335-343); the attempts of one visit and item as STD-B13 takes them (`stop_document.py` lines 139-154)
- STD-B15: the status vocabulary and the counts: `detail.py` (lines 316-321) and JDG-B13 (`plugins/tempergraph/docs/specs/judge-and-verdict.spec.md` line 98: an `N/A` without a reason is already UNMET, so a recorded `N/A` is one that applies to nothing)
- STD-B23: the command of a gate with no step: `nodes.py` (lines 1956, 1964-1965: the folder is `checks/<unit>/<attempt>` and the attempt reads 1 when the unit has none)
- STD-B26: `status.py` (lines 279-286) and `cli/main.py` (lines 1484-1495, 964-979)
- STD-B27: the shared folder: `nodes.py` (lines 1964-1965) and `plugins/tempergraph/engine/src/tempergraph/run/subrun.py` (lines 109-117, 144-149)

## Open questions

- Which exit code does `why` end with on an unreadable checkpoint (U4)? Options: a) 0, as every document `why` prints (as written); b) 1, the internal-error code, with the same line on stderr; c) 2, a refusal with nothing created. Until answered: a

## Left to the plan

- U8 (Detail): the form of the command for a gate with no step. The check's folder is `checks/<unit>/1` (`run/nodes.py` lines 1956, 1965), so `--session <unit>.1` or `--session <unit>` (which prints every attempt's files of the unit, `store/logs.py` lines 130-135) can print it; the plan confirms on a real run which form prints that check's output and how the builder learns that the check ran a command: the `check` record holds no output path or command count (`nodes.py` lines 1229, 1719), so the folder test of `stop_document.py` lines 212-213 is the model
- The output folder of a map item's attempt is `checks/<unit>.<item>/<attempt>` (`nodes.py` line 1965) but `logs --session <unit>.<attempt>` reads `checks/<unit>/<attempt>` (`store/logs.py` lines 133-134), so STD-B14 gives no command for a map item's attempt today. No criterion asks; a candidate issue
- Detecting the shared folder of STD-B27: `check` records carry `unit` and `child` but a plain unit's `attempt` is null (`nodes.py` lines 1229, 1719), so the name comparison is by unit across the check records of other scopes, a child of a child included (`path` is `<unit>/<unit>`, `subrun.py` line 88)
- STD-B7 for a stopped thread: the recorded unit with the fallback `resume` uses; the item stays none, as the stop record names none; a child's stop is copied under `run.children`, not `run.stopped` (`subrun.py` lines 222-229)
- STD-B26: where `build` catches the read error (the status row and the snapshot); only the class name goes out, never the message, which may hold a path; a state `none` still exits 2; an error after both reads succeeded is a defect and stays exit 1
- A gate with no attempt (STD-B23) gives no `attempt.gate`, `repeat_cause` or `earlier`; the plan states their null or empty shape
- A contest's slot entries (STD-B13, RDD-B19, RDD-B20): which entries count as the attempts before the newest in `attempt.earlier`
- `last_pause` for several items of a map paused at one unit: the `human` record names no item (`nodes.py` line 2490), so the pairing takes the newest earlier pause of the unit; whether a child's `pause` records (they carry `child`) count is the plan's
- The session count is `cost.counters.sessions` of the row, a field DUR-B11 does not list; a row written before it existed gives not recorded
- The detail document lists a loop counter twice when a `budget` record exists: `<unit>.loops.<target>` from the checkpoint and `<unit>.loops:<target>` from the record (`detail.py` lines 358-360, 693-695); the stop document names each counter once and the plan fixes the name form
- Size: the new fixed lines cannot be cut, and `fit` (`stop_document.py` lines 432-447) needs the four lists in `LISTS`, `_holder` and `_item`; the plan checks the worst case of every stop kind (STD-AC11, STD-AC12) with the new facts
- Text layout is the plan's. It must hold the words the scenarios name: `not recorded`, `none recorded`, `no gate verdict recorded`, `output: not recorded` and `last answered pause: none recorded`
- Tests: each new test carries the id of its criterion; a real-run test for each of criteria 1 to 4, built on `paused_run`, `stopped_run` and `paused_on_retries` of `tests/test_why_verb.py` and on `tests/test_subworkflow_pause.py` for a child's pause; `tests/test_stop_document.py` lines 357-382 pin `output` null for a gate with no step and need a case with a command
- A3 of the note: `why.sh` is not in this repository (a search found no such file), so nothing is deleted here; the operator removes it at merge
- The empty and first-use states are covered by scenarios (a thread with no counter charged, no run log, no answered pause). A repeated or concurrent `why` changes nothing (STD-B3); the document is not stored, so an upgrade has nothing to migrate

## Reach

- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 1937-1968, 2427-2507): the check's `out_dir`, and the writers of the `gate`, `pause`, `human` and `budget` records the new facts read
- `plugins/tempergraph/engine/src/tempergraph/run/subrun.py` (lines 109-149): a child's spec takes the parent's name and keeps the task id, which decides where its check output lands
- `plugins/tempergraph/engine/src/tempergraph/store/logs.py` (lines 121-135): what `logs --kind check --session` prints; the command of STD-B14, STD-B23 and STD-B27 runs it
- `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 409-443, 495, 654, 760): where `run.stopped` is written
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 1290-1294, 1591-1593): how `resume` reads the recorded stop and its fallback
- `plugins/tempergraph/engine/src/tempergraph/durability/status.py` (lines 36-37, 162-241, 279-286): the row fields the new facts read, and the `unreadable` row
- `plugins/tempergraph/engine/src/tempergraph/durability/checkpoint.py` (lines 87-135): `Snapshot` and the states a thread can be in
- `plugins/tempergraph/engine/src/tempergraph/run/log.py` (lines 56-103, 281-297): the cost totals with their session count, and `last_seq`
- `plugins/tempergraph/engine/src/tempergraph/run/events.py` (lines 22, 52-55, 120-172): the narrated kinds, `records` and `tail`
- `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py` (lines 20-21): the help text of `logs --session`, which already names `<unit>[.<attempt>]`
- `plugins/tempergraph/engine/src/tempergraph/constants.py` (lines 32-40): `SCHEMA["stop"]` stays 1

## Reading list

- `plugins/tempergraph/docs/specs/stop-document.spec.md` (STD-B1, STD-B7, STD-B14, STD-B15, STD-B23, STD-B26, STD-B27, STD-AC1, STD-AC4, STD-AC7, STD-AC15, STD-AC18, STD-AC19): the behaviours the plan changes in place
- `plugins/tempergraph/docs/specs/stop-document-bound.spec.md` (STD-B21, STD-B22, STD-AC11 to STD-AC13): the bound and the left-out counts for the four new lists
- `plugins/tempergraph/docs/specs/stop-document-run-facts.spec.md` (SDR-B1 to SDR-B8, SDR-AC1 to SDR-AC5): the run facts the plan builds
- `plugins/tempergraph/docs/specs/stop-document-attempt-history.spec.md` (SDH-B1 to SDH-B3, SDH-AC1, SDH-AC2): the gate verdict, repeat cause and earlier attempts
- `plugins/tempergraph/docs/specs/run-detail-document.spec.md` (RDD-B2, RDD-B3, RDD-B7, RDD-B9, RDD-B10, RDD-B16): the terms the new facts reuse and the detail document's own error rule
- `plugins/tempergraph/docs/specs/local-observability-store.spec.md` (LOS-B8, LOS-B14): the check output layout and the logs verb
- `plugins/tempergraph/docs/specs/durability-and-resume.spec.md` (DUR-B11): the status row and its `unreadable` mark
- `plugins/tempergraph/docs/specs/subworkflow-unit.spec.md` (SWF-B2, SWF-B8): a child's pause and records
- `plugins/tempergraph/docs/specs/contracts.spec.md` (CON-B1, CON-B13, CON-B15): tolerant read, exit codes, schema versions
- `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` (lines 82-306, 309-459): the builder, the two forms and the cut the plan extends
- `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (lines 116-210, 305-362, 405-428, 480-570, 685-697): the fold, the placement of records, the unit cost, the run block and the budgets the builder reads beside
- `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (lines 185-191, 926-979, 1108-1118, 1484-1495): the `events` parser, `status`, `cmd_why` and the exit mapping
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 1937-1968, 2427-2507): the check folder and the records read
- `plugins/tempergraph/engine/src/tempergraph/run/subrun.py` (lines 109-149): the child's context
- `plugins/tempergraph/engine/src/tempergraph/store/logs.py` (lines 121-135): the `--session` forms the logs verb accepts
- `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 409-443, 654, 760): the recorded stop
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 1290-1294, 1591-1593): the other reader of the recorded stop
- `plugins/tempergraph/engine/src/tempergraph/durability/status.py` (lines 36-37, 162-241, 279-286): the row, the engine field and the unreadable row
- `plugins/tempergraph/engine/src/tempergraph/run/log.py` (lines 56-103): the session count of the cost totals
- `plugins/tempergraph/engine/src/tempergraph/run/events.py` (lines 22, 120-172): the narrated kinds and lines
- `plugins/tempergraph/engine/tests/test_stop_document.py` (lines 70-125, 259-300, 357-382): the fixtures and the tests that pin `output` null for a gate with no step
- `plugins/tempergraph/engine/tests/test_why_verb.py` (lines 1-60, 85-125): how a verb test runs `why` over a real run, with the hash check of the read-only criterion
- `plugins/tempergraph/engine/tests/test_reports.py` (line 23): `paused_run`, a real paused thread
- `plugins/tempergraph/engine/tests/test_stop_at_pause.py` (lines 45-60): `paused_on_retries` and `stop`, a real thread with a spent retry budget
- `plugins/tempergraph/engine/tests/test_stop_resume.py` (line 54): `stopped_run`, a real stopped thread
- `plugins/tempergraph/engine/tests/test_subworkflow_pause.py` (lines 25-40): `paused` and `answer`, a real pause inside a child, for STD-AC19
- `plugins/tempergraph/engine/tests/test_spec_budget.py` (whole file): the byte and line budget the four specs meet
- `plugins/tempergraph/engine/tests/test_read_only_contract.py` (lines 21-50): the list of owner criteria of the read-only contract
- `plugins/tempergraph/engine/tests/test_contract_tables.py` (lines 44-82): the drift tests that tie verb words and options to the specs
