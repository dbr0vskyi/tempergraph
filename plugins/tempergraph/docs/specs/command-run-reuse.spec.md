# Command run reuse

## Purpose

A gate's check can ask for the same command more than once: in a preview and at the gate, in a later attempt, in the check of a later unit. The engine keeps the command runs of each thread and answers a call from an earlier run when nothing the command's result rests on has changed, so that the call starts no process. This spec owns what makes two calls in the workspace the same: the key, the content of the tree it names and the paths a call may leave out of the question "has the tree changed". It also owns what the stored row and the `check` record say of it: the paths left out and, for each command a check asked for, whether it ran, was reused, was killed or did not run to its end and why, and which paths were laid over its base checkout, with the count and a digest of the list. It also owns what the run a check receives says of whether its command failed. When a stored run is returned, which runs are stored and the key of a run at the base commit are [CHK-B13 and CHK-B20](check-contract-and-command-runs.spec.md). The reasons are in the [decision on the tree's content](../adr/a-stored-command-run-is-keyed-on-the-trees-content.adr.md) and the [decision that widens it](../adr/a-stored-command-run-leaves-out-the-paths-a-check-names.adr.md). Workflow authors, who choose which commands a check asks to reuse, and the people who read what a check ran depend on it.

## Depends on

- `check-contract-and-command-runs.spec.md`: the context's `run` and its arguments (CHK-B10), the refusal of a command text (CHK-B11), a command that is not started for lack of time (CHK-B12), a run at the base that cannot start (CHK-B19)
- `command-run-environment.spec.md`: a run is reused only with the same python path (CRE-B6), the refusal of a python path (CRE-B4)
- `command-run-overlay.spec.md`: the paths an overlay names (CRO-B1), the refusals of an overlay and of an environment that leads into the workspace (CRO-B2, CRO-B8)
- `command-turns.spec.md`: a wait for the machine's turn that ends at its bound (TRN-B7)
- `commands-left-to-the-gate.spec.md`: the words a preview counts its commands by (LTG-B7), a command left to the gate (LTG-B1)
- `killed-commands.spec.md`: a command killed at its limit (KIL-B1); the run in a row (KIL-B2)
- `run-events.spec.md`: the `check` record (EVT-B12)
- `workspace-and-concurrency.spec.md`: the state root (WSP-B15)

## Does not own

- When a stored run is returned, which runs are stored and the key of a run at the base commit: `check-contract-and-command-runs.spec.md`
- The files a call lays over the base checkout, the key of a run that has them and the reasons an overlay or an environment is refused: `command-run-overlay.spec.md`
- The reason a command text is refused and the minimum start time of a command: `check-contract-and-command-runs.spec.md`
- The reason a python path is refused: `command-run-environment.spec.md`
- The row of a command killed at its limit and the rows that are never reused: `killed-commands.spec.md`
- The counts of the commands of a preview call, on its `self_check` record: `commands-left-to-the-gate.spec.md`
- How the stop document shows a check's commands: `stop-document.spec.md`
- How the run detail document shows a check's commands: `run-detail-document.spec.md`
- The fields a run, its row and its entry hold for a command that a declared outside source was asked for or answered: `outside-command-results.spec.md`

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
- GIVEN a run at the base killed at the limit WHEN the same command is asked for after that, with `reuse=True`, THEN it starts and is not `reused` ([CHK-B20](check-contract-and-command-runs.spec.md))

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

### CRR-B8 A refused call is a command of the check

WHEN a call to `run` is refused, for its command text (CHK-B11), its overlay (CRO-B2), its python path (CRE-B4) or its environment at the base (CRO-B8), THE engine SHALL list the call among the check's `commands`, in the order asked and with the state `not_started`, and count it in `command_count`.

- GIVEN a check that asked for a command text that CHK-B11 refuses and then for a command that finished WHEN its record is written THEN `commands` holds two entries in that order, with the states `not_started` and `run`, and `command_count` is 2
- GIVEN a call at the base refused for its overlay WHEN the record is written THEN its entry holds the state `not_started`, `at_base` true and `overlay` with the paths named once in sorted order
- GIVEN a call refused for its python path WHEN the record is written THEN its entry holds the state `not_started`

### CRR-B9 A command whose process cannot be created did not start

WHEN the system cannot create the process of a command, because its program is missing or cannot be executed, THE engine SHALL return its run with `not_started: true`, `finished: false` and no exit code.

- GIVEN a command whose program the machine does not hold WHEN `run` is called THEN the run reads `not_started: true`, `finished: false` and no exit code
- GIVEN the same command WHEN the check's record is written THEN its entry holds the state `not_started`, and a preview counts it in none of `run`, `reused`, `killed` and `left_to_gate` (LTG-B7)

### CRR-B10 An entry names why a command did not run to its end

WHEN the engine writes the entry of a command whose state is `not_started` or `killed` THE engine SHALL give it `reason` by cause: a refusal's own reason (`command refused` for a command text, CHK-B11), `no time left` (CHK-B12), `no base commit`, `folder not in base commit` or `checkout failed` (CHK-B19), `no turn` (TRN-B7), `left to the gate` (LTG-B1), `runner missing` (CRR-B9) or `limit` for a killed command (KIL-B1), and no other word.

- GIVEN a check that asked for a command text that CHK-B11 refuses, a command refused for an overlay path where the workspace holds no file and a command that did not start for lack of time WHEN its record is written THEN the entries hold the reasons `command refused`, `overlay path names no file` and `no time left`
- GIVEN a run at the base with no base commit, one whose folder the base commit lacks and one whose base commit cannot be checked out WHEN the record is written THEN the entries hold the reasons `no base commit`, `folder not in base commit` and `checkout failed`
- GIVEN a command killed at its limit and a command whose program is missing WHEN the record is written THEN the entries hold the reasons `limit` and `runner missing`

### CRR-B11 A run says whether the command failed

WHEN a check asks the run that `run` returned whether the command failed (`ran_and_failed`) THE engine SHALL answer yes only for a run that finished with an exit code other than 0, and no for every other run, a refused call, a command that did not start and a command killed at its limit included.

- GIVEN a command that finished with the exit code 1 and one answered from an earlier run that finished with 1 WHEN a check asks THEN the answer is yes for both
- GIVEN a command that finished with the exit code 0 WHEN a check asks THEN the answer is no
- GIVEN a refused call, a command that did not start and a command killed at its limit WHEN a check asks THEN the answer is no for each

## Acceptance criteria

- CRR-AC1 (CRR-B1, CRR-B2): A fixture command that counts its starts and is asked for with `reuse=True` in a scratch git repository starts once while its tree is unchanged, also after its files are committed, and starts when a tracked file changes or an untracked file that git does not ignore is added or removed, when a call leaves out paths that the call which stored the run did not, and when a call leaves out none after one that left some out (real runs, offline)
- CRR-AC2 (CRR-B3): With `leave_out` naming a file and a folder, a fixture command that counts its starts is not started when only files at those paths are changed or added, and is started when a file outside them changes, is added or is removed, or when a file is added to a folder whose name only begins with a left-out folder's name (a scratch git repository, real runs, offline)
- CRR-AC3 (CRR-B4): The row of a fixture command run with `leave_out` holds `left_out` with the paths each once in sorted order, also when the command was killed at its limit, and the row of a command run with no `leave_out` holds no `left_out`
- CRR-AC4 (CRR-B5, CRR-B6, CRR-B7): The `check` record of a fixture check that asks for a command that finishes, one answered from an earlier run, one killed at its limit and one that does not start holds four entries in that order with the states `run`, `reused`, `killed` and `not_started`, `command_count` 4 and a `command_digest` that is the same for a second check that asks for the same four commands and different for a check that asks for another list, and no field it adds holds argument text; the record of a check that asks for no command holds none of the three
- CRR-AC5 (CRR-B6): The `check` record of a fixture check that asks for a command at the base with an overlay of two files named in the other order and once repeated, for the same command answered from that run and for it with no overlay holds `overlay` with the two paths each once in sorted order in its first two entries and none in its third, and no entry holds the content of a file
- CRR-AC6 (CRR-B8): The `check` record of a fixture check run by the engine that asks for a command text CHK-B11 refuses, a command at the base with an overlay that names a path where the workspace holds no file, a command with a python path outside the workspace, a command at the base while the engine's `PYTHONPATH` holds a symbolic link that loops, and a command that finishes holds five entries in that order with the states `not_started`, `not_started`, `not_started`, `not_started` and `run` and `command_count` 5, and the second entry holds `overlay` with the paths named (a scratch git repository, offline)
- CRR-AC7 (CRR-B9): A fixture command whose program the machine does not hold, asked for in a check, returns a run with `not_started: true`, `finished: false` and no exit code, and the check's record holds an entry with the state `not_started` for it (offline)
- CRR-AC8 (CRR-B10): The `check` record of a fixture check run by the engine holds in its entries the reasons `command refused`, `overlay needs at_base`, `overlay path names no file`, `overlay path outside the workspace`, `overlay path in the state root`, `overlay path in the git folder`, `overlay path holds a NUL byte`, `overlay path name too long`, `overlay names too many files`, `overlay files too large`, `python path outside the workspace`, `not a base run: environment cannot be cleaned`, `no time left`, `no base commit`, `folder not in base commit`, `checkout failed`, `no turn`, `left to the gate`, `runner missing` and `limit`, each for a fixture call with that cause, and no entry holds a word outside that list, argument text or the content of a file (a scratch git repository, offline)
- CRR-AC9 (CRR-B11): For a fixture command that finished with the exit code 1, one answered from an earlier run, one that finished with 0, a refused call, a command that did not start and a command killed at its limit, `ran_and_failed` is yes for the first two and no for the others, and the exit code of a refused call and of a command that did not start is none (offline)
