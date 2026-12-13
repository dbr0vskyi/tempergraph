# Command run reuse

## Purpose

A gate's check can ask for the same command more than once: in a preview and at the gate, in a later attempt, in the check of a later unit. The engine keeps the command runs of each thread and answers a call from an earlier run when nothing the command's result rests on has changed, so that the call starts no process. This spec owns what makes two calls in the workspace the same: the key, the content of the tree it names and the paths a call may leave out of the question "has the tree changed". It also owns what the stored row and the `check` record say of it: the paths left out and, for each command a check asked for, whether it ran, was reused or was killed and which paths were laid over its base checkout, with the count and a digest of the list. When a stored run is returned, which runs are stored and the key of a run at the base commit are [CHK-B13 and CHK-B20](check-contract-and-command-runs.spec.md). The reasons are in the [decision on the tree's content](../adr/a-stored-command-run-is-keyed-on-the-trees-content.adr.md) and the [decision that widens it](../adr/a-stored-command-run-leaves-out-the-paths-a-check-names.adr.md). Workflow authors, who choose which commands a check asks to reuse, and the people who read what a check ran depend on it.

## Depends on

- `check-contract-and-command-runs.spec.md`: the context's `run` and its arguments (CHK-B10)
- `command-run-environment.spec.md`: a run is reused only with the same python path (CRE-B6)
- `command-run-overlay.spec.md`: the paths an overlay names (CRO-B1)
- `commands-left-to-the-gate.spec.md`: the words a preview counts its commands by (LTG-B7)
- `killed-commands.spec.md`: a command killed at its limit (KIL-B1); the run in a row (KIL-B2)
- `run-events.spec.md`: the `check` record (EVT-B12)
- `workspace-and-concurrency.spec.md`: the state root (WSP-B15)

## Does not own

- When a stored run is returned, which runs are stored and the key of a run at the base commit: `check-contract-and-command-runs.spec.md`
- The files a call lays over the base checkout and the key of a run that has them: `command-run-overlay.spec.md`
- The row of a command killed at its limit and the rows that are never reused: `killed-commands.spec.md`
- The counts of the commands of a preview call, on its `self_check` record: `commands-left-to-the-gate.spec.md`
- How the stop document shows a check's commands: `stop-document.spec.md`
- How the run detail document shows a check's commands: `run-detail-document.spec.md`

## Behaviours

### CRR-B1 The key of a run in the workspace

WHEN `run` is called with `reuse=True` and `at_base=False` THE engine SHALL make the key of the call a digest of argv, working folder, `python_path` ([CRE-B6](command-run-environment.spec.md)), resolved program path, the paths the call leaves out when it names any and the content of the tree (CRR-B2), and of nothing else ([decision](../adr/a-stored-command-run-is-keyed-on-the-trees-content.adr.md), [decision](../adr/a-stored-command-run-leaves-out-the-paths-a-check-names.adr.md)).

- GIVEN a run stored by a call that left out `notes.md` WHEN a call that leaves out no path asks for the same command and `notes.md` is not in the tree THEN the command runs
- GIVEN a run stored by a call that left out `a.md` and `b.md` WHEN a call that leaves out `b.md` and `a.md` asks for the same command and no other file changed THEN the run is returned with `reused: true`
- GIVEN a run stored by a call that left out no path WHEN a call that leaves out no path asks for the same command and no file changed THEN the run is returned with `reused: true`

### CRR-B2 The content of the tree a key names

WHEN the engine makes the key of a run in the workspace THE engine SHALL take as the content of the tree every file git tracks and every untracked file git does not ignore (every file, outside a git repository), outside the state root ([WSP-B15](workspace-and-concurrency.spec.md)) and the paths the call leaves out, each by path, bytes and executable bit.

- GIVEN an earlier run made while files were not yet committed WHEN those files are committed with no other change and the same command runs with `reuse=True` THEN the earlier run is reused
- GIVEN an earlier run WHEN a tracked file changes, or an untracked file that git does not ignore is added or removed, and the same command runs with `reuse=True` THEN it runs

### CRR-B3 A call leaves out the paths it names

WHEN `run` ([CHK-B10](check-contract-and-command-runs.spec.md)) is called with `reuse=True`, `at_base=False` and `leave_out`, paths relative to the workspace and not to the command's folder, THE engine SHALL leave out of the content of the tree every file at those paths, each path taken literally and matched by whole path components, so that a path that names a folder stands for every file under it and a path that names no file leaves out none.

- GIVEN a run stored with `notes.md` left out WHEN `notes.md` holds other bytes, no other file changed and the same call is made THEN the run is returned with `reused: true`
- GIVEN a run stored with the folder `gen` left out WHEN a file under `gen` is added and the same call is made THEN the run is returned with `reused: true`
- GIVEN a run stored with the folder `gen` left out WHEN a file under a folder `gen2` is added and the same call is made THEN the command runs

### CRR-B4 The row states the paths left out

WHEN the engine writes a command's run in a row of `command_runs.jsonl` for a call that left out paths ([KIL-B2](killed-commands.spec.md)) THE engine SHALL give the run `left_out`, the paths the call named, each once and in sorted order.

- GIVEN a call that left out `b.md`, `a.md` and `b.md` WHEN its command finishes THEN the run in its row has `left_out` `a.md`, `b.md`
- GIVEN a call that left out no path WHEN its command finishes THEN the run in its row has no `left_out`
- GIVEN a call that left out `notes.md` WHEN its command is killed at its limit THEN the run in its row has `left_out` `notes.md`

### CRR-B5 The state of a command

WHEN a check asks for a command THE engine SHALL give the command the state `killed` when its run reads `timed_out: true` ([KIL-B1](killed-commands.spec.md)), else `reused` when it reads `reused: true`, else `not_started` when it reads `not_started: true`, else `run`; `run`, `reused` and `killed` are the words that [LTG-B7](commands-left-to-the-gate.spec.md) counts a preview's commands by.

- GIVEN a command that started and finished and a command killed at its limit WHEN the check's record is written THEN their entries hold the states `run` and `killed`
- GIVEN a command answered from an earlier run WHEN the check's record is written THEN its entry holds the state `reused`
- GIVEN a command that did not start for lack of time WHEN the check's record is written THEN its entry holds the state `not_started`

### CRR-B6 The check record lists the commands a check asked for

WHEN the engine writes the `check` record of a check that asked for at least one command ([EVT-B12](run-events.spec.md)) THE engine SHALL put in it `commands`, one entry for each command in the order asked, holding its `state` (CRR-B5), the `prefix` and `cwd` of its run, its `at_base`, `left_out` when its call left out paths and `overlay` when it named an overlay ([CRO-B1](command-run-overlay.spec.md)), each the paths named once in sorted order, and no argument text or file content.

- GIVEN a check that asked for two commands, the second answered from an earlier run WHEN its record is written THEN `commands` holds two entries in that order, with the states `run` and `reused`, each with its prefix, folder and `at_base`
- GIVEN a call that left out `notes.md`, a call at the base that named the overlay `b.py`, `a.py` and `b.py`, and a call that named neither WHEN the record is written THEN the first entry holds `left_out` `notes.md`, the second holds `overlay` `a.py`, `b.py` and the third holds neither
- GIVEN a check that asked for no command WHEN its record is written THEN the record has no `commands`

### CRR-B7 The check record counts the commands and digests their list

WHEN the engine writes the `check` record of a check that asked for at least one command THE engine SHALL put in it `command_count`, the number of commands asked for, and `command_digest`, a digest of the list of the commands' argument lists, folders, Python paths and places (the workspace or the base) in the order asked, the same for the same list whatever the states of its commands and different for a list that differs in a command, in order or in length.

- GIVEN two checks that asked for the same two commands, the first starting both and the second answered from earlier runs WHEN their records are written THEN `command_count` is 2 in both and `command_digest` is the same
- GIVEN two checks whose lists differ in one argument of one command WHEN their records are written THEN their `command_digest` values differ
- GIVEN two checks that asked for the same two commands in the other order WHEN their records are written THEN their `command_digest` values differ

## Acceptance criteria

- CRR-AC1 (CRR-B1, CRR-B2): A fixture command that counts its starts and is asked for with `reuse=True` in a scratch git repository starts once while its tree is unchanged, also after its files are committed, and starts when a tracked file changes or an untracked file that git does not ignore is added or removed, when a call leaves out paths that the call which stored the run did not, and when a call leaves out none after one that left some out (real runs, offline)
- CRR-AC2 (CRR-B3): With `leave_out` naming a file and a folder, a fixture command that counts its starts is not started when only files at those paths are changed or added, and is started when a file outside them changes, is added or is removed, or when a file is added to a folder whose name only begins with a left-out folder's name (a scratch git repository, real runs, offline)
- CRR-AC3 (CRR-B4): The row of a fixture command run with `leave_out` holds `left_out` with the paths each once in sorted order, also when the command was killed at its limit, and the row of a command run with no `leave_out` holds no `left_out`
- CRR-AC4 (CRR-B5, CRR-B6, CRR-B7): The `check` record of a fixture check that asks for a command that finishes, one answered from an earlier run, one killed at its limit and one that does not start holds four entries in that order with the states `run`, `reused`, `killed` and `not_started`, `command_count` 4 and a `command_digest` that is the same for a second check that asks for the same four commands and different for a check that asks for another list, and no field it adds holds argument text; the record of a check that asks for no command holds none of the three
- CRR-AC5 (CRR-B6): The `check` record of a fixture check that asks for a command at the base with an overlay of two files named in the other order and once repeated, for the same command answered from that run and for it with no overlay holds `overlay` with the two paths each once in sorted order in its first two entries and none in its third, and no entry holds the content of a file
