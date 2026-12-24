# Killed commands

## Purpose

A command that a gate's check runs can pass its time limit and be killed at it. This spec owns what the engine does with such a command: the row it leaves in the thread's `command_runs.jsonl`, the class of a check result that holds it, the facts its pause shows, `retry`, which runs each killed command by itself under the gate's whole limit before the check runs once more, and the counter and run setting that bound those runs. It also owns the row that every finished command leaves there, the record from which the duration of a command is learned. A command killed at its limit is told apart from one that finished with a failing exit, so that a person, not a retry budget, decides what follows a kill. Operators, the people who answer such pauses and later readers of the thread's record of command runs depend on it.

## Depends on

- `budgets-and-failures.spec.md`: the visit a counter belongs to (BUD-B3); counters (BUD-B8); a check FAIL marked environmental escalates at once (BUD-B11)
- `check-contract-and-command-runs.spec.md`: command runs and their limit (CHK-B12); reuse of runs by key (CHK-B13, CHK-B20); what a check returns (CHK-B14); the check worker's limit (CHK-B16); the check preview (CHK-B17); a run at the base (CHK-B18)
- `check-time-limit.spec.md`: the limit a run alone runs under (CLIM-B7)
- `command-limit-from-recorded-durations.spec.md`: the seconds a run alone is given beyond that limit (CLRD-B1); the gate's limit and the source of the seconds that an entry names (CLRD-B11)
- `command-run-reuse.spec.md`: the commits a command is tied to (CRR-B12 to CRR-B17)
- `commands-left-to-the-gate.spec.md`: what the check preview prints for a command it killed at its limit (LTG-B5)
- `gate-and-human.spec.md`: the payload of a pause (HUM-B2); decisions (HUM-B12); refused decisions (HUM-B13); the blockers of an environmental escalation (HUM-B21)
- `run-detail-document.spec.md`: the pause block and its lines (RDD-B22, RDD-B24)
- `run-events.spec.md`: the `check`, `pause` and `budget` records (EVT-B12, EVT-B13)
- `run-settings-and-overrides.spec.md`: layers (RST-B22); refusals before spend (RST-B32)
- `script-units-and-hybrid-steps.spec.md`: a script that passes its `timeout_s` fails as a timeout (SCR-B8)

## Does not own

- Reuse of a finished run by its key, and the exit codes a prefix never reuses: `check-contract-and-command-runs.spec.md`
- Which counter a failure spends, and what an environmental check FAIL spends: `budgets-and-failures.spec.md`
- What `proceed`, `back:<unit>` and `stop` do at an escalation, and the blockers of an environmental escalation: `gate-and-human.spec.md`
- A script's own time limit and its failure as a timeout: `script-units-and-hybrid-steps.spec.md`
- Which commands the check preview leaves to the gate, and what it prints for them: `commands-left-to-the-gate.spec.md`

## Behaviours

### KIL-B1 A command killed at its limit leaves a row

WHEN the engine kills a command at its limit in a gate's check, in the check preview or as a script's command THE engine SHALL append one row of the command's reuse key, `at_base` and run to the thread's `command_runs.jsonl` before the call that ran the command returns, whether or not the call asked for reuse.

- GIVEN a command that runs for 30 s under a limit of 2 s and is asked for with `reuse=True` WHEN the call returns THEN `command_runs.jsonl` holds one row of that command whose run has `outcome` `killed`
- GIVEN the same command asked for with `reuse=False` WHEN the call returns THEN its row is in the file all the same
- GIVEN a check that kills a command and then runs on until its worker is ended at the worker's limit WHEN the engine records the FAIL THEN the row of the killed command is in the file

### KIL-B2 The run in a row holds its outcome and limit

WHEN the engine writes a command's run in a row of `command_runs.jsonl` THE engine SHALL give the run `outcome` (`killed` for a command killed at its limit, `finished` for one that finished), `limit_s` (the seconds the command was given), `duration_s`, the command's declared `prefix` and its folder `cwd` (null for none).

- GIVEN a command killed at a limit of 2 s WHEN its row is read THEN the run has `outcome` `killed`, `limit_s` 2 and a `duration_s` of at least 2
- GIVEN a command run as `cd sub && make test -j 4` under the declared prefix `make test` that finishes in 1 s under a limit of 100 s and is asked for with `reuse=True` WHEN its row is read THEN the run has `outcome` `finished`, `limit_s` 100, `prefix` `make test` and `cwd` `sub`

### KIL-B3 A killed row is never reused

WHEN `run` is called with `reuse=True` THE engine SHALL never return a run whose row holds `outcome` `killed` as reused, in the workspace or at the base.

- GIVEN a row of a command killed at its limit and no other row of its key WHEN a gate's check asks for the command with `reuse=True` THEN it starts and its run is not `reused`
- GIVEN that row and a later row of the same key whose run finished WHEN the command is asked for with `reuse=True` THEN the later run is returned with `reused: true`
- GIVEN a row of a finished run that holds no `outcome` WHEN its key matches THEN the run is returned with `reused: true`

### KIL-B4 A check result that holds a killed command pauses the gate

WHEN a gate's check returns a result whose `runs` hold a command killed at its limit (`timed_out`) THE gate SHALL pause with kind `escalation` and reason `command_killed`, spending no retry and no infra try and starting no step session and no judge session, whatever the check's result and findings say.

- GIVEN a check that kills a command and fails the same finding on two attempts in a row, the second attempt's step having changed files, WHEN the gate decides THEN it pauses with reason `command_killed`, not `check_repeat`, and no step session starts
- GIVEN a check that returns PASS although its command was killed at its limit WHEN the gate decides THEN it pauses with reason `command_killed` and `blockers` lists the check's failing findings, or `check FAIL` when it has none
- GIVEN a check whose worker was ended at its limit, so that its result holds no runs, WHEN the gate decides THEN the reason is `environmental`

### KIL-B5 The check record names the reason

WHEN the engine writes the `check` record of a check whose result holds a command killed at its limit THE engine SHALL give it `result` `FAIL`, `environmental` true and `reason` `command_killed`.

- GIVEN a check that returns PASS and whose command was killed at its limit WHEN its `check` record is read THEN `result` is `FAIL`, `environmental` is true and `reason` is `command_killed`
- GIVEN a check whose commands all finished WHEN its `check` record is read THEN the record has no `reason`

### KIL-B6 The pause names each killed command

WHEN a gate pauses with reason `command_killed` THE gate SHALL give the pause payload and the run log's `pause` record `command_killed`, one entry for each command killed at its limit in the order the check ran them, holding `prefix`, `cwd`, `at_base`, `limit_s`, `elapsed_s` (the seconds it ran), `last_finished_s`, `output_path` (its output file), `waited_s`, `overlapped`, `reported_failure`, `gate_limit_s` and `limit_read_from` (KIL-B18 to KIL-B20, CLRD-B11), and no argument text.

- GIVEN a command run as `cd sub && make test -j 4` under the declared prefix `make test` and killed after 100 s of a limit of 100 s WHEN the gate pauses THEN its entry holds `prefix` `make test`, `cwd` `sub`, `at_base` false, `limit_s` 100 and an `elapsed_s` of at least 100, and no entry holds `-j 4`
- GIVEN a check whose two commands were both killed WHEN the gate pauses THEN `command_killed` holds two entries in the order the check ran them
- GIVEN a command killed in its run at the base WHEN the gate pauses THEN its entry has `at_base` true

### KIL-B7 The last finished duration of a killed command

WHEN a pause names a command killed at its limit THE engine SHALL set its `last_finished_s` to the `duration_s` of the latest row of `command_runs.jsonl` whose run finished with the same argument list in the same folder, in the workspace or at the base, and to null when no row does.

- GIVEN a row of a finished run of the command that took 40 s and a later row of a run of it killed at its limit WHEN the gate pauses THEN `last_finished_s` is 40
- GIVEN a finished run of the same argument list in another folder only WHEN the gate pauses THEN `last_finished_s` is null
- GIVEN a finished run of the command at the base and its kill in the workspace WHEN the gate pauses THEN `last_finished_s` is the `duration_s` of that run

### KIL-B8 The detail document shows the same facts

WHEN the detail is built for a thread paused with reason `command_killed` THE engine SHALL give the `pause` block `command_killed` with the entries of the pause and, in `lines`, one line for each entry holding its `prefix`, its `cwd` when it has one, the words `at base` when `at_base` is true, `limit_s`, `elapsed_s` and `last_finished_s` or the words `none recorded`.

- GIVEN a thread paused for one command killed at its limit, no run of it having finished in the thread, WHEN the detail is built THEN `pause.command_killed` holds its entry and `pause.lines` holds one line with its prefix, its limit, its elapsed seconds and `none recorded`
- GIVEN a thread paused for a command killed at the base in the folder `sub` WHEN the detail is built THEN its line holds `sub` and `at base`
- GIVEN a thread paused at an approval WHEN the detail is built THEN `pause` has no `command_killed` key

### KIL-B9 `retry` runs each killed command alone

WHEN `retry` is answered at a pause with reason `command_killed` THE engine SHALL start no step session and run each command that the pause's `command_killed` names by itself (its run alone), one after another in the order of the entries, in the place it was killed (the workspace or a checkout of the base commit) under the gate's check limit in force, given more only as CLRD-B1 says, and with no other command of the check running, and append the row of each run whatever its exit code.

- GIVEN a check with two commands killed at their limits WHEN `retry` is answered THEN no step session starts and the second command starts only after the first has ended
- GIVEN a command killed at a limit of 100 s that its check set with `timeout_s`, under a gate whose limit in force ([CLIM-B7](check-time-limit.spec.md)) is 1800, WHEN `retry` runs it alone THEN its row holds `limit_s` 1800
- GIVEN a command killed in its run at the base WHEN `retry` runs it alone THEN it runs in a checkout of the base commit and its row has `at_base` true

### KIL-B10 The check takes the results of the runs alone

WHEN the check of a unit runs after runs alone THE engine SHALL answer a call for a command that was run alone since the check last ran, in the same place with the same argument list, folder, Python path and commits it is tied to (CRR-B12 to CRR-B17), with the latest such run, marked `reused: true`, starting no process, whatever the run's exit code and the call's `reuse` argument.

- GIVEN a command that exits 1 in its run alone and a check that asks for it with `reuse=False` WHEN the check runs THEN the call returns that run with `exit_code` 1 and `reused: true`, and no process starts for it
- GIVEN a prefix that lists the exit code of a run alone in `no_reuse_exit_codes` WHEN the check asks for that command THEN it still gets that run
- GIVEN a command that no run alone covered, or one with the word `HEAD` whose `HEAD` moved after its run alone WHEN the check asks for it THEN it starts as any command does

### KIL-B11 A command that finished in its run alone goes to the check's verdict

WHEN a command finished in its run alone THE gate SHALL decide from the check's result as for any finished command, so that a failing exit is judged by the check and does not pause with reason `command_killed`.

- GIVEN a command killed at its limit that exits 1 in its run alone and a check that fails an exit of 1 WHEN `retry` was answered THEN the check fails and the unit's retry is spent as for any failing check
- GIVEN a check that compares a failing command with a run at the base WHEN the command exits 1 in its run alone THEN the check makes that comparison as it does for any finished command

### KIL-B12 A kill in a run alone pauses the gate

WHEN a command is killed at its limit in its run alone and every run alone has ended THE engine SHALL pause with reason `command_killed` and the facts of KIL-B6 for each command killed in the runs alone, running no check.

- GIVEN two killed commands whose runs alone end, the first finished and the second killed at the gate's limit, WHEN `retry` runs them THEN the run pauses with reason `command_killed`, `command_killed` holds the second command only with `limit_s` equal to the gate's `check_timeout_s`, and no `check` record is written for that retry
- GIVEN that pause and a counter below its cap WHEN `retry` is answered and the second command finishes in its run alone THEN the check runs and answers its calls for both commands with their runs alone

### KIL-B13 The cap of the runs alone is a run setting

WHEN the settings catalog is read THE engine SHALL hold at scope `run` the key `command_killed_retries`, a whole number from 0 to 10, default 2, which a settings file or a profile sets and the flag layer overrides like every run key ([RST-B22](run-settings-and-overrides.spec.md)).

- GIVEN no layer sets `run.command_killed_retries` WHEN a run starts THEN its value is 2
- GIVEN `--set run.command_killed_retries=11` WHEN it is validated THEN it is refused `setting_value` before any spend ([RST-B32](run-settings-and-overrides.spec.md)), and `--set run.command_killed_retries=10` is accepted

### KIL-B14 Runs alone are counted apart

WHEN `retry` runs killed commands alone THE engine SHALL count it on the unit's `command_killed` counter for the visit, write the counter's `budget` record with `used` and `limit` (the key's value), and leave the unit's retry budget and infra tries as they stand.

- GIVEN a unit with a retry budget of 3, of which 1 is spent, and `command_killed_retries` at its default WHEN `retry` runs killed commands alone at a pause with reason `command_killed` THEN the `budget` record reads counter `command_killed`, `used` 1 and `limit` 2, the retry budget still has 1 spent and the infra tries are unchanged
- GIVEN the counter at 1 WHEN the thread's process ends and `resume` starts it THEN the counter reads 1
- GIVEN the counter at 1 and a trip back to the unit WHEN the unit's next visit pauses for a killed command and `retry` runs it alone THEN the `budget` record reads `used` 1

### KIL-B15 A spent counter refuses `retry`

WHEN `retry` is answered at a pause with reason `command_killed` and the unit's counter is at least `command_killed_retries` THE engine CLI SHALL refuse it with exit 2 naming the key and its value, write nothing and keep the pause and its other answers.

- GIVEN `command_killed_retries` 1 and one retry run alone in the visit WHEN `retry` is answered at the next pause with that reason THEN it exits 2 naming `command_killed_retries` and 1, and the thread stays paused
- GIVEN that refusal WHEN `proceed` is answered THEN the run goes on
- GIVEN `command_killed_retries` 0 WHEN `retry` is answered at a pause with that reason THEN it exits 2

### KIL-B16 The other answers of the pause

WHEN a gate pauses with reason `command_killed` THE gate SHALL offer `proceed` (unless HUM-B27 omits it), `retry`, `back:<unit>` for each of its back targets and `stop`, with `proceed`, `back:<unit>` and `stop` acting as HUM-B12 says.

- GIVEN a gate whose back target is `a` WHEN it pauses with reason `command_killed` THEN `decisions` lists `proceed`, `retry`, `back:a` and `stop`
- GIVEN that pause WHEN `back:a` is answered THEN the run goes back to `a` as at any escalation
- GIVEN that pause WHEN `stop` is answered THEN the run exits 4

### KIL-B17 A kill outside a gate's check changes no state

WHEN a command is killed at its limit in the check preview or as a script's command THE engine SHALL leave its row (KIL-B1) and change no state: no pause with reason `command_killed` is raised and no counter is charged, and the preview ends as [CHK-B17](check-contract-and-command-runs.spec.md) and [LTG-B5](commands-left-to-the-gate.spec.md) say and the script as [SCR-B8](script-units-and-hybrid-steps.spec.md) says.

- GIVEN a script whose command passes its `timeout_s` WHEN it is killed THEN its row is in `command_runs.jsonl`, the attempt fails as a timeout and no pause has reason `command_killed`
- GIVEN a step with `self_check: true` whose preview runs a command that is killed at its limit WHEN the preview prints THEN the row is in the file, the preview prints the check's findings and the command as not finished ([LTG-B5](commands-left-to-the-gate.spec.md)), and no state, budget or pause changes

### KIL-B18 The seconds a killed command waited for the turn

WHEN a pause names a command killed at its limit THE engine SHALL give its entry `waited_s`, the seconds the command waited for the machine's turn before it started, and 0 when it did not wait.

- GIVEN a long command that waited 4 s for another run's command and was then killed at its limit WHEN the gate pauses THEN its entry holds a `waited_s` of at least 4
- GIVEN a command that started without a wait and was killed at its limit WHEN the gate pauses THEN its entry holds `waited_s` 0
- GIVEN a command that waited 60 s and was then killed after running for its limit of 100 s WHEN the gate pauses THEN its entry holds an `elapsed_s` of at least 100 and a `waited_s` of at least 60

### KIL-B19 Whether another run held the turn while a killed command ran

WHEN a pause names a command killed at its limit THE engine SHALL give its entry `overlapped`, true when a run other than the command's own held the machine's turn at the moment the command started or at the moment it was killed, and false when none did.

- GIVEN a command that is not long, started while another run's long command held the turn, and killed at its limit WHEN the gate pauses THEN its entry holds `overlapped` true
- GIVEN a command that is not long, started while no run held the turn, and killed at its limit while another run held it WHEN the gate pauses THEN its entry holds `overlapped` true
- GIVEN a long command that took the turn, held it until it was killed and met no other run's hold at its start or at its end WHEN the gate pauses THEN its entry holds `overlapped` false

### KIL-B20 A failure that a killed command had reported

WHEN a pause names a command killed at its limit THE engine SHALL give its entry `reported_failure`, true when a line of the output the command wrote before it was killed matches the `summary_pattern` that its prefix declares ([CHK-B12](check-contract-and-command-runs.spec.md)), and false when the prefix declares none or no line matches.

- GIVEN a prefix whose `summary_pattern` matches `FAILED` and a command that prints `FAILED test_a` and then runs past its limit WHEN the gate pauses THEN its entry holds `reported_failure` true and an `output_path` of a file that holds that line
- GIVEN that prefix and a command that prints only progress lines and runs past its limit WHEN the gate pauses THEN its entry holds `reported_failure` false
- GIVEN a prefix that declares no `summary_pattern` and a command that prints `FAILED test_a` and runs past its limit WHEN the gate pauses THEN its entry holds `reported_failure` false

### KIL-B21 The detail line carries the facts of its entry

WHEN the detail is built for a thread paused with reason `command_killed` THE engine SHALL add to the line of each entry its `waited_s`, its `output_path`, the word `overlapped` when `overlapped` is true and the words `reported a failure` when `reported_failure` is true.

- GIVEN a thread paused for a command that waited 4 s, overlapped another run and reported a failure WHEN the detail is built THEN its line holds its waited seconds, its output path, `overlapped` and `reported a failure`
- GIVEN a thread paused for a command that ran alone and reported no failure WHEN the detail is built THEN its line holds its waited seconds and its output path and neither `overlapped` nor `reported a failure`

### KIL-B22 A command that finished leaves a row whether or not its call asked for reuse

WHEN a command finishes ([CHK-B12](check-contract-and-command-runs.spec.md)) in a gate's check, in the check preview, at the base, as a script's command or in a run alone THE engine SHALL append one row of the command's reuse key (empty when the call asked for none), `at_base` and run to the thread's `command_runs.jsonl` before the call that ran it returns, whether or not the call asked for reuse.

- GIVEN a command that runs for 1 s under a limit of 100 s and is asked for in a gate's check with `reuse=False` WHEN the call returns THEN `command_runs.jsonl` holds one row of it whose run has `outcome` `finished` and a `duration_s` of at least 1
- GIVEN a script unit's command, the same command at the base and the same command in a preview, each finishing, WHEN the calls return THEN each has left one row, the one at the base with `at_base` true
- GIVEN a command answered from an earlier run, and one that a preview left to the gate, WHEN their calls return THEN no row was appended for either

### KIL-B23 A row left by a call that asked for no reuse is never reused

WHEN `run` is called with `reuse=True` THE engine SHALL never return as reused a run whose row was left by a call that did not ask for reuse or whose exit code its prefix lists in `no_reuse_exit_codes` ([CHK-B13](check-contract-and-command-runs.spec.md)), in the workspace or at the base.

- GIVEN a command that finished in a call with `reuse=False` and a tree that has not changed WHEN a gate's check asks for the same command with `reuse=True` THEN it starts and its run is not `reused`
- GIVEN a command that exited with a code its prefix lists in `no_reuse_exit_codes` in a call with `reuse=True` WHEN the same command is asked for with `reuse=True` and the tree has not changed THEN it starts and its run is not `reused`, and the row of the first run is in the file
- GIVEN a row of a call with `reuse=False` and a later row of the same key left by a call with `reuse=True` that finished WHEN the command is asked for with `reuse=True` THEN the later run is returned with `reused: true`

## Acceptance criteria

- KIL-AC1 (KIL-B1): A fixture check that runs a script which sleeps past a limit of two seconds, asked for once with `reuse=True` and once with `reuse=False`, leaves one row in `command_runs.jsonl` for each call, found there when the call returns; a fixture check that kills a command and then outlives its worker's limit ([CHK-B16](check-contract-and-command-runs.spec.md)) leaves the row of the killed command in the file once the engine records the FAIL; and a command killed at the base ([CHK-B18](check-contract-and-command-runs.spec.md)) leaves its row with `at_base` true
- KIL-AC2 (KIL-B2): The row of a fixture command killed at a limit of two seconds holds a run with `outcome` `killed`, `limit_s` 2, a `duration_s` of at least 2, `prefix` and `cwd`, and the row of a fixture command that finishes under `reuse=True` holds `outcome` `finished`, its `limit_s`, `prefix` and `cwd` ([CHK-B12](check-contract-and-command-runs.spec.md), [CHK-B13](check-contract-and-command-runs.spec.md), [CHK-B20](check-contract-and-command-runs.spec.md))
- KIL-AC3 (KIL-B3): A fixture command killed at its limit and then asked for by a gate's check with `reuse=True`, in the workspace and at the base, starts and is not `reused`; a later finished row of its key is returned as `reused`; and a row written with no `outcome` is returned as `reused`
- KIL-AC4 (KIL-B4, KIL-B5): A fixture check that kills a command and returns FAIL with a finding repeated on two attempts, one that returns PASS and one that returns a result marked environmental each pause the gate with kind `escalation` and reason `command_killed`, spend no retry and no infra try ([BUD-B11](budgets-and-failures.spec.md), [CHK-B14](check-contract-and-command-runs.spec.md)), start no step or judge session, list their blockers as [HUM-B21](gate-and-human.spec.md) says and leave a `check` record ([EVT-B12](run-events.spec.md)) with `result` `FAIL`, `environmental` true and `reason` `command_killed`; a check with no killed command leaves no `reason`; and a fixture worker ended at its limit pauses with reason `environmental`
- KIL-AC5 (KIL-B6, KIL-B7): The payload of the pause ([HUM-B2](gate-and-human.spec.md)) and its `pause` record ([EVT-B13](run-events.spec.md)) of a fixture check with two killed commands, one run as `cd sub && make test -j 4`, hold two entries in the check's order with `prefix`, `cwd`, `at_base`, `limit_s`, `elapsed_s`, `last_finished_s` and `output_path`, no entry holds `-j 4`, and `last_finished_s` is the `duration_s` of the latest finished row of the same argument list in the same folder, null when none is recorded
- KIL-AC6 (KIL-B8): The detail ([RDD-B22](run-detail-document.spec.md), [RDD-B24](run-detail-document.spec.md)) of a fixture thread paused for two killed commands holds `pause.command_killed` with the two entries and two lines in `pause.lines`, one with `at base` for the command killed at the base and one with `none recorded` for a command with no finished run, and the detail of a thread paused at an approval holds no `command_killed` key
- KIL-AC7 (KIL-B9, KIL-B10, KIL-B11): A fixture run paused with two killed commands, one of them killed at the base, and answered `retry` starts no step session, runs the commands one after the other with rows that hold the gate's check limit in force ([CLIM-B7](check-time-limit.spec.md)) as `limit_s` and `at_base` true for the base command, then runs the check, whose calls for the two commands return their runs alone with `reused: true`, start no process and keep an exit code that the prefix lists in `no_reuse_exit_codes`; a check that fails exit code 1 then retries the step as [BUD-B8](budgets-and-failures.spec.md) says and does not pause for a killed command; a command with the word `HEAD` whose `HEAD` moved after its run alone starts
- KIL-AC8 (KIL-B12): A fixture run whose second killed command is killed in its run alone pauses with reason `command_killed` and one entry for it with `limit_s` equal to the gate's `check_timeout_s`, writes no `check` record for that retry, and after a further `retry` in which that command finishes runs the check, which returns the runs alone of both commands
- KIL-AC9 (KIL-B13, KIL-B14, KIL-B15): `command_killed_retries` reads 2 when no layer sets it and `--set run.command_killed_retries=11` is refused `setting_value` ([RST-B32](run-settings-and-overrides.spec.md)); a `retry` that runs killed commands alone writes a `budget` record ([EVT-B13](run-events.spec.md)) for `command_killed` with `used` 1 and the key as `limit` and leaves the unit's retry budget and infra tries as they stand ([BUD-B3](budgets-and-failures.spec.md), [BUD-B8](budgets-and-failures.spec.md)); the counter survives a resume and starts at 0 in a later visit; and with the counter at or above the key's value `retry` exits 2 naming the key and its value, writes nothing and leaves `proceed`, `back:<unit>` and `stop` accepted ([HUM-B13](gate-and-human.spec.md))
- KIL-AC10 (KIL-B16): The payload of a fixture gate with the back target `a` paused for a killed command lists `proceed`, `retry`, `back:a` and `stop`, and `proceed`, `back:a` and `stop` answered there act as at an environmental escalation ([HUM-B12](gate-and-human.spec.md))
- KIL-AC11 (KIL-B17): A fixture script unit whose command passes its `timeout_s` leaves its row and fails as a timeout ([SCR-B8](script-units-and-hybrid-steps.spec.md)), and a fixture step's preview whose command is killed leaves its row and prints the check's findings and the command as not finished ([LTG-B5](commands-left-to-the-gate.spec.md)); neither pauses with reason `command_killed` or charges the counter
- KIL-AC12 (KIL-B18, KIL-B19): The entries of three fixture commands killed at a limit of 100 s differ in these facts: one that ran alone with a finished run of 95 s has `waited_s` 0, `overlapped` false and a `last_finished_s` of 95, one that is not long and started while another run's long command held the turn has `overlapped` true, and one that ran alone with no finished run, or with a finished run of 10 s, has `overlapped` false and a `last_finished_s` of null or 10; a fixture long command that waited 4 s for another run's command has a `waited_s` of at least 4 and an `elapsed_s` that holds none of the wait
- KIL-AC13 (KIL-B20, KIL-B6): The entry of a fixture command that prints a line its prefix's `summary_pattern` matches and then runs past its limit has `reported_failure` true and an `output_path` of the file that holds the line, an entry of one that prints no such line or whose prefix declares no pattern has `reported_failure` false, no entry holds the command's arguments, and the command, finished in its run alone, is judged by the check as KIL-B11 says
- KIL-AC14 (KIL-B21): The detail of a fixture thread paused for a command that waited, overlapped another run and reported a failure holds a line with its waited seconds, its output path, `overlapped` and `reported a failure`, and the line of a command that ran alone and reported none holds neither of those words
- KIL-AC15 (KIL-B22, KIL-B23): A fixture command that finishes in a gate's check, in the check preview, in a run at the base, as a script unit's command and in a run alone leaves one row in `command_runs.jsonl` with `outcome` `finished` and its `duration_s` by the time its call returns, asked for with `reuse=False` and with `reuse=True`, and a command answered from an earlier run or left to the gate by a preview leaves none; a later call for the same command and an unchanged tree with `reuse=True` starts it and is not `reused` after a call with `reuse=False` and after a run whose exit code its prefix lists in `no_reuse_exit_codes` ([CHK-B13](check-contract-and-command-runs.spec.md)), and returns a finished run left by a call with `reuse=True` as `reused`
