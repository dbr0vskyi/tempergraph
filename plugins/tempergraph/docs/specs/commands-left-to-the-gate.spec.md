# Commands left to the gate

## Purpose

A step may run its gate's own check from inside its attempt, the check preview, under the check's one limit ([CHK-B17](check-contract-and-command-runs.spec.md)). A command that cannot finish inside that limit would hold the session until the limit passes. This spec owns what the preview does with such a command: it does not start a command that a kill earlier in the visit or the thread's records show will not finish, it marks the run of a command it did not start so that a check can report it without a failure, it prints each command it did not finish with the facts that tell why, and the gate's own check, which starts every command it asks for, runs it. In a preview these rules come before the start of a command (CHK-B12): a command left to the gate is not started although a rule of reuse (CHK-B13, KIL-B3) would start it. A run at the base is left only for lack of time or while another run holds the machine's turn ([TRN-B16](command-turns.spec.md)), and CHK-B20 says when it starts. It also owns when a command is heavy (LTG-B8), the run setting for the share of the seconds above which a finished run makes a command heavy, and the counts of commands and the failed criteria that a preview call's record holds. Workflow authors, operators and the sessions that preview depend on it.

## Depends on

- `budgets-and-failures.spec.md`: the visit of a unit (BUD-B3)
- `check-contract-and-command-runs.spec.md`: the check preview and its record (CHK-B17); a command's limit, its minimum start and the seconds left of the check's limit (CHK-B12); reuse of a run (CHK-B13); what a check returns (CHK-B14); a check worker ended at its limit (CHK-B15); the criteria a check record names as failed (CHK-B26)
- `command-limit-from-recorded-durations.spec.md`: the seconds a command is given beyond the gate's limit, which a share is never read against (CLRD-B9)
- `command-turns.spec.md`: what the preview does while another run holds the machine's turn (TRN-B16); when a command is long for the turn (TRN-B25)
- `killed-commands.spec.md`: a killed command's row and run (KIL-B1, KIL-B2); a killed row is never reused (KIL-B3); a check result that holds a killed command pauses the gate (KIL-B4); the last finished duration of a command (KIL-B7)
- `observability-and-cost.spec.md`: the `self_check` record kind (OBS-B7)
- `run-settings-and-overrides.spec.md`: layers (RST-B22); the config verb and its rows (RST-B31, RST-B9, RST-B27); refusals before spend (RST-B32)

## Does not own

- The preview command, its ticket, its call limit and the fields of its record that are not named here: `check-contract-and-command-runs.spec.md`
- A command run at the base: when it starts and when its run is reused: `check-contract-and-command-runs.spec.md`
- A killed command's row, its pause and `retry`: `killed-commands.spec.md`
- The sentence that tells a session what left to the gate means: `prompt-rendering.spec.md`
- Which commands take the machine's turn and when a command is long for it: `command-turns.spec.md`

## Behaviours

### LTG-B1 A command the preview does not start is marked as left to the gate

WHEN a check asks the check preview for a command and the preview does not start it, for lack of time (CHK-B12), under LTG-B2 or LTG-B3 or because another run holds the machine's turn or waits for it ([TRN-B16](command-turns.spec.md)), THE preview SHALL return its run as not started and marked `left_to_gate`, holding the command's prefix and folder and, as `limit_s`, the seconds the preview can give it, the smaller of the command's own limit and the seconds left of the check's limit.

- GIVEN a command that a check asks for with `min_start_s` 10 while 3 s of the check's limit are left WHEN the preview is asked THEN no process starts and the run is not started, marked `left_to_gate`, with `limit_s` 3
- GIVEN a command asked for with its own limit of 60 s while 500 s of the check's limit are left, which LTG-B3 leaves to the gate, WHEN the preview is asked THEN the run is marked `left_to_gate` with `limit_s` 60 and the thread's `command_runs.jsonl` holds no row for it
- GIVEN a check that returns a `maybe` finding for a run marked `left_to_gate` and a passing finding for every other requirement WHEN the preview prints THEN its result is `MAYBE` and no failing finding is counted (CHK-B14)

### LTG-B2 A command a preview killed is left to the gate for the rest of the visit

WHEN a preview has killed a command at its limit THE preview SHALL leave the same command (KIL-B7) to the gate in every later preview of the same visit (BUD-B3) of the same unit and item that would start it in the workspace, whatever a later record of the command says.

- GIVEN a preview that killed a command at its limit WHEN a second preview of the same attempt asks for it THEN no process starts for it and its run is marked `left_to_gate`
- GIVEN that command finished at the gate after 10 s under a limit of 100 s WHEN a preview of the next attempt of the same visit asks for it THEN its run is marked `left_to_gate`
- GIVEN the next visit of the unit, a latest recorded run of the command that finished after 10 s and the default share WHEN a preview asks for it THEN it starts

### LTG-B3 A command whose latest record shows it will not finish is left to the gate

WHEN the check preview would start a command in the workspace, with no earlier run to answer the call (CHK-B13), and the command is heavy (LTG-B8), THE preview SHALL leave the command to the gate.

- GIVEN a command whose latest recorded run was killed at the base at its limit WHEN a preview asks for it in the workspace THEN no process starts and its run is marked `left_to_gate`
- GIVEN a share of 0.5, a latest recorded run of the command that finished after 60 s and 100 s that the preview can give it WHEN the preview asks for it THEN no process starts and its run is marked `left_to_gate`
- GIVEN the same share, the same 100 s and a latest recorded run that finished after 50 s WHEN the preview asks for it while no other run holds the machine's turn ([TRN-B16](command-turns.spec.md)) THEN it starts

### LTG-B4 The share is a run setting

WHEN the settings catalog is read THE engine SHALL hold at scope `run` the key `self_check_defer_share`, a number above 0 and at most 1, default 0.8, which a settings file or a profile sets and the flag layer overrides like every run key (RST-B22).

- GIVEN no flag, profile or settings file sets `run.self_check_defer_share` WHEN `config show` runs (RST-B31) THEN it prints no row for the key, as for every key that no layer above `engine` sets (RST-B9, RST-B27), and the key's value is its default, 0.8
- GIVEN a settings file that sets `run.self_check_defer_share` to 0.5 WHEN `config show` runs THEN the row shows 0.5 and the layer of that file's entry
- GIVEN `--set run.self_check_defer_share=0` WHEN `run --check`, `run` or `resume` is given it THEN each refuses it as `setting_value` before any spend (RST-B32), and `--set run.self_check_defer_share=1` is accepted

### LTG-B5 A command the preview did not finish is printed with its facts

WHEN a preview's check result holds a command killed at its limit or left to the gate THE preview SHALL print it apart from the findings as not finished, left to the gate (the words [PRM-B15](prompt-rendering.spec.md) uses for it) and run by the gate, with its declared prefix, its folder, the seconds it was given, the seconds it ran, the duration of the last finished run recorded for the same command (KIL-B7) or the words `none recorded`, and for a command left on a record the seconds that recorded run ran, never its argument text.

- GIVEN `cd sub && make test -j 4` under the declared prefix `make test`, a limit of 100 s, killed after it ran 100 s, and a finished run of 40 s recorded WHEN the preview prints THEN its lines hold `make test`, `sub`, 100 s given, 100 s ran and 40 s last finished, say that the gate runs it, and no line holds `-j 4`
- GIVEN a command left to the gate because its latest recorded run was killed after it ran 100 s, with no finished run recorded WHEN the preview prints THEN its lines hold 0 s ran, `none recorded` and the 100 s of that recorded run
- GIVEN a check worker ended at its limit, so that the result holds no run, WHEN the preview prints THEN it prints the FAIL that CHK-B15 records and no line of a not-finished command

### LTG-B6 The gate starts a command a preview did not finish

WHEN a gate's check asks for a command that a preview killed at its limit or left to the gate THE gate's check SHALL start it, once for each call that asks for it, under the gate's own limit (CHK-B12) and its rules for reuse (CHK-B13) and for a kill (KIL-B4), whatever the thread's records say of the command.

- GIVEN a command that a preview left to the gate WHEN the gate's check asks for it once THEN one process starts for it and its run is not marked `left_to_gate`
- GIVEN a command that a preview killed at its limit WHEN the gate's check asks for it with reuse THEN it starts, its killed row not being reused (KIL-B3)
- GIVEN that command killed at the gate's limit WHEN the gate decides THEN it pauses with reason `command_killed` (KIL-B4)

### LTG-B7 The record of a preview call holds the counts of its commands

WHEN the engine writes the `self_check` record of a preview call (CHK-B17, OBS-B7) THE engine SHALL put in it `findings`, the numbers of the call's findings with status `pass`, `fail` and `maybe`, `duration_s`, the seconds the call took, and `commands`, the numbers of commands the call started and did not kill at their limit (`run`), answered from an earlier run (`reused`), killed at their limit (`killed`) and left to the gate (`left_to_gate`).

- GIVEN a call whose check asked for four commands, one that started and finished, one answered from an earlier run, one killed at its limit and one left to the gate WHEN its record is written THEN `commands` holds `run` 1, `reused` 1, `killed` 1 and `left_to_gate` 1
- GIVEN a call whose check asked for no command WHEN its record is written THEN each of the four numbers of `commands` is 0
- GIVEN a call whose check returned two passing findings and one failing finding WHEN its record is written THEN `findings` holds `pass` 2, `fail` 1 and `maybe` 0

### LTG-B8 A command whose latest run shows it will not finish is heavy

WHEN a command is about to start THE engine SHALL call it heavy when the machine's latest run of the same command (KIL-B7) in the thread's `command_runs.jsonl`, in the workspace or at the base, was killed at its limit or finished after running for more seconds than `self_check_defer_share` times the seconds it can be given, the smaller of its own limit and the seconds left of the gate's limit (CHK-B12, CLRD-B9), and call it not heavy otherwise, whether or not it is long for the turn (TRN-B25).

- GIVEN a command whose latest recorded run was killed at its limit WHEN it is about to start THEN it is heavy and a preview leaves it to the gate (LTG-B3)
- GIVEN a share of 0.5 and 100 s that the command can be given WHEN its latest recorded run finished after 60 s THEN it is heavy, and when that run finished after 50 s it is not heavy and LTG-B3 does not leave it
- GIVEN a command with no run in the thread's records that the repository declares long WHEN it is about to start THEN it is not heavy, and a preview leaves it to the gate only while another run holds the machine's turn or waits for it ([TRN-B16](command-turns.spec.md))

### LTG-B9 The record of a preview call names the criteria that failed

WHEN the engine writes the `self_check` record of a preview call (CHK-B17, OBS-B7) THE engine SHALL put in it `failed`, the criterion ids of the call's findings with status `fail` as [CHK-B26](check-contract-and-command-runs.spec.md) gives them for a check record, and no message, place or fix.

- GIVEN a call whose findings are, in order, a fail of `b`, a fail of `a`, a second fail of `b` and a pass of `c` WHEN its record is written THEN `failed` is `b`, `a`
- GIVEN a call whose result is a pass WHEN its record is written THEN `failed` is an empty list

## Acceptance criteria

- LTG-AC1 (LTG-B1): A fixture check that asks a preview for a command with `min_start_s` above the seconds left, and for a command that LTG-B3 leaves, gets runs that are not started and hold `left_to_gate` true, the command's `prefix` and `cwd` and a `limit_s` equal to the seconds the preview can give it, with no process started and no row of `command_runs.jsonl` for either; and a fixture check that returns a `maybe` finding for such a run and passing findings for every other requirement makes the preview print the result `MAYBE` with no failing finding counted (CHK-B14)
- LTG-AC2 (LTG-B2): A fixture script that sleeps past a limit of 2 s and counts its starts, killed by a first preview, is not started by a second preview of the same attempt, nor by a preview of the next attempt of the same visit after a finished row of it is recorded, and is started once by the gate; a preview of the next visit of the unit starts it when its latest recorded run finished within the share
- LTG-AC3 (LTG-B3): A fixture script that counts its starts is not started by a preview when its latest recorded run was killed at its limit, in the workspace or at the base, or finished after running for more seconds than the share times the seconds the preview can give it, and the gate starts it once; a preview starts it, while no other run holds the machine's turn ([TRN-B16](command-turns.spec.md)), when its latest recorded run finished after running for no more seconds than that, and when it has no record, and a reusable run still answers the call as `reused` (CHK-B13)
- LTG-AC4 (LTG-B4): `run.self_check_defer_share` has the value 0.8 and no row in `config show` when no layer sets it, shows the value and the layer of a settings file that sets it, and is refused as `setting_value` before any spend at 0 and at 1.5 while 1 is accepted (RST-B32)
- LTG-AC5 (LTG-B5): The lines a fixture preview prints for a command killed at its limit, for a command left on a finished record and for a command left on a killed record hold its declared prefix, its folder, the seconds given, the seconds ran, the last finished duration or `none recorded` and, for a left command, the seconds of the recorded run, say that it is left to the gate and that the gate runs it and hold no argument text; a fixture preview whose worker was ended at its limit prints no such line (CHK-B15)
- LTG-AC6 (LTG-B6): The gate's check of a fixture attempt whose preview left a counting script to the gate, and of one whose preview killed it, starts the script once with a run not marked `left_to_gate`, and a fixture gate that kills it at its limit pauses with reason `command_killed` (KIL-B4)
- LTG-AC7 (LTG-B7): The `self_check` record of each call of a fixture step that previews holds `findings` with the numbers of passing, failing and uncertain findings, `duration_s`, and `commands` with `run`, `reused`, `killed` and `left_to_gate` equal to the numbers of runs of those kinds in the call, all 0 for a call that asks for no command (OBS-B7)
- LTG-AC8 (LTG-B8): A fixture thread whose `command_runs.jsonl` holds for a command a latest row that was killed at its limit, a latest row that finished after more seconds than the share times the seconds the command can be given, a latest row that finished within them, or no row, has the command heavy for the first two and not heavy for the last two, shown by a preview that leaves the first two to the gate and starts the last two (LTG-B3); and a command that the repository declares long, with no row, is not heavy, so that a preview starts it with the turn free and leaves it only while another run holds the turn or waits for it ([TRN-B16](command-turns.spec.md))
- LTG-AC9 (LTG-B9): The `self_check` records of a fixture step that previews twice, the first call failing the criteria `b` and `a` and the second passing, hold `failed` `b`, `a` and an empty list, and no record holds the message, place or fix of a finding
