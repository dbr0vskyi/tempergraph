# The conditions and the frequency that a loop report states

## Purpose

A maintainer who cannot reach the reporter's machine tells from a loop report whether a finding comes from the workflow, from the machine's load or from the reporter's configuration, and whether its cause still occurs and how often. This spec states the blocks of an issue's body and of a "seen again" comment that say so: the settings an operator changed and the workspace mode under `## Environment`, the facts of each command ended at its limit and the cause keys of the other causes of the pause under `## Run`, and, for each unit, the sizes of the values its sessions were given, the values that went over their declared size and the rate of the finding's cause on each workflow version under `## Evidence`. Every block is made of fields of the types of the list of report fields, so that no text setting, no argument of a command and no content of a reference leaves the machine, and a block that the thread's records cannot fill reads `not recorded` and holds no report back. Maintainers who triage the loop's reports and the owners of the workflows it reports on depend on it.

## Depends on

- `loop-issues.spec.md`: the sections of a body and of a "seen again" comment (ISS-B2, ISS-B8, ISS-B11) and the segment that `## Run` shows (ISS-B14)
- `loop-report-fields.spec.md`: the types and what each admits (LRF-B3, LRF-B4, LRF-B22); a part the records lack reads not recorded (LRF-B17)
- `run-settings-and-overrides.spec.md`: the layers a setting is read from (RST-B22)
- `run-events.spec.md`: the `settings_resolved` and `workspace` records (EVT-B11, EVT-B15)
- `killed-commands.spec.md`: what the pause for a killed command names (KIL-B6, KIL-B7)
- `step-values-and-template-keys.spec.md`: a value that went over its size and the characters each value of a prompt holds (VAL-B12, VAL-B14)
- `cause-rates-by-version.spec.md`: the rows of a cause's rate (CRV-B6, CRV-B7, CRV-B11, CRV-B14)
- `improvement-proposals.spec.md`: the cluster of a finding (PRP-B12)
- `loop-filing-state.spec.md`: the reasons a report is withheld (LFS-B17)
- `loop-event-reports.spec.md`: the findings of one event that make one report (OEV-B4)
- `security.spec.md`: a string planted in a free-text field stays out of a report (SEC-B2, SEC-B9)

## Does not own

- The sections of a body and of a "seen again" comment, and their order: `loop-issues.spec.md`
- What each type admits and when a part of a report reads not recorded: `loop-report-fields.spec.md`
- Which settings exist, which layer wins and what `settings_resolved` holds: `run-settings-and-overrides.spec.md`
- What the pause for a killed command holds and how its seconds are measured: `killed-commands.spec.md`
- The record of a value that went over its size and of the characters of each value in a prompt: `step-values-and-template-keys.spec.md`
- How the rows of a cause's rate are counted and printed by `improve rates`: `cause-rates-by-version.spec.md`
- The check of each value of a built report: `loop-report-gate.spec.md`

## Behaviours

### LRC-B1 A setting that an operator changed is named

WHEN the loop opens an issue or adds a "seen again" comment for a finding THE loop SHALL write under `## Environment` ([ISS-B8](loop-issues.spec.md)) the key, as an `id`, of each setting of the segment of `## Run` ([ISS-B14](loop-issues.spec.md)) to which a flag, a profile or a settings file gave a value other than the one its workflow declares, or the engine's catalog when its workflow declares none ([RST-B22](run-settings-and-overrides.spec.md)), at most 20, and how many it left out.

- GIVEN a flag that sets the retry budget of unit `a` to 5 where its workflow declares 2 WHEN a finding of the run files THEN `## Environment` lists the key of that setting
- GIVEN a settings file that sets a setting to the value its workflow declares WHEN a finding of the run files THEN `## Environment` does not list it
- GIVEN 25 settings that differ WHEN a finding of the run files THEN `## Environment` lists 20 keys and says that 5 were left out

### LRC-B2 The value of such a setting is written when it is a number, a boolean or a word of a closed list

WHEN the loop writes a setting of LRC-B1 THE loop SHALL write after its key its value, as a `number`, a `flag` or an `enum`, when the value is a number, a boolean or a word of the closed list that the engine's catalog or the run's workflow declares for the setting, and the key alone for any other value, a text, a list or a path.

- GIVEN a retry budget of 5, a boolean setting `true` and a setting of a closed list set to `in_place` WHEN each is written THEN each shows its value after its key
- GIVEN a setting of kind text and a list of command prefixes that each differ WHEN each is written THEN each shows its key and no value

### LRC-B3 The workspace mode is named

WHEN the loop opens an issue or adds a "seen again" comment for a finding THE loop SHALL write under `## Environment` the workspace mode of the run, `in_place` or `worktree`, as an `enum`, from the latest `workspace` record of its run log ([EVT-B15](run-events.spec.md)).

- GIVEN a thread whose latest `workspace` record names the mode `worktree` WHEN a finding of it files THEN `## Environment` shows `worktree`
- GIVEN a thread whose latest `workspace` record names the mode `in_place` WHEN a finding of it files THEN `## Environment` shows `in_place`

### LRC-B4 The seconds of a command ended at its limit are written

WHEN the loop opens an issue or adds a "seen again" comment whose segment of `## Run` ([ISS-B14](loop-issues.spec.md)) ended in a pause with reason `command_killed` THE loop SHALL write under `## Run` ([ISS-B11](loop-issues.spec.md)), for each command that the pause names ([KIL-B6](killed-commands.spec.md)), at most 20, the seconds it was given, the seconds it ran, the seconds of the last run of it that finished and the seconds it waited for the machine's turn, each as a `number`.

- GIVEN a pause for a command that was given 100 s, ran 100.2 s, waited 4 s and whose last finished run took 40 s WHEN a finding of its segment files THEN `## Run` shows 100, 100.2, 40 and 4 for it
- GIVEN a pause for a command of which no run finished WHEN a finding of its segment files THEN the seconds of its last finished run read `not recorded`
- GIVEN a finding of a segment that ended in a pause with another reason WHEN it files THEN `## Run` shows none of these facts

### LRC-B5 Whether another run held the turn, and the declared prefix, are written

WHEN the loop writes the facts of a command that a pause names (LRC-B4) THE loop SHALL write with them whether another run held the machine's turn when the command started or when it was killed ([KIL-B19](killed-commands.spec.md)), as a `flag`, and its declared prefix, as a `tool name`, only when the run's workflow declares that prefix for a unit ([LRF-B22](loop-report-fields.spec.md)).

- GIVEN a command killed under the prefix `make test` that a unit of the workflow declares, while another run held the turn when it started WHEN its facts are written THEN they show `make test` and `true`
- GIVEN a command killed under a prefix that only the repository's `tempergraph.commands.json` declares WHEN its facts are written THEN its prefix reads `not recorded` and its other facts are written

### LRC-B6 The characters of each value a session was given are written

WHEN the loop opens an issue or adds a "seen again" comment for a finding THE loop SHALL write under `## Evidence` ([ISS-B2](loop-issues.spec.md)), for each unit of the report, the characters that the prompts of the step's session and of the judge's session of the unit's latest attempt in the segment of `## Run` held for each key of a value they named ([VAL-B14](step-values-and-template-keys.spec.md)), the key as an `id` and the characters as a `number`, at most 20 keys.

- GIVEN a unit whose step prompt named the values `a` of 120 characters and `b` of 40 and whose judge's prompt named `a` WHEN a finding of it files THEN `## Evidence` shows `a` 120 and `b` 40 for the step and `a` 120 for the judge
- GIVEN a unit whose sessions named 25 values WHEN a finding of it files THEN `## Evidence` shows 20 keys
- GIVEN a unit whose `attempt_start` records hold no `input_chars` WHEN a finding of it files THEN its sizes read `not recorded`

### LRC-B7 The values that went over their declared size are counted

WHEN the loop opens an issue or adds a "seen again" comment for a finding THE loop SHALL write under `## Evidence`, for each unit of the report and each key of a value that went over its declared size in the segment of `## Run` ([VAL-B12](step-values-and-template-keys.spec.md)), at most 20 keys, that size, how many values went over it, how many of them the engine refused and how many it kept whole, each as a `number`.

- GIVEN a unit whose key `a` has a declared size of 100 and went over it three times in the segment, twice refused and once kept whole WHEN a finding of it files THEN `## Evidence` shows `a`, 100, 3, 2 and 1
- GIVEN a unit whose `attempt_start` records hold `input_chars` and none of whose values went over its declared size WHEN a finding of it files THEN `## Evidence` says `none` for it
- GIVEN a unit whose `attempt_start` records hold no `input_chars` WHEN a finding of it files THEN the counts of values over their declared size read `not recorded`

### LRC-B8 The rows of the cause's rate are written for each workflow version

WHEN the loop opens an issue or adds a "seen again" comment for a finding THE loop SHALL write under `## Evidence`, for each unit of the report, one line for each of the last 20 rows that `improve rates` gives for the cluster that holds the finding of that unit, in the order of [CRV-B11](cause-rates-by-version.spec.md) ([PRP-B12](improvement-proposals.spec.md)), holding its workflow version, its occurrences against its denominator and what the denominator counts, and its engine versions.

- GIVEN a cluster whose rows are version `1.0+aa` with 3 occurrences against 40 runs under the engines `0.10.0` and `0.11.0`, and the current version `1.1+bb` with 0 against 12 under `0.12.0` WHEN a finding of it files THEN its lines show both rows with those figures and those engine versions
- GIVEN a cluster with rows for 25 versions WHEN a finding of it files THEN its lines show the last 20 in that order
- GIVEN an issue that holds those lines and a later exit whose finding has the same cluster WHEN the "seen again" comment is added THEN it holds the same lines

### LRC-B9 A row's rate is written only for a version with enough runs

WHEN the loop writes the line of a row (LRC-B8) THE loop SHALL write its rate as a percentage to one decimal place when the row has the number of runs that [CRV-B7](cause-rates-by-version.spec.md) asks for, and its counts alone when it has fewer.

- GIVEN a row of 3 occurrences against a denominator of 40 in a version of 40 runs WHEN its line is written THEN it shows 3, 40 and 7.5%
- GIVEN a row of 2 occurrences against a denominator of 10 in a version of 10 runs WHEN its line is written THEN it shows 2, 10 and 20.0%
- GIVEN a row of 2 occurrences against a denominator of 4 in a version of 4 runs WHEN its line is written THEN it shows 2 and 4 and no rate

### LRC-B10 A row's first and last run are written as times

WHEN the loop writes the line of a row (LRC-B8) THE loop SHALL write on it, as `time` values, the times at which the first and the last run of its version ended ([CRV-B6](cause-rates-by-version.spec.md)), and the thread of neither.

- GIVEN a row whose first run `w/t1` ended at 10:00:00 and whose last run `w/t3` ended at 12:00:00 on one day WHEN its line is written THEN it shows both times and neither `w/t1` nor `w/t3`
- GIVEN a row that counts no run WHEN its line is written THEN it shows no time

### LRC-B11 A fact the records lack reads not recorded and an empty list reads none

WHEN the records of a thread do not hold a fact that a block of this spec states THE loop SHALL write `not recorded` where the fact would stand, and `none` only where the records hold that nothing is to be listed, never zero, `false` or an empty list ([LRF-B17](loop-report-fields.spec.md)).

- GIVEN a thread whose log holds no `settings_resolved` record WHEN a finding of it files THEN its settings read `not recorded`, and for a thread whose record shows no setting that differs they read `none`
- GIVEN a pause whose entry holds neither the seconds waited nor whether another run held the turn WHEN a finding of its segment files THEN each reads `not recorded`, not 0 and not `false`
- GIVEN a finding that no cluster holds, or a cluster that names no unit ([CRV-B14](cause-rates-by-version.spec.md)) WHEN it files THEN its rates read `not recorded`

### LRC-B12 A block that reads not recorded holds no report back

WHEN a block of this spec reads `not recorded` THE loop SHALL send the report, keep it waiting or keep its draft as it would with the block filled, withholding it for none of the reasons of [LFS-B17](loop-filing-state.spec.md) on account of the block.

- GIVEN a thread that predates the records of every block of this spec WHEN a finding of it files THEN the issue opens, each block reads `not recorded` and no report is withheld
- GIVEN an open issue of the cause of such a finding WHEN the finding files THEN the "seen again" comment is added with the same blocks reading `not recorded`

### LRC-B13 No text of a setting, a command or a reference is in a report

WHEN the loop opens an issue or adds a "seen again" comment THE loop SHALL write in no title, label, body or comment a string that a text setting, the arguments of a command or the content of a value or a file that a session was given holds, whatever the field ([SEC-B2](security.spec.md), [SEC-B9](security.spec.md)).

- GIVEN a string planted in a text setting WHEN a finding of the run files THEN the string is in no title, label, body or comment, and the key of the setting stands alone
- GIVEN a string planted in the arguments of a command killed at its limit WHEN a finding of its segment files THEN the string is nowhere and the command's declared prefix is shown
- GIVEN a string planted in the content of a value that a prompt named WHEN a finding of its unit files THEN the string is nowhere and the characters of the value are shown

### LRC-B14 The other causes of the same pause are named

WHEN the loop opens an issue or adds a "seen again" comment for a finding of a segment that ended in a pause ([ISS-B14](loop-issues.spec.md)) THE loop SHALL write under `## Run` the cause key ([ISS-B7](loop-issues.spec.md)), as a `digest`, of each other cause that the same filing files in another report ([OEV-B4](loop-event-reports.spec.md)) for findings of that segment, at most 20, and no other fact of those causes.

- GIVEN a segment that paused with findings of two causes that make two reports and one filing that files both WHEN each issue opens THEN its `## Run` shows the cause key of the other cause and no other fact of it
- GIVEN a segment that paused with findings that all make one report WHEN its issue opens THEN its `## Run` says `none` for the other causes of the pause
- GIVEN a finding of a segment that ended in an exit and not in a pause WHEN it files THEN its `## Run` shows none of these keys

## Acceptance criteria

- LRC-AC1 (LRC-B1, LRC-B2): Against a fake code host, a fixture run whose flags and settings file give a number, a boolean, a word of a closed list, a text and a list of command prefixes values that differ from the declared ones, and one setting a value equal to its declared one, leaves an issue and a "seen again" comment that list the key of each differing setting under `## Environment`, give the value of the number, the boolean and the word only, and list the setting of equal value in neither; 25 differing settings leave 20 keys and the count of the 5 left out
- LRC-AC2 (LRC-B3): Against a fake code host, a fixture thread that ran in a worktree and one that ran in place leave under `## Environment` of an issue and of a "seen again" comment the mode `worktree` and the mode `in_place`
- LRC-AC3 (LRC-B4, LRC-B5): Against a fake code host, a fixture finding of a segment that ended in a pause for a killed command leaves under `## Run` of an issue and of a "seen again" comment the seconds the command was given, ran and waited, the seconds of its last finished run ([KIL-B7](killed-commands.spec.md)) or `not recorded` when none finished, whether another run held the turn, and its prefix as a tool name when a unit of the workflow declares it and `not recorded` when only the repository's `tempergraph.commands.json` does, while a finding of a segment that ended in another pause leaves none of these
- LRC-AC4 (LRC-B6, LRC-B7): Against a fake code host, a fixture unit whose step and judge prompts named values of known sizes leaves under `## Evidence` each key with its characters for the step and for the judge, a value kept whole counted whole, and 20 of 25 keys; a fixture unit whose key went over its declared size three times, twice refused and once kept whole, leaves that key, its size and the numbers 3, 2 and 1; and a unit none of whose values went over its size leaves `none`
- LRC-AC5 (LRC-B8, LRC-B9, LRC-B10): Against a fake code host and a fixture state root, the lines of a fixture cluster's rows under `## Evidence` of an issue and of a "seen again" comment hold for each version its occurrences, its denominator, what it counts, its engine versions and the same counts and the same rate that `improve rates` prints for the cluster, the counts alone for a version of fewer runs than [CRV-B7](cause-rates-by-version.spec.md) asks for, the times its first and last run ended and the thread of neither, and the last 20 of 25 versions
- LRC-AC6 (LRC-B11, LRC-B12): Against a fake code host, a fixture thread that predates each record a block is built from (the settings, the workspace mode, the seconds waited and the turn of a pause entry, the characters of each value, the cluster of the finding) leaves an issue and a "seen again" comment in which each such block reads `not recorded` and never 0, `false` or an empty list, a fixture thread whose records show no setting that differs and no value over its size reads `none` for each, and every report is filed
- LRC-AC7 (LRC-B13): Against a fake code host, a string planted in a fixture text setting, in the arguments of a command killed at its limit and in the content of a value that a prompt named is in no title, label, body or comment of the issue and of the "seen again" comment of the finding, whose blocks hold the key of the setting, the prefix of the command and the characters of the value
- LRC-AC8 (LRC-B14): Against a fake code host, a fixture segment that paused with findings of two causes in two reports, filed in one filing, leaves under `## Run` of the issue of each and of a "seen again" comment the cause key of the other as a digest and no other fact of it, a segment whose findings make one report says `none`, and a finding of a segment that ended in an exit shows no such key
