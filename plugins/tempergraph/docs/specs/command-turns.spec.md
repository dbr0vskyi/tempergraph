# Command turns

## Purpose

Runs on one machine slow each other down, and a long verification command that is slowed past its time limit is killed for it. This spec owns the machine's turn: one turn in the home folder, shared by every run that uses it and held by one run at a time, which a gate's check, a run alone and a script take before they start a long command, share with the other commands of their run and give up when the last of them ends or the run is gone. It owns which commands are long (what a repository declares, the thread's records of a command and the run setting for their share), the wait for the turn (what the run records of it, why it counts against no limit, the run setting that bounds it), the preview's refusal to wait and the pause with reason `machine_busy` that a spent wait causes. A command that is not long never waits, and no command waits while no other run holds the turn. Operators who run several runs on one machine, the repositories that declare their long commands, the people who answer such pauses and the verbs that show a run's state depend on it. The reasons for the design are in [ADR `the-turn-goes-to-the-longest-waiter-and-a-wait-ends-when-it-stalls`](../adr/the-turn-goes-to-the-longest-waiter-and-a-wait-ends-when-it-stalls.adr.md).

## Depends on

- `budgets-and-failures.spec.md`: the counters and tries that a pause for a spent wait leaves as they stand (BUD-B8)
- `check-contract-and-command-runs.spec.md`: the repository's command declaration (CHK-B11); a command's limit and a run that did not start (CHK-B12); a worker ended at its limit (CHK-B15); the check's limit (CHK-B16); the check preview (CHK-B17)
- `command-limit-from-recorded-durations.spec.md`: the seconds a share is read against (CLRD-B9)
- `commands-left-to-the-gate.spec.md`: a command the preview leaves to the gate (LTG-B1, LTG-B3)
- `gate-and-human.spec.md`: decisions (HUM-B12); the entries of a pause's blockers (HUM-B21)
- `killed-commands.spec.md`: the pause and the check record of a kill (KIL-B4, KIL-B5); the same command (KIL-B7); a run alone and what answers a check's call (KIL-B9, KIL-B10); its counter (KIL-B14); the row that every finished command leaves (KIL-B22)
- `run-events.spec.md`: the record envelope (EVT-B8); the `check` record (EVT-B12)
- `run-settings-and-overrides.spec.md`: layers (RST-B22); refusals before spend (RST-B32)
- `script-units-and-hybrid-steps.spec.md`: what a script is (SCR-B5)
- `workspace-and-concurrency.spec.md`: the run lock (WSP-B9)

## Does not own

- When a command is heavy and a preview leaves it to the gate for its records: `commands-left-to-the-gate.spec.md`
- What a script does when its command's wait is spent: `script-units-and-hybrid-steps.spec.md`
- A command's limit, how it starts, how it is resolved against the repository's `commands` and what a check returns: `check-contract-and-command-runs.spec.md`
- A command killed at its limit, its row, its pause and `retry` that runs it alone: `killed-commands.spec.md`
- What `status` and `wait` print of a wait: `durability-and-resume.spec.md`
- What `why` prints of a wait: `stop-document.spec.md`
- The order of waiting runs, their places and the keys of a wait's record that tell them: `command-turn-queue.spec.md`
- What `proceed`, `back:<unit>` and `stop` do at an escalation: `gate-and-human.spec.md`

## Behaviours

### TRN-B1 A long command starts only in the machine's turn

WHEN a gate's check, a run alone ([KIL-B9](killed-commands.spec.md)) or a script ([SCR-B5](script-units-and-hybrid-steps.spec.md)) is about to start a long command (TRN-B25) THE engine SHALL start it only while its run holds the machine's turn, the one turn that every run using the same home folder shares and that one run holds at a time.

- GIVEN two runs of one repository that each ask for a long command in the same second, one in a gate's check and one in a script, WHEN both are asked for THEN the second command starts only after the first has ended
- GIVEN one run in each of two repositories on a machine WHEN each asks for a long command in the same second THEN one command starts only after the other has ended
- GIVEN a long command of the only run on the machine WHEN it is asked for THEN it starts without a wait

### TRN-B18 The commands of one run share its turn

WHEN a command that is about to take the machine's turn finds it held only by other commands of its own run (the run that holds its thread's run lock, [WSP-B9](workspace-and-concurrency.spec.md)), such as those of the items of a map or the slots of a contest, THE engine SHALL start it without a wait, so that a command waits only for a command of another run.

- GIVEN a run whose long command holds the turn and no other run on the machine WHEN a second item of that run asks for a long command THEN it starts without a wait and the run log holds no `turn_wait` record for it
- GIVEN two items of one run that each run a long command WHEN a long command of another run asks for the turn THEN that command waits

### TRN-B2 A command that is not long never waits

WHEN a command that is not long (TRN-B25) is about to start in a gate's check, a run alone, a script or the check preview THE engine SHALL start it without a wait, whichever run holds the turn.

- GIVEN a command whose longest recorded run is within the share of the seconds it can be given and another run's long command holding the turn WHEN it is asked for THEN it starts without a wait
- GIVEN a command with no recorded run and no declaration and another run's long command holding the turn WHEN a gate's check or a script asks for it THEN it starts without a wait, the run log holds no `turn_wait` record for it and the run does not pause
- GIVEN the same command declared long by the repository and another run's long command holding the turn WHEN a gate's check asks for it THEN it waits (TRN-B1)

### TRN-B25 A command is long when its repository declares it long or its records show it long

WHEN a command is about to start THE engine SHALL call it long when the repository declares it long (TRN-B27) or when the thread's `command_runs.jsonl` holds a run of the same command (KIL-B7), in the workspace or at the base, that was killed at its limit or that ran for more than `command_turn_short_share` times the seconds it can be given (CHK-B12, CLRD-B9), and call it not long in every other case, one with no recorded run and no declaration included.

- GIVEN a share of 0.25 and 100 s that the command can be given, its own limit or the seconds left of the check's limit, the smaller, WHEN its recorded runs took 20 s and 10 s THEN it is not long, and when they took 60 s and then 20 s it is long, the longest deciding
- GIVEN the same share and a recorded run killed at its limit WHEN the command is about to start THEN it is long
- GIVEN a command with no run in the thread's records and no declaration WHEN it is about to start THEN it is not long

### TRN-B26 The share above which a recorded run makes a command long is a run setting

WHEN the settings catalog is read THE engine SHALL hold at scope `run` the key `command_turn_short_share`, a number above 0 and at most 1, default 0.25, which a settings file or a profile sets and the flag layer overrides like every run key ([RST-B22](run-settings-and-overrides.spec.md)).

- GIVEN no layer sets `run.command_turn_short_share` WHEN a run starts THEN its value is 0.25
- GIVEN `--set run.command_turn_short_share=0` WHEN it is validated THEN it is refused `setting_value` before any spend ([RST-B32](run-settings-and-overrides.spec.md)), and `--set run.command_turn_short_share=1` is accepted
- GIVEN `run.command_turn_short_share` of 0.1 and a free turn WHEN a preview asks for a command whose latest recorded run took 50 s of the 100 s it can be given THEN it starts, as `self_check_defer_share` alone decides what a preview leaves ([LTG-B3](commands-left-to-the-gate.spec.md))

### TRN-B27 A repository declares the commands that are long

WHEN a command is about to start and its words, after any leading `cd <folder> &&`, begin with a prefix that `tempergraph.commands.json` at the root of the workspace lists under `long_commands` ([CHK-B11](check-contract-and-command-runs.spec.md)) THE engine SHALL call it long (TRN-B25), whichever way the command was allowed and whatever its records say.

- GIVEN a file whose `commands` list `make test` and `make lint` and whose `long_commands` list `make test` WHEN `make test unit` is about to start with no recorded run THEN it is long, and `make lint` and `make testing` are not
- GIVEN that declaration and a recorded run of `make test unit` that took 1 s of the 100 s it can be given WHEN it is about to start THEN it is long
- GIVEN a file that lists the prefix under `long_commands` WHEN the file is replaced by text that is not JSON, by one with a `schema_version` other than 1 or by one without the prefix, before the next start of a command with no recorded run THEN that command is not long

WHEN `run --check` returns `ok` and `tempergraph.commands.json` exists in the workspace THE engine SHALL add one `long_commands_unused` entry to `warnings` for a file that cannot be read, is not JSON or an object, has another `schema_version`, has a misspelled `long` key, has a `long_commands` that is not a list, or drops entries (not plain words, or past the 50th); it gives counts and the first dropped entry's position, never its text.

- GIVEN the key `long_command` WHEN `run --check` returns `ok` THEN one entry names it
- GIVEN a `long_commands` whose second and fourth entries are not plain words THEN the entry says 2 were dropped, the first at position 2, with neither's text
- GIVEN no file, or all entries plain words THEN `warnings` holds none

### TRN-B3 The turn is freed when its last command ends

WHEN the last command that holds the turn ends in any way THE engine SHALL free the turn, so that the command of a run that waits starts within 5 seconds of that end.

- GIVEN a long command that finishes and another run that waits for the turn WHEN it finishes THEN the waiting run's command starts within 5 seconds
- GIVEN a long command killed at its limit and another run that waits for the turn WHEN it is killed THEN the waiting run's command starts within 5 seconds
- GIVEN two long commands of one run that share the turn and another run that waits for it WHEN the first of the two ends while the other runs THEN the waiting run's command does not start before the other has ended

### TRN-B4 A holder that is gone frees the turn

WHEN the run that holds the turn is gone, because it ended, was stopped or lost its runner and so does not hold its run lock ([WSP-B9](workspace-and-concurrency.spec.md)), THE engine SHALL let a run that waits take the turn within 5 seconds, whether or not a process of the holder's command still runs.

- GIVEN a run whose runner was killed while its command held the turn and another run that waits WHEN the kill ends the runner THEN the waiting run's command starts within 5 seconds
- GIVEN a run that ended with its run lock released while its command still ran as a process of its own WHEN another run waits for the turn THEN its command starts within 5 seconds
- GIVEN a run that is alive and holds the turn WHEN another run has waited 30 seconds THEN it still waits

### TRN-B5 A wait counts against no limit

WHEN a command has waited for the turn THE engine SHALL count none of the seconds it waited against its own limit ([CHK-B12](check-contract-and-command-runs.spec.md)) or the check's limit ([CHK-B16](check-contract-and-command-runs.spec.md)), so that it is given the seconds it would be given had it started when it was asked for.

- GIVEN a check limit of 100 s, 30 s of it used before a command is asked for and a command that waits 60 s for its turn WHEN it starts THEN it can be given 70 s
- GIVEN a command with a limit of 100 s that waited 60 s WHEN it runs for 90 s THEN it finishes and is not killed, and its `duration_s` holds the 90 s and not the 60 s of the wait
- GIVEN a check limit of 5 s and a command that waits 8 s and then runs 3 s WHEN the check runs THEN it returns that command's finished run and no check worker is ended at its limit ([CHK-B15](check-contract-and-command-runs.spec.md))

### TRN-B6 The bound of a wait is a run setting

WHEN the settings catalog is read THE engine SHALL hold at scope `run` the key `command_turn_wait_s`, a whole number of seconds from 1 to 86,400, default 3,600, which a settings file or a profile sets and the flag layer overrides like every run key ([RST-B22](run-settings-and-overrides.spec.md)).

- GIVEN no layer sets `run.command_turn_wait_s` WHEN a run starts THEN its value is 3,600
- GIVEN `--set run.command_turn_wait_s=0` WHEN it is validated THEN it is refused `setting_value` before any spend ([RST-B32](run-settings-and-overrides.spec.md)), and `--set run.command_turn_wait_s=86400` is accepted

### TRN-B7 A wait ends at its bound

WHEN a command has waited for the turn for `command_turn_wait_s` seconds in which the turn passed to no other run, counted from its ask, or from the last time the turn passed to another run if that was later, THE engine SHALL stop waiting, start no process for the command and return its run as not started ([CHK-B12](check-contract-and-command-runs.spec.md)) and marked `turn_spent`.

- GIVEN `command_turn_wait_s` 5 and another run whose long command holds the turn for 60 s WHEN long commands of two further runs ask for the turn THEN after 5 s each run is not started and marked `turn_spent`, and no process started for it
- GIVEN `command_turn_wait_s` 10 and another run whose long command ends after 3 s WHEN a long command asks for the turn THEN it starts within 5 seconds of that end and its run is not marked `turn_spent`
- GIVEN `command_turn_wait_s` 5 and two runs that wait for a holder whose command ends after 4 s, the first of which then keeps the turn for 60 s WHEN the second has waited 5 s THEN its wait goes on, and after 9 s its run is not started and marked `turn_spent`

### TRN-B8 A spent wait ends the waits of its check or script

WHEN a command's wait has been spent in a check or a script THE engine SHALL return every later long command that the same check or script asks for as not started and marked `turn_spent`, without a wait.

- GIVEN a check whose first long command's wait is spent WHEN it asks for a second long command THEN the second run is not started and marked `turn_spent`, no process starts for it and no `turn_wait` record is written for it
- GIVEN that check WHEN it asks for a command that is not long THEN the command starts without a wait

### TRN-B9 A spent wait pauses the gate

WHEN a gate's check returns a result whose `runs` hold a run marked `turn_spent` and none killed at its limit THE gate SHALL pause with kind `escalation` and reason `machine_busy`, whatever the check's result and findings say.

- GIVEN a check that returns PASS and holds a run marked `turn_spent` WHEN the gate decides THEN it pauses with reason `machine_busy`
- GIVEN a check that returns FAIL with a finding repeated on two attempts and holds a run marked `turn_spent` WHEN the gate decides THEN it pauses with reason `machine_busy`, not `check_repeat`
- GIVEN a result that holds a command killed at its limit and a run marked `turn_spent` WHEN the gate decides THEN it pauses with reason `command_killed` ([KIL-B4](killed-commands.spec.md))

### TRN-B19 A pause for a spent wait charges nothing

WHEN a gate pauses with reason `machine_busy` THE gate SHALL leave the unit's retry budget, its infra tries ([BUD-B8](budgets-and-failures.spec.md)) and its `command_killed` counter ([KIL-B14](killed-commands.spec.md)) as they stood.

- GIVEN a unit with a retry budget of 3, of which 1 is spent, and a pause with reason `machine_busy` WHEN the pause is read THEN the retry budget still has 1 spent, the infra tries are unchanged and the `command_killed` counter is unchanged

### TRN-B20 A pause for a spent wait starts no session

WHEN a gate's check returns a result whose `runs` hold a run marked `turn_spent` and none killed at its limit THE gate SHALL start no step session and no judge session before it pauses.

- GIVEN a check that returns PASS and holds a run marked `turn_spent` WHEN the gate decides THEN no step session and no judge session starts before the pause

### TRN-B10 A spent wait in a run alone pauses the gate

WHEN the wait of a command run alone ([KIL-B9](killed-commands.spec.md)) is spent THE engine SHALL stop the runs alone, run no check and pause as TRN-B9 says.

- GIVEN two killed commands whose runs alone are asked for in turn, the first finishing and the second's wait spent, WHEN `retry` runs them THEN the row of the first is in `command_runs.jsonl`, no `check` record is written and the run pauses with reason `machine_busy`

### TRN-B11 The pause lists each command that did not start

WHEN a gate pauses with reason `machine_busy` THE gate SHALL add to the pause's `blockers`, after the entries that [HUM-B21](gate-and-human.spec.md) gives, one entry for each command marked `turn_spent`, in the order the commands were asked for, with criterion `check`, place the command's declared prefix and a problem that holds the seconds of `command_turn_wait_s`, never the command's argument text.

- GIVEN `cd sub && make test -j 4` under the declared prefix `make test`, marked `turn_spent` with `command_turn_wait_s` 3600, and a check with no failing finding WHEN the gate pauses THEN `blockers` holds the entry `check FAIL` of HUM-B21 and then one entry with criterion `check`, place `make test` and a problem that holds 3600, and no field holds `-j 4`
- GIVEN a check whose two commands are marked `turn_spent` WHEN the gate pauses THEN the two entries follow in the order the check asked for them

### TRN-B12 The check record names the reason

WHEN the engine writes the `check` record ([EVT-B12](run-events.spec.md)) of a check whose result holds a run marked `turn_spent` and no command killed at its limit THE engine SHALL give it `result` `FAIL`, `environmental` true and `reason` `machine_busy`, as [KIL-B5](killed-commands.spec.md) gives `reason` for a kill.

- GIVEN a check that returns PASS and holds a run marked `turn_spent` WHEN its `check` record is read THEN `result` is `FAIL`, `environmental` is true and `reason` is `machine_busy`
- GIVEN a check whose commands all started WHEN its `check` record is read THEN the record has no `reason`

### TRN-B13 The answers of the pause

WHEN a gate pauses with reason `machine_busy` THE gate SHALL offer `proceed` (unless HUM-B27 omits it), `retry`, `back:<unit>` for each of its back targets and `stop`, with `proceed`, `back:<unit>` and `stop` acting as HUM-B12 says.

- GIVEN a gate whose back target is `a` WHEN it pauses with reason `machine_busy` THEN `decisions` lists `proceed`, `retry`, `back:a` and `stop`
- GIVEN that pause WHEN `stop` is answered THEN the run exits 4

### TRN-B14 `retry` runs the commands that did not start, each in its turn

WHEN `retry` is answered at a pause with reason `machine_busy` THE engine SHALL run each command that the pause lists by itself, one after another in the order of the entries and each in its turn, as [KIL-B9](killed-commands.spec.md) runs a killed command.

- GIVEN a pause with reason `machine_busy` for one command and a free turn WHEN `retry` is answered THEN the command runs by itself
- GIVEN that pause WHEN `retry` is answered and the turn stays held for `command_turn_wait_s` seconds THEN the run pauses at that gate with reason `machine_busy`

### TRN-B21 `retry` then runs the check

WHEN every command that a pause with reason `machine_busy` lists has finished in its run alone ([KIL-B9](killed-commands.spec.md)) THE engine SHALL run the check, which takes the runs of those commands as [KIL-B10](killed-commands.spec.md) says.

- GIVEN a pause with reason `machine_busy` for one command and a free turn WHEN `retry` is answered THEN the check runs after the command and answers its call for it with that run

### TRN-B22 `retry` starts no step session

WHEN `retry` is answered at a pause with reason `machine_busy` THE engine SHALL start no step session.

- GIVEN a pause with reason `machine_busy` WHEN `retry` is answered THEN no step session starts

### TRN-B23 `retry` charges nothing

WHEN `retry` is answered at a pause with reason `machine_busy` THE engine SHALL charge no counter or budget.

- GIVEN a pause with reason `machine_busy`, a retry budget of 3 with 1 spent and the `command_killed` counter at 1 WHEN `retry` is answered THEN the budget still has 1 spent, the counter still reads 1 and no `budget` record is written

### TRN-B15 A wait is recorded

WHEN a command that is about to start in a gate's check, a run alone or a script finds the turn held, or waited for, by another run THE engine SHALL write a `turn_wait` record ([EVT-B8](run-events.spec.md)) with `state` `waiting` and the command's declared `prefix`, `cwd` and `at_base` before it waits, and, when the wait ends, one with `state` `taken` if it took the turn or `spent` if not, `waited_s`, the seconds it waited, and `waiting_seq`, the `seq` of the first record.

- GIVEN a long command that waits 4 s for another run's command and then starts WHEN the run log is read THEN it holds a `turn_wait` record `waiting` and a later one `taken` with a `waited_s` of at least 4 and a `waiting_seq` equal to the `seq` of the first
- GIVEN a long command whose wait reaches a `command_turn_wait_s` of 5 WHEN the run log is read THEN its last `turn_wait` record has `state` `spent` and a `waited_s` of at least 5
- GIVEN a long command that finds the turn free WHEN the run log is read THEN it holds no `turn_wait` record

### TRN-B24 A wait cut short is told from a wait that reached its bound

WHEN a check's worker is ended while one of its commands waits for the turn THE engine SHALL write the record that ends that wait (TRN-B15) with `state` `spent`, `cut_short` true and a `waited_s` of the seconds waited until the worker ended, so that a wait cut short differs from one that reached its bound.

- GIVEN a command that has waited 2 s WHEN its check's worker is ended THEN the last `turn_wait` record of that wait has `state` `spent`, `cut_short` true and a `waited_s` of at least 2, and no run is marked `turn_spent`
- GIVEN a command whose wait reaches a `command_turn_wait_s` of 5 WHEN the run log is read THEN its last `turn_wait` record has `state` `spent`, no `cut_short` and a `waited_s` of at least 5, and its run is marked `turn_spent`

### TRN-B16 A preview waits for nothing

WHEN the check preview ([CHK-B17](check-contract-and-command-runs.spec.md)) is about to start a long command THE preview SHALL start it only if no other run holds the turn or waits for it, holding the turn until the command ends, and otherwise leave the command to the gate ([LTG-B1](commands-left-to-the-gate.spec.md)) without a wait.

- GIVEN another run's long command holding the turn WHEN a preview asks for a long command in the workspace and for one at the base THEN no process starts, no `turn_wait` record is written and each run is marked `left_to_gate`
- GIVEN a free turn nobody waits for WHEN a preview asks for that command in the workspace or at the base THEN it starts, and a long command of another run that asks meanwhile waits for the turn
- GIVEN a long command of the preview's own run holding the turn WHEN a preview asks for a long command in the workspace or at the base THEN it starts

### TRN-B17 A turn that cannot be taken is no wait

WHEN the home folder cannot be written THE engine SHALL start a long command without a wait and write no `turn_wait` record.

- GIVEN a read-only home folder WHEN a long command is about to start THEN it starts without a wait and the run log holds no `turn_wait` record

## Acceptance criteria

- TRN-AC1 (TRN-B1, TRN-B25, TRN-B27): Two fixture runs started in the same second, each with a command whose thread's `command_runs.jsonl` holds a finished run of 0.5 to 0.8 of its limit, and two whose commands the repository declares long and whose threads hold no run of them, each taking 0.8 of its limit when run alone, run those commands one after the other and kill neither at its limit, whether they share a state root or use two, and also when the first is a run alone ([KIL-B9](killed-commands.spec.md)) or a script; and the command of a fixture run that is alone on the machine starts without a wait under its own limit ([CHK-B12](check-contract-and-command-runs.spec.md)), recorded, declared or not
- TRN-AC2 (TRN-B3, TRN-B4): The command of a waiting fixture run starts within 5 seconds after the holder's command finished, after it was killed at its limit, after the holder's runner was killed and after the holder's run ended with its lock released while its command still ran as a process of its own, and it still waits after 30 seconds while the holder is alive, and does not start before the last of two commands of one holding run that share the turn has ended
- TRN-AC3 (TRN-B5): A fixture command with a limit of 100 s that waited 60 s and then ran 90 s finishes, is not killed and has a `duration_s` of the 90 s, a fixture command asked for after 30 s of a 100 s check limit and a wait of 60 s is given a `limit_s` of 70, and a fixture check with a limit of 5 s whose command waits 8 s and then runs 3 s returns that command's finished run with no worker ended at its limit ([CHK-B15](check-contract-and-command-runs.spec.md), [CHK-B16](check-contract-and-command-runs.spec.md))
- TRN-AC4 (TRN-B6, TRN-B26): `run.command_turn_wait_s` has the value 3,600 and `run.command_turn_short_share` the value 0.25 when no layer sets them; the first is refused `setting_value` before any spend at 0 and at 86,401 and the second at 0 and at 1.5, while 1 and 86,400 are accepted for the first and 1 for the second ([RST-B32](run-settings-and-overrides.spec.md)); and a fixture preview with `run.command_turn_short_share` at 0.1 and a free turn starts the command that it starts at the default
- TRN-AC5 (TRN-B7, TRN-B8): A fixture run with `command_turn_wait_s` 2 and a holder that keeps the turn for 60 s gets for its long command a run that is not started and marked `turn_spent` after 2 s with no process started, gets the same without a wait for a second long command of the check or of the script, with no `turn_wait` record for it, and starts a command that is not long without a wait; with a holder whose command ends after 1 s its long command starts and its run is not marked; and a fixture run with `command_turn_wait_s` 5 behind a holder that ends after 4 s and a run that then keeps the turn for 60 s is marked after 9 s and not after 5 s
- TRN-AC6 (TRN-B9, TRN-B19, TRN-B20, TRN-B10): The gate of a fixture check that returns PASS, and of one that returns FAIL with a finding repeated on two attempts, each holding a run marked `turn_spent`, pauses with kind `escalation` and reason `machine_busy`, spends no retry, no infra try and nothing of the `command_killed` counter and starts no step or judge session; a result that also holds a killed command pauses with reason `command_killed` ([KIL-B4](killed-commands.spec.md)); and a fixture run alone whose wait is spent keeps the row of the run alone that finished, writes no `check` record and pauses the same way
- TRN-AC7 (TRN-B11, TRN-B12): The pause of a fixture check with `cd sub && make test -j 4` marked `turn_spent` lists, after the entries of HUM-B21, one blocker with criterion `check`, place `make test` and a problem that holds the seconds of `command_turn_wait_s`, and no field holds `-j 4`; two such commands give two entries in the check's order; and the `check` record of that check has `result` `FAIL`, `environmental` true and `reason` `machine_busy`, while that of a check whose commands all started has no `reason` ([HUM-B21](gate-and-human.spec.md), [EVT-B12](run-events.spec.md))
- TRN-AC8 (TRN-B13, TRN-B14, TRN-B21, TRN-B22, TRN-B23): The payload of a fixture gate with the back target `a` paused for a spent wait lists `proceed`, `retry`, `back:a` and `stop`, and `stop` exits 4 ([HUM-B12](gate-and-human.spec.md)); `retry` starts no step session, runs the listed command by itself in its turn, runs the check, whose call for the command is answered with that run ([KIL-B10](killed-commands.spec.md)), leaves the unit's retry budget, infra tries and `command_killed` counter as they stood with no `budget` record, and pauses at that gate with reason `machine_busy` when the turn stays held for `command_turn_wait_s` seconds
- TRN-AC9 (TRN-B15, TRN-B24): The run log of a fixture run whose long command, in a check or in a script, waited 4 s holds a `turn_wait` record `waiting` with `prefix`, `cwd` and `at_base` and a later one `taken` with a `waited_s` of at least 4 and a `waiting_seq` equal to the first record's `seq`; a wait that reaches `command_turn_wait_s` ends with a record `spent` and a `waited_s` of at least that value; a wait cut short by the end of its check's worker ends with a record `spent`, `cut_short` true and no run marked `turn_spent`; and a fixture run whose long command found the turn free holds no `turn_wait` record ([EVT-B8](run-events.spec.md))
- TRN-AC10 (TRN-B16, TRN-B2): A fixture preview that asks for a long command in the workspace and for one at the base while another run holds the turn starts no process, writes no `turn_wait` record and gets for each a run marked `left_to_gate` ([LTG-B1](commands-left-to-the-gate.spec.md), [CHK-B17](check-contract-and-command-runs.spec.md)), with the turn free it starts each command and holds the turn until it ends, it starts the command while only its own run holds the turn, and it starts a command that is not long while another run holds the turn
- TRN-AC11 (TRN-B17): A fixture run started with a read-only home folder starts its long command without a wait and its run log holds no `turn_wait` record
- TRN-AC12 (TRN-B18): A fixture run whose long command holds the turn starts the long command of a second fixture item of the same run without a wait and with no `turn_wait` record, whether the second is asked for in the same second or while the first runs, and a long command of a fixture run of another thread that asks meanwhile waits until the last of the two has ended
- TRN-AC13 (TRN-B2, TRN-B25): While another run's long command holds the turn, a fixture command with no recorded run and no declaration starts without a wait, writes no `turn_wait` record and ends in no pause, in a gate's check and as a script unit's command, and twenty such calls of one check lengthen it by no wait; a fixture command that finished in 1 s with no request for reuse ([KIL-B22](killed-commands.spec.md)) starts without a wait at its next start, and one whose longest recorded run took more than the share waits
- TRN-AC14 (TRN-B27): In a fixture repository whose `tempergraph.commands.json` lists a prefix under `long_commands`, a command that begins with it is long with no recorded run and with a recorded run of 1 s, in a gate's check, as a script unit's command and in a run alone ([KIL-B9](killed-commands.spec.md)); a command listed only under `commands` or sharing only letters with the prefix is not; `run --check` there warns (`long_commands_unused`) of a faulty declaration; and after the file turns into text that is not JSON, gains another `schema_version` or loses the prefix, a command with no recorded run is not long
