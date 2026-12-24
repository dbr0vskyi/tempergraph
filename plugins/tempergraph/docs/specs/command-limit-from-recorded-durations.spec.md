# Command limit from recorded durations

## Purpose

A command that a gate's check runs can take longer than the gate's limit without being wrong, because the code it verifies grows. This spec owns the seconds a gate's check gives a command beyond the gate's limit, read from the durations that the engine recorded for the same command in runs that had the machine to themselves: the figure it reads, the margin, the ceiling an operator lowers, the move of the check's limit that those seconds need, the numbers and the source that the command's row, the check's record and the pause for a killed command keep, and the reading, before a run, of how close each gate's commands are to the limit. The gate's limit is the value that `check_timeout_s` resolves to ([CLIM-B1](check-time-limit.spec.md), [CLIM-B7](check-time-limit.spec.md)); it is the floor of every command's seconds and stays as it is. The seconds given beyond it are on the settable side of [ADR `overrides-never-change-what-verifies-the-work`](../adr/overrides-never-change-what-verifies-the-work.adr.md), as the limit they follow is: a bound on time that the engine reads from its own rows, which no check, session or file sets, and which changes no criterion, check or verdict (CLRD-B8). The reasons for the design are in [ADR `a-gate-limit-follows-the-recorded-durations-of-its-commands`](../adr/a-gate-limit-follows-the-recorded-durations-of-its-commands.adr.md). Workflow authors, operators and the people who answer a pause for a killed command depend on it.

## Depends on

- `check-contract-and-command-runs.spec.md`: a command's limit and minimum start (CHK-B12); the check worker's end (CHK-B16); the check preview (CHK-B17); a run at the base (CHK-B18)
- `check-time-limit.spec.md`: the gate's limit, its layers and the limit a check, a preview and a run alone run under (CLIM-B1, CLIM-B7)
- `command-turns.spec.md`: a command is long for the turn (TRN-B25); a wait counts against no limit (TRN-B5)
- `commands-left-to-the-gate.spec.md`: what a preview leaves to the gate (LTG-B3); the share (LTG-B4); a command is heavy (LTG-B8)
- `killed-commands.spec.md`: the row of a command (KIL-B2, KIL-B22); the same command (KIL-B7); a killed command pauses the gate (KIL-B4); the check record's reason (KIL-B5); the run alone (KIL-B9); the entries of the pause (KIL-B6); the seconds waited and the overlap (KIL-B18, KIL-B19)
- `outside-command-results.spec.md`: a run a declared outside source answered is no record of the machine's seconds (OCR-B15)
- `run-events.spec.md`: the `check` record (EVT-B12)
- `run-settings-and-overrides.spec.md`: layers (RST-B22); the config verb (RST-B31); refusals before spend (RST-B32)

## Does not own

- The setting `check_timeout_s`, its range, default and layers, and that setting it changes seconds only: `check-time-limit.spec.md`
- How a command is limited, how its process tree is ended and how the check worker ends: `check-contract-and-command-runs.spec.md`
- When a command is heavy and what a preview leaves to the gate: `commands-left-to-the-gate.spec.md`
- When a command is long for the turn and the wait for it: `command-turns.spec.md`
- The pause for a command killed at its limit, its facts other than the limit and its source (CLRD-B11), and `retry`: `killed-commands.spec.md`
- The order of the layers, the config verb and the refusals before spend: `run-settings-and-overrides.spec.md`

## Behaviours

### CLRD-B1 A command is given the seconds its recorded duration shows it needs

WHEN a command is about to start in a gate's check or a run alone (KIL-B9) and the smaller of 1.25 times its recorded duration (CLRD-B2) and the ceiling (CLRD-B3) times the gate's limit (CLIM-B7) is above the gate's limit THE engine SHALL give the command that smaller number of seconds, counted from its start and not above its own limit when the check names one, in place of the seconds that remain of the gate's limit (CHK-B12).

- GIVEN a gate limit of 100 s and a command whose recorded duration is 90 s WHEN the gate's check starts it THEN it is given 112.5 s, and a run of 110 s finishes and is not ended
- GIVEN the default ceiling, a gate limit of 100 s and a command recorded at 190 s that now hangs and starts a child that outlives it WHEN the gate's check runs THEN the command and its process tree are ended at 200 s and the gate pauses with reason `command_killed` and `limit_s` 200 (KIL-B4)
- GIVEN a command with no recorded run, or one recorded at 70 s, WHEN the gate's check starts it THEN it is given the seconds that remain of the gate's limit

### CLRD-B2 Only runs that finished alone give a command its recorded duration

WHEN the recorded duration of a command is read THE engine SHALL take the longest `duration_s` among the runs of the same argument list in the same folder (KIL-B7), in the workspace or at the base, in the `command_runs.jsonl` of every thread of the workflow in the state root, that finished on the machine ([OCR-B15](outside-command-results.spec.md)), did not wait for the machine's turn and were not overlapped by another run's hold of it (KIL-B18, KIL-B19), and none when no run qualifies.

- GIVEN finished runs of one command of 40 s and 90 s in two threads of the workflow, a run of it killed at its limit of 300 s and a finished run of 400 s in a thread of another workflow WHEN its recorded duration is read THEN it is 90 s
- GIVEN a finished run of 200 s that waited 5 s for the turn, a finished run of 150 s that another run's hold of the turn overlapped and a finished run of 60 s that did neither WHEN the duration is read THEN it is 60 s
- GIVEN a row whose run holds neither `waited_s` nor `overlapped` and finished after 50 s, and a finished run of the same argument list in another folder of 500 s, WHEN the duration is read for the command in the first folder THEN it is 50 s

### CLRD-B3 The ceiling of the seconds given is a run setting

WHEN the settings catalog is read THE engine SHALL hold at scope `run` the key `check_timeout_ceiling`, a number from 1 to 4, default 2, the most seconds a command is given, as a multiple of its gate's limit, which a settings file or a profile sets and the flag layer overrides like every run key (RST-B22).

- GIVEN no layer sets `run.check_timeout_ceiling` WHEN a run starts THEN its value is 2
- GIVEN `--set run.check_timeout_ceiling=0.5` or `=5` WHEN `run --check`, `run` or `resume` is given it THEN each refuses it as `setting_value` before any spend (RST-B32), and `=1` and `=4` are accepted
- GIVEN `--set run.check_timeout_ceiling=1` and a command recorded at 90 s under a gate limit of 100 s WHEN the gate's check starts it THEN it is given the seconds that remain of the gate's limit

### CLRD-B4 The check's limit moves with the seconds given

WHEN a command is given more seconds than remain of the gate's limit THE engine SHALL move the check's limit and the end of its worker (CHK-B16) later by the difference, so that the command is not refused for the seconds that remained (CHK-B12) and nothing ends the check before the command's seconds have passed.

- GIVEN a gate limit of 100 s of which 95 s are used and a command recorded at 90 s WHEN the check asks for it with `min_start_s` 90 THEN it starts and is given 112.5 s, and neither the check nor its worker is ended before they have passed
- GIVEN a command recorded at 90 s that a check runs in the workspace and then at the base (CHK-B18) under a limit of 100 s, each run taking 90 s, WHEN the check runs both THEN each is given 112.5 s, the second starting with 22.5 s of the limit left, and neither is ended
- GIVEN a command that is given the seconds that remain of the gate's limit WHEN it starts THEN the check's limit does not move

### CLRD-B5 A preview gives no seconds beyond the gate's limit

WHEN the check preview (CHK-B17) is about to start a command THE engine SHALL give it no seconds beyond the gate's limit, whatever its recorded duration, and leave it to the gate when LTG-B3 says so.

- GIVEN a gate limit of 100 s, `run.self_check_defer_share` 1 and a command recorded at 90 s WHEN the step's preview asks for it THEN it starts with at most the seconds that remain of the 100 s, and the gate's check gives it 112.5 s
- GIVEN the default share and that command WHEN the step's preview asks for it THEN no process starts and its run is marked `left_to_gate` (LTG-B3)

### CLRD-B6 The row of a command holds its gate, both limits and what the longer was read from

WHEN the engine writes the row of a command (KIL-B2, KIL-B22) that a gate's check, its preview or a run alone ran THE engine SHALL give the row the `unit` of the gate and its run `gate_limit_s`, the gate's limit, and `limit_read_from_s`, the recorded duration (CLRD-B2) that a `limit_s` above the gate's limit was read from, null when `limit_s` is not above it.

- GIVEN a gate `code` with a limit of 100 s and a command given 112.5 s because it was recorded at 90 s WHEN its row is read THEN the row holds `unit` `code` and its run holds `limit_s` 112.5, `gate_limit_s` 100 and `limit_read_from_s` 90
- GIVEN a command given the seconds that remain of 100 s WHEN its row is read THEN `gate_limit_s` is 100 and `limit_read_from_s` is null
- GIVEN a command that a step's preview ran WHEN its row is read THEN the row holds the `unit` of the step's gate

### CLRD-B7 The check's record lists the commands given more than the gate's limit

WHEN the engine writes the `check` record of a check that gave a command more seconds than the gate's limit THE engine SHALL put in it `longer_limits`, one entry for each such command in the order the check ran them, holding `prefix`, `cwd`, `at_base`, `limit_s`, `gate_limit_s` and `limit_read_from_s`, and no argument text (EVT-B12).

- GIVEN a check whose two commands were given 112.5 s and 125 s under a limit of 100 s WHEN its `check` record is read THEN `longer_limits` holds two entries in the order the commands ran, each with both limits and the recorded duration it was read from
- GIVEN a check whose commands were all given the seconds that remain of 100 s WHEN its `check` record is read THEN it has no `longer_limits`
- GIVEN a command given 125 s and killed at them WHEN the gate pauses THEN the `check` record holds `reason` `command_killed` (KIL-B5) and a `longer_limits` entry for the command

### CLRD-B8 A longer limit changes seconds only

WHEN a command is given more seconds than the gate's limit THE engine SHALL run the same check with the same commands and criteria, changing only the seconds, so that a command that fails fails the gate as it does under the gate's limit and a command ended at those seconds pauses the gate whatever the check returns (KIL-B4).

- GIVEN a command recorded at 90 s that exits 1 after 95 s under a gate limit of 100 s and a check that fails that exit WHEN the gate decides THEN the check fails the gate, the command having been given 112.5 s
- GIVEN that command and a check that passes it, the command now hanging, WHEN the gate decides THEN the gate pauses with reason `command_killed`

### CLRD-B9 The share of a command's seconds is read against the gate's limit

WHEN a share of the seconds a command can be given is read to call the command heavy (LTG-B8) or long for the turn (TRN-B25) THE engine SHALL take the smaller of its own limit and the seconds left of the gate's limit (CHK-B12), and none of the seconds that CLRD-B1 gives beyond that limit.

- GIVEN a gate limit of 100 s, `self_check_defer_share` 0.8, `command_turn_short_share` 0.25 and a command recorded at 90 s, which CLRD-B1 gives 112.5 s, WHEN it is about to start THEN it is heavy (90 s is above 80 s) and long (90 s is above 25 s)
- GIVEN the same shares and a command recorded at 70 s WHEN it is about to start THEN it is long and not heavy
- GIVEN `self_check_defer_share` 0.9 and a command recorded at 95 s under a gate limit of 100 s WHEN a step's preview is about to start it THEN it is heavy and the preview leaves it to the gate (LTG-B3)

### CLRD-B10 A person reads before a run how close a gate's commands are to its limit

WHEN `run --check` or `config show` is given for a workflow THE engine SHALL print, for each gate whose check ran a command that a row of the workflow's threads records (CLRD-B6), the gate's limit in force, the longest recorded duration (CLRD-B2) of those commands and, when that duration is above `self_check_defer_share` (LTG-B4) times the limit, a notice that names the gate, changing no exit code.

- GIVEN a gate `code` with a limit of 100 s and rows of other threads that record its check's command finished alone after 70 s and 90 s WHEN `config show` runs for a start THEN it prints `code`, 100 s, 90 s and a notice that names `code`
- GIVEN the same gate whose recorded runs are 70 s only WHEN `run --check` runs THEN it prints 100 s and 70 s and no notice
- GIVEN a gate whose check ran no command that a row records WHEN `config show` runs THEN it prints nothing for the gate

### CLRD-B11 The pause for a killed command names the gate's limit and where the seconds came from

WHEN a gate pauses with reason `command_killed` THE gate SHALL give each entry of the pause's `command_killed` (KIL-B6) `gate_limit_s`, the gate's limit that the command's row holds (CLRD-B6), and `limit_read_from`, the word `learned` when the command's `limit_s` was read from a recorded duration (CLRD-B1), which is when its `limit_read_from_s` (CLRD-B6) is a number, and the word `configured` when it was not.

- GIVEN a gate limit of 100 s set by `--set code.check_timeout_s=100` and a command recorded at 90 s that runs past the seconds it is given WHEN the gate pauses THEN the entry holds `gate_limit_s` 100, `limit_s` 112.5 and `limit_read_from` `learned`
- GIVEN that limit and a command recorded at 70 s, or with no recorded run, that runs past the seconds it is given WHEN the gate pauses THEN the entry holds `gate_limit_s` 100, a `limit_s` of at most 100 and `limit_read_from` `configured`
- GIVEN a gate limit of 100 s and a command recorded at 90 s that waited 60 s for the machine's turn ([TRN-B5](command-turns.spec.md)) and was then killed at the seconds it was given WHEN the gate pauses THEN the entry holds `gate_limit_s` 100, `limit_read_from` `learned`, a `waited_s` of at least 60, a `limit_s` above 100 and an `elapsed_s` that holds none of the wait

## Acceptance criteria

- CLRD-AC1 (CLRD-B1): A fixture command whose rows hold finished runs recorded alone at 0.9 and at 1.1 of its gate's limit finishes without being ended when it next runs alone for 1.2 times its recorded duration, and the gate decides on its exit code; a series of fixture runs that each take a tenth longer than the one before, with no file and no setting changed between them, ends none at a limit; a command recorded at 0.7 of the limit, or with no recorded run, is given the seconds that remain of the limit (CHK-B12); and the run alone that a `retry` makes of a killed fixture command is given the seconds the gate's check gives it (KIL-B9)
- CLRD-AC2 (CLRD-B2): The recorded duration of a fixture command is the longest finished run of its argument list and folder in the threads of the workflow, a run in the workspace or at the base counting alike, and a run killed at its limit, a run that waited for the turn, a run that another run's hold of the turn overlapped, a run in another folder and a run in a thread of another workflow leave the next start of the command with the seconds it had without them, while a row that holds neither `waited_s` nor `overlapped` counts (KIL-B18, KIL-B19)
- CLRD-AC3 (CLRD-B3, CLRD-B1): `run.check_timeout_ceiling` has the value 2 when no layer sets it and is refused `setting_value` before any spend at 0.5 and at 5, while 1 and 4 are accepted (RST-B32); a fixture command that hangs and starts a child that outlives it, with a recorded duration of at least four fifths of the ceiling's seconds, is ended with its process tree at the ceiling times the gate's limit and pauses the gate with reason `command_killed` and `limit_s` equal to those seconds (KIL-B4); and the same command is ended at the gate's limit under `--set run.check_timeout_ceiling=1` and when no run of it is recorded
- CLRD-AC4 (CLRD-B4): A fixture check that has used 95 s of a limit of 100 s starts a command recorded at 90 s with `min_start_s` 90 and gives it 112.5 s; a fixture check that runs a command recorded at 90 s in the workspace and then at the base (CHK-B18), each run taking 90 s, ends neither run nor its worker (CHK-B16) before the second run ends; and a command given the seconds that remain moves neither
- CLRD-AC5 (CLRD-B5): The preview of a fixture step whose check asks for a command recorded at 0.9 of the gate's limit starts it under `run.self_check_defer_share` 1 with no more than the seconds that remain of the limit, leaves it to the gate under the default share (LTG-B3), and the gate's check gives it 1.125 times the limit
- CLRD-AC6 (CLRD-B6, CLRD-B7): The row of a fixture command given 1.125 times its gate's limit holds the gate's `unit` and a run with `limit_s`, `gate_limit_s` and `limit_read_from_s`, the row of one given the seconds that remain holds `limit_read_from_s` null, the row of a command a preview ran holds the preview's gate, and the `check` record of a fixture check with two commands given more than the gate's limit holds `longer_limits` with two entries in the order they ran and no argument text, with `reason` `command_killed` when one was killed (KIL-B5, EVT-B12), and holds no `longer_limits` when none was given more
- CLRD-AC7 (CLRD-B8): A fixture command given 1.125 times the gate's limit that exits 1 fails the gate of a fixture check that fails that exit, as under the gate's limit, and a fixture command that hangs pauses the gate with reason `command_killed` whatever the check returns (KIL-B4)
- CLRD-AC8 (CLRD-B9): A fixture command recorded at 0.9 of the gate's limit is heavy under `self_check_defer_share` 0.8 and long under `command_turn_short_share` 0.25, one recorded at 0.7 is long and not heavy, and under the share 0.9 a command recorded at 0.95 of the limit is heavy and its preview leaves it to the gate, each share read against the gate's limit and not against the seconds the command is given (LTG-B8, TRN-B25, LTG-B3)
- CLRD-AC9 (CLRD-B10): `config show` and `run --check` of a fixture workflow whose other threads hold finished runs recorded alone at 0.9 of a gate's limit print the gate, its limit in force, the longest recorded duration and a notice that names the gate before any thread of the new run exists, print no notice for a gate whose longest is 0.7 of its limit, print nothing for a gate whose check ran no recorded command, create no file under the state root and keep their exit code (RST-B31, LTG-B4)
- CLRD-AC10 (CLRD-B11): The pause of a fixture gate whose `check_timeout_s` is set to 100 s by `--set`, with a command recorded at 90 s that runs past its seconds, holds an entry with `gate_limit_s` 100, `limit_s` 112.5 and `limit_read_from` `learned`; the entry of a command recorded at 70 s, or with no recorded run, holds `limit_read_from` `configured` and a `limit_s` of at most 100; the entry of a fixture command recorded at 90 s that waited for the machine's turn ([TRN-B5](command-turns.spec.md)) holds `learned`, a `waited_s` of its wait, a `limit_s` above 100 and an `elapsed_s` without the wait; and no entry holds the command's arguments (KIL-B6)
