# Time limit of a gate's check

## Purpose

The seconds that a gate's check may take as a whole are a limit that a workflow declares and that an operator may set for one run, so that a command that takes long gets the time it needs at every gate, the gate the engine builds for the outcome included, with no change to what the check runs or requires. This spec owns the setting that holds the limit, its range and default, where its value comes from, the outcome gate's share of it, the rule that setting it changes seconds only, and the limit under which a gate's check, the check preview and the run alone of a killed command run. The limit is on the settable side of [ADR `overrides-never-change-what-verifies-the-work`](../adr/overrides-never-change-what-verifies-the-work.adr.md): like a session's `timeout_s` it bounds time, and that record's assumption that an override cannot make a failing gate pass holds for it, because a command that fails fails at every limit and a command ended at the limit pauses the gate. Workflow authors, operators and the people who answer a pause for a killed command depend on it.

## Depends on

- `check-contract-and-command-runs.spec.md`: a command's limit and the end of its process tree (CHK-B12); the check preview (CHK-B17)
- `command-limit-from-recorded-durations.spec.md`: the seconds a command is given beyond the limit (CLRD-B1)
- `commands-left-to-the-gate.spec.md`: what the check preview prints for a command it killed (LTG-B5)
- `contracts.spec.md`: the gate's fields (CON-B7)
- `killed-commands.spec.md`: a killed command pauses the gate (KIL-B4); `retry` runs it alone (KIL-B9)
- `run-outcome.spec.md`: the outcome file (OUT-B8); the outcome gate (OUT-B15)
- `run-settings-and-overrides.spec.md`: layers (RST-B22); snapshot and resume (RST-B26); the config verb (RST-B31); show equals run (RST-B9); refusals before spend (RST-B32); what is not a setting (RST-B5)
- `workflow-model.spec.md`: refusals at validation (WFM-B10)

## Does not own

- How a command is limited and ended, and the check worker's end at the limit plus 30 seconds: `check-contract-and-command-runs.spec.md`
- The pause for a command killed at its limit, its facts and `retry`: `killed-commands.spec.md`
- The seconds a command waits for the machine's turn, which count against no limit: `command-turns.spec.md`
- The seconds a command is given beyond the limit, read from its recorded durations, and the ceiling of them: `command-limit-from-recorded-durations.spec.md`
- A session's or a script's `timeout_s`, the order of the layers, the config verb and the refusals before spend: `run-settings-and-overrides.spec.md`

## Behaviours

### CLIM-B1 The check limit is a setting of the unit

WHEN the settings catalog is read THE engine SHALL hold at scope `<unit>` the key `check_timeout_s`, a whole number of seconds from 1 to 14,400, default 1,800, the limit of the whole of that unit's gate check, valid for a unit whose gate declares a check, which a settings file or a profile sets and the flag layer overrides like every unit key ([RST-B22](run-settings-and-overrides.spec.md)).

- GIVEN a gate that declares 3,600 and `--set code.check_timeout_s=7200` WHEN `config show` runs ([RST-B31](run-settings-and-overrides.spec.md)) THEN the row of the key shows 7200 from `flag` and the gate's 3,600 as shadowed
- GIVEN `--set code.check_timeout_s=14401` WHEN `run --check`, `run` or `resume` is given it THEN each refuses it as `setting_value` before any spend ([RST-B32](run-settings-and-overrides.spec.md)), and `--set code.check_timeout_s=14400` is accepted
- GIVEN a unit whose gate declares no check WHEN `--set review.check_timeout_s=60` is validated THEN it is refused `setting_not_for_kind`

### CLIM-B2 A gate declares its limit

WHEN a workflow declares `check_timeout_s` on a gate ([CON-B7](contracts.spec.md)) THE engine SHALL take it as the value of that unit's key on the layer `workflow:unit`, below every layer that a person sets ([RST-B22](run-settings-and-overrides.spec.md)).

- GIVEN a gate that declares 3,600 and no other layer that sets the key WHEN `config show` runs THEN the row shows 3,600 from `workflow:unit`
- GIVEN that gate and a user settings file whose `overrides` entry sets `code.check_timeout_s` to 600 WHEN `config show` runs THEN the row shows 600 from `user:overrides` and 3,600 as shadowed

### CLIM-B3 A declared limit outside the range is refused

WHEN a gate or `outcome.json` declares a `check_timeout_s` that is not a whole number from 1 to 14,400 THE engine SHALL refuse the workflow at validation, before any spend ([WFM-B10](workflow-model.spec.md)).

- GIVEN a gate that declares 14,401 WHEN the workflow is validated THEN it is refused, and a gate that declares 14,400 validates
- GIVEN an `outcome.json` that holds `check_timeout_s` 14,401 WHEN the package is validated THEN it is refused
- GIVEN a gate that declares 0 WHEN the workflow is validated THEN it is refused

### CLIM-B4 The outcome gate has the key

WHEN the engine builds the outcome gate of a workflow ([OUT-B15](run-outcome.spec.md)) THE engine SHALL give its unit `outcome` the key of CLIM-B1, whose value on the layer `workflow:unit` is the optional `check_timeout_s` of `outcome.json` ([OUT-B8](run-outcome.spec.md)), the key being 1,800 when neither the file nor another layer sets it.

- GIVEN an `outcome.json` that holds `check_timeout_s` 3,600 and no other layer that sets the key WHEN `config show` runs THEN the row `outcome.check_timeout_s` shows 3,600 from `workflow:unit`
- GIVEN that file and `--set outcome.check_timeout_s=7200` WHEN `config show` runs THEN the row shows 7200 from `flag`
- GIVEN an `outcome.json` that holds no `check_timeout_s` and no layer that sets the key WHEN the outcome gate's check runs THEN it is bound by 1,800 seconds

### CLIM-B5 Setting the limit changes seconds only

WHEN the limit of a gate's check is set on any layer THE engine SHALL run the same check with the same commands and criteria, changing only the seconds, so that a command that fails fails the gate at every limit and a command ended at the limit pauses the gate whatever the check returns ([KIL-B4](killed-commands.spec.md)).

- GIVEN a command that exits 1, a check that fails that exit and a limit of 14,400 WHEN the gate decides THEN the check fails the gate as it does under 1,800
- GIVEN a command that runs for 5 s, a check that passes it and `--set code.check_timeout_s=2` WHEN the gate's check runs THEN the gate pauses with reason `command_killed`, and under `--set code.check_timeout_s=60` the same check passes it
- GIVEN `--set code.check=…` or `--set code.criteria=…` WHEN validated THEN each is refused `not_a_setting` ([RST-B5](run-settings-and-overrides.spec.md)) while `--set code.check_timeout_s=60` is accepted

### CLIM-B6 A step session cannot change the limit

WHEN a step session writes files, a settings file among them, THE engine SHALL run every later check of the thread under the limit that the settings of the thread's latest start or resume resolve to ([RST-B26](run-settings-and-overrides.spec.md)), whatever the session wrote.

- GIVEN a gate that declares 3,600 and a step whose session writes a settings file entry that sets `code.check_timeout_s` to 60 WHEN the unit's check runs THEN its limit is 3,600
- GIVEN that thread paused and resumed without `--reload-settings` WHEN its next check runs THEN its limit is 3,600
- GIVEN the same pause and a resume with `--reload-settings` WHEN its next check runs THEN its limit is 60, a person having asked for the files to be read

### CLIM-B7 A check, its preview and a run alone run under the limit in force

WHEN a gate's check, the check preview of its step ([CHK-B17](check-contract-and-command-runs.spec.md)) or the run alone of a command killed in it ([KIL-B9](killed-commands.spec.md)) runs THE engine SHALL bound it by the value that the gate's key resolves to in the start or resume of the thread that runs it, a command of the check or of the run alone being given more seconds only as [CLRD-B1](command-limit-from-recorded-durations.spec.md) says.

- GIVEN a gate whose limit is 2 s by `--set` and a check that runs a command that sleeps for 30 s WHEN the gate's check runs THEN the command and its process tree are ended at 2 s and the gate pauses with reason `command_killed` and `limit_s` 2 ([CHK-B12](check-contract-and-command-runs.spec.md))
- GIVEN that limit WHEN the step's preview runs the same check THEN it prints the command as not finished with 2 s given ([LTG-B5](commands-left-to-the-gate.spec.md))
- GIVEN a pause for a command killed at 2 s WHEN `resume` answers `retry` with `--set code.check_timeout_s=60` THEN the command runs alone and its row holds `limit_s` 60
- GIVEN that limit WHEN the prompt of a step with the preview is rendered THEN its limits section states the 2 s ([PRM-B18](prompt-rendering.spec.md))

## Acceptance criteria

- CLIM-AC1 (CLIM-B1): On a fixture workflow, `config show` prints the value, layer and `ref` of `code.check_timeout_s` for a settings file, a profile and `--set`, the flag winning over the profile and the profile over the file, with the lower values shadowed ([RST-B22](run-settings-and-overrides.spec.md), [RST-B31](run-settings-and-overrides.spec.md)), and `run --check` with the same options reports the same `settings_digest` ([RST-B9](run-settings-and-overrides.spec.md)); the limit is 1,800 when no layer sets it; a unit whose gate declares no check refuses the key `setting_not_for_kind`; and 0, 1.5 and 14,401 are refused `setting_value` by `run --check`, `run` and `resume` before any file is created under the state root while 1 and 14,400 are accepted ([RST-B32](run-settings-and-overrides.spec.md))
- CLIM-AC2 (CLIM-B2, CLIM-B3): A fixture gate that declares 3,600 shows 3,600 from `workflow:unit` and loses to a settings file, a profile and the flag; a fixture gate that declares 0 or 14,401, and a fixture `outcome.json` that holds 14,401, are refused at validation, while 1 and 14,400 validate ([WFM-B10](workflow-model.spec.md))
- CLIM-AC3 (CLIM-B4): A fixture workflow whose `outcome.json` holds `check_timeout_s` 3,600 shows `outcome.check_timeout_s` 3,600 from `workflow:unit` and 7200 from `flag` under `--set`, one whose file holds none runs the outcome gate's check under 1,800 s, and a fixture outcome check whose command takes 4 s is ended at 2 s and pauses the outcome gate with reason `command_killed` when the file sets 2, and finishes when `--set outcome.check_timeout_s=60` is given ([OUT-B8](run-outcome.spec.md), [OUT-B15](run-outcome.spec.md))
- CLIM-AC4 (CLIM-B5): A fixture command that exits 1 fails the gate of a fixture check under limits of 1,800 and 14,400, a fixture command that takes 4 s pauses the gate with reason `command_killed` under a limit of 2 s and passes it under 60 s with the same check ([KIL-B4](killed-commands.spec.md)), and `--set code.check=…` and `--set code.criteria=…` are refused `not_a_setting` before any file is created under the state root ([RST-B5](run-settings-and-overrides.spec.md))
- CLIM-AC5 (CLIM-B6): A fixture step session that writes a settings file entry for the key leaves the limit of the unit's next check as it was resolved, also after a resume without `--reload-settings`, and a resume with `--reload-settings` reads the entry ([RST-B26](run-settings-and-overrides.spec.md))
- CLIM-AC6 (CLIM-B7, CLIM-B1, CLIM-B2, CLIM-B4): A fixture command that hangs and starts a child that outlives it, with the limit set by the gate's declaration, by `outcome.json`, by a settings file, by a profile and by the flag, is ended with its process tree at that limit by the gate's check, which pauses with reason `command_killed` and `limit_s` equal to it ([CHK-B12](check-contract-and-command-runs.spec.md)); the preview prints the command as not finished with that limit as the seconds given ([LTG-B5](commands-left-to-the-gate.spec.md)); a `retry` answered with `--set` of another limit runs the command alone with that limit as `limit_s` ([KIL-B9](killed-commands.spec.md)); and a thread started with `--set` of the key and resumed with no override runs its next check under the limit it was started with ([RST-B26](run-settings-and-overrides.spec.md))
