# Command run overlay

## Purpose

A check that asks for a command at the run's base commit can name files of the workspace to lay over the base checkout, so that the command measures the base's own source with those files added or changed and with no other file of the workspace. A call that names at least one path has an overlay; a call that names none has none and is an ordinary run at the base. This spec owns the overlay: the paths a call may name and the refusals, the bounds of the list, what the checkout holds, that nothing outside the checkout changes, and the key of the stored result of such a run. It also owns how far a run at the base, with or without an overlay, is kept apart from the workspace: the entries of its environment that lead into the workspace, the one environment it is refused for, the routes it does not look at and which copy of a module it imports. A run with an overlay is a run at the base in every other respect ([CHK-B12, CHK-B18](check-contract-and-command-runs.spec.md)), and its checkout is a base checkout that [CHK-B21](check-contract-and-command-runs.spec.md) removes. Workflow authors, who write the check that names the files, and the people who read what a check ran depend on it. The reasons are in the [decision](../adr/a-check-may-lay-named-workspace-files-over-the-base-checkout.adr.md) and, for the environment of a run at the base, in the [decision on its environment](../adr/a-run-at-the-base-gets-the-base-checkouts-source-first.adr.md).

## Depends on

- `check-contract-and-command-runs.spec.md`: the main checkout a check is given (CHK-B10), a command at the base (CHK-B18), a run at the base that cannot start (CHK-B19), the removal of the base checkout (CHK-B21)
- `command-run-environment.spec.md`: the `PYTHONPATH` a command starts with (CRE-B3), the refusal of a Python path outside the workspace (CRE-B4)
- `command-run-reuse.spec.md`: the commits a key at the base holds (CRR-B16)
- `workspace-and-concurrency.spec.md`: the state root (WSP-B8, WSP-B15)

## Does not own

- A command at the base: the checkout, its folder, launch, limit, output file and record, the run that cannot start, the reuse of a run with no overlay and the removal of the checkout: `check-contract-and-command-runs.spec.md`
- What the `check` record lists of a command, the paths of its overlay included: `command-run-reuse.spec.md`
- The folders a run at the base puts first on the Python import path, and the environment of a command not run at the base: `command-run-environment.spec.md`
- The machine's turn that a long command waits for: `command-turns.spec.md`
- The seconds a command is given beyond the gate's limit: `command-limit-from-recorded-durations.spec.md`

## Behaviours

### CRO-B1 The checkout holds the base and the named files

WHEN `run` is called with `at_base=True` and an `overlay`, paths relative to the workspace, THE engine SHALL run the command as [CHK-B18](check-contract-and-command-runs.spec.md) says, in a checkout in which each named path holds the bytes and the executable bit of the file the workspace holds there when the call is made, committed or not, and every other path holds what the base commit holds there.

- GIVEN a file changed in the workspace and named, a file added to the workspace and named, and a file changed in the workspace and not named WHEN a command that prints the three files runs with the overlay THEN it prints the workspace's bytes of the first two and the base commit's bytes of the third
- GIVEN a file executable in the workspace and not executable in the base commit WHEN a command that tests it for execution runs with it named THEN the file is executable
- GIVEN a command run with an overlay and then, in the same check, the same command with no overlay WHEN each prints a named file THEN the first prints the workspace's bytes and the second the base commit's

### CRO-B2 A path that cannot be laid refuses the run

WHEN `run` is called with an `overlay` that names a path where the workspace holds no file, a path outside the workspace (absolute, holding `..`, or a symbolic link that leads out of it) or a path in the state root ([WSP-B8, WSP-B15](workspace-and-concurrency.spec.md)) THE engine SHALL start nothing, make no checkout and return a run with `not_started: true` whose `extra` holds `refused`, the reason, as [CRE-B4](command-run-environment.spec.md) does for a Python path.

- GIVEN an overlay that names a file the workspace holds and a path where it holds no file WHEN `run` is called THEN no process starts, no checkout is made and the run reads `not_started` with the reason `overlay path names no file`
- GIVEN an overlay that names `../x`, an absolute path or a symbolic link of the workspace that leads out of it WHEN `run` is called THEN the run reads `not_started` with the reason `overlay path outside the workspace`
- GIVEN an overlay that names a file under the state root's folder `.tempergraph` WHEN `run` is called THEN the run reads `not_started` with the reason `overlay path in the state root`

### CRO-B3 An overlay needs a run at the base

WHEN `run` is called with an `overlay` and `at_base=False` THE engine SHALL start nothing and return a run with `not_started: true` whose `extra` holds `refused` with the reason `overlay needs at_base`.

- GIVEN an overlay that names a file the workspace holds and `at_base=False` WHEN `run` is called THEN no process starts and the run reads `not_started` with the reason `overlay needs at_base`
- GIVEN an overlay that names no path and `at_base=False` WHEN `run` is called THEN the command runs in the workspace
- GIVEN an overlay that names a file the workspace holds and a run with no base commit WHEN `run` is called with `at_base=True` THEN no process starts and the run reads `not_started` with `at_base: true`, as [CHK-B19](check-contract-and-command-runs.spec.md) says

### CRO-B4 The files are laid as copies inside the checkout

WHEN the engine lays the files of an overlay over the checkout THE engine SHALL write each as a copy inside the checkout, never through a symbolic link the base holds, so that no file of the workspace and no file outside the checkout changes by the laying or by a write of the command to a file laid.

- GIVEN a command that overwrites a named file in its folder WHEN the check returns THEN the workspace's file holds the bytes it held before the call
- GIVEN a base commit that holds, at a named path, a symbolic link to a file outside the checkout WHEN a command that reads that path runs with the overlay THEN it reads the workspace's bytes and the file outside holds the bytes it held

### CRO-B5 The key of a run with an overlay

WHEN `run` is called with `at_base=True`, `reuse=True`, an `overlay` and no CRO-B8 refusal THE engine SHALL return an earlier run of this thread with the same key, marked `reused: true` and making no checkout of the base commit's files (CHK-B20), the key a digest of argv, working folder, resolved program path, `python_path`, the base commit, each named path with the bytes and executable bit of its file as the workspace holds it when the call is made and the commits of CRR-B16, and of nothing else.

- GIVEN a run stored with the overlay `a.py` and `b.py` WHEN the same command is asked for at the same base commit with the overlay `b.py`, `a.py` and `b.py`, after another file of the workspace changed, THEN no process starts, no checkout is made and the run reads `reused: true`
- GIVEN a run stored with the overlay `a.py` WHEN `a.py` holds other bytes or the other executable bit and the same call is made THEN the command runs
- GIVEN a run stored with an overlay WHEN the same command is asked for at the base with no overlay, or in the workspace, THEN it runs, and so it does for a call with an overlay after a run with none

### CRO-B6 A path no checkout can hold refuses the run

WHEN `run` is called with an `overlay` that names a path whose first component is `.git` in any letter case, a path that holds a NUL byte or a path with a component of more than 255 bytes THE engine SHALL start nothing, make no checkout and return a run with `not_started: true` whose `extra` holds `refused` with the reason `overlay path in the git folder`, `overlay path holds a NUL byte` or `overlay path name too long`.

- GIVEN an overlay that names `.git/config` of a workspace whose `.git` is a folder WHEN `run` is called THEN no process starts, no checkout is made and the run reads `not_started` with the reason `overlay path in the git folder`
- GIVEN an overlay that names a path with a NUL byte WHEN `run` is called THEN the call returns a run that reads `not_started` with the reason `overlay path holds a NUL byte`
- GIVEN a file of the workspace whose name is 256 bytes long and one whose name is 255 bytes long WHEN `run` is called with each named THEN the first reads `not_started` with the reason `overlay path name too long` and the command starts for the second

### CRO-B7 An overlay is bounded

WHEN `run` is called with an `overlay` that names more than 500 distinct paths, or files that hold more than 33,554,432 bytes (32 MiB) in all, THE engine SHALL start nothing, make no checkout and return a run with `not_started: true` whose `extra` holds `refused` with the reason `overlay names too many files` or `overlay files too large`.

- GIVEN an overlay of 500 files the workspace holds and one of 501 WHEN `run` is called with each THEN the command starts for the first and the second reads `not_started` with the reason `overlay names too many files`
- GIVEN an overlay of files that hold 33,554,432 bytes in all and one whose files hold one byte more WHEN `run` is called with each THEN the command starts for the first and the second reads `not_started` with the reason `overlay files too large` and no checkout is made
- GIVEN an overlay that names one path 501 times WHEN `run` is called THEN the path counts once

### CRO-B8 A run at the base whose environment cannot be cleaned is not a base run

WHEN `run` is called with `at_base=True` and an entry of the `PYTHONPATH` that the engine's own environment holds (CRE-B3) is a symbolic link that loops, so that the engine can name no place for it, THE engine SHALL start nothing, make no checkout and return a run with `not_started: true` and `at_base: true` whose `extra` holds `refused` with the reason `not a base run: environment cannot be cleaned`.

- GIVEN a `PYTHONPATH` that holds a symbolic link that loops WHEN a command runs at the base THEN no process starts, no checkout is made, the run reads `not_started` with that reason and no file of the workspace has changed
- GIVEN a result stored for a command at the base and the same `PYTHONPATH` WHEN the same call is made with `reuse=True` THEN the run reads `not_started` with that reason and is not `reused`
- GIVEN a `PYTHONPATH` that names a folder that does not exist outside the workspace and the main checkout, an empty entry or a relative folder WHEN a command runs at the base THEN the command starts

### CRO-B9 A route the engine does not clean is not refused

WHEN a command run at the base can reach a file of the workspace or the main checkout only by a route other than a `PYTHONPATH` entry that CRO-B10 cleans (a package installed in editable mode, a variable other than `PYTHONPATH`, one of another language included, a path named in a file the command reads, a file it reads by an absolute path) THE engine SHALL run the command and return its run as an ordinary run at the base, with no refusal and no mark of the route.

- GIVEN a package installed in editable mode that leads to the workspace and a command at the base that imports it WHEN `run` is called THEN the command starts and its run reads `at_base: true` with no `refused`
- GIVEN a variable other than `PYTHONPATH` that holds a folder of the workspace WHEN a command at the base runs THEN the command starts

### CRO-B10 A run at the base starts with no `PYTHONPATH` entry that leads into the workspace

WHEN `run` is called with `at_base=True` THE engine SHALL start the command with each entry of the engine's own `PYTHONPATH` that names a place inside the workspace or the main checkout (CHK-B10), a symbolic link that leads into one included, replaced by the same place of the base checkout when the checkout holds that place and left out when it does not, and with every other entry unchanged, in its order, after the folders of `python_path` (CRE-B3).

- GIVEN a `PYTHONPATH` that names the folder of the workspace that holds a module, a changed file there that the base commit holds in another form and `python_path` that names that folder WHEN a Python command that prints which version of the module it imports runs at the base THEN it prints the base commit's version, the run reads `at_base: true` and no file of the workspace has changed
- GIVEN a `PYTHONPATH` that holds, in this order, a folder outside the workspace and the main checkout, a symbolic link that leads into a folder the base checkout holds and a folder only the workspace holds, and no `python_path` WHEN a command that prints its `PYTHONPATH` runs at the base THEN it prints the outside folder, then that folder of the base checkout, and no folder of the workspace
- GIVEN a `PYTHONPATH` of folders outside both trees and `python_path` `["lib"]` WHEN the same command runs at the base THEN it prints `lib` of the base checkout, then the folders as the engine holds them, in their order

### CRO-B11 A folder of the python path outranks a path file that leads to the workspace

WHEN a command run at the base with `python_path` imports a module that a folder of `python_path` holds and that the workspace also holds, reached through a path file in the interpreter's site folder that only lists folders, THE engine SHALL have the command import the copy in the base checkout.

- GIVEN a path file that lists the workspace, a module that both the workspace and the base checkout's folder `lib` hold in different forms and `python_path` `["lib"]` WHEN a Python command that adds the site folder prints which version of the module it imports at the base THEN it prints the base commit's version
- GIVEN the same path file and a module that only the workspace holds WHEN the command imports it at the base THEN it imports the workspace's copy

## Acceptance criteria

- CRO-AC1 (CRO-B1): In a scratch git repository with a commit and, after it, a changed file, an added file, a second changed file and a script made executable, a fixture command run at the base with an overlay that names the first changed file, the added file and the script prints the workspace's bytes of those three and the base commit's bytes of the second changed file and finds the script executable, and the same command run at the base with no overlay right after in the same check finds only the base commit's files (real runs, offline)
- CRO-AC2 (CRO-B2): A fixture call whose overlay names a path where the workspace holds no file, a folder, `../x`, an absolute path, a symbolic link that leads out of the workspace or a file under `.tempergraph`, also beside a file the workspace holds, starts no process, makes no checkout and reads `not_started` with the reason `overlay path names no file`, `overlay path outside the workspace` or `overlay path in the state root` for its cause (a scratch git repository, real runs, offline)
- CRO-AC3 (CRO-B3): A fixture call with an overlay and `at_base=False` starts no process and reads `not_started` with the reason `overlay needs at_base`, the same call with an empty overlay runs the command in the workspace, and a call with an overlay and `at_base=True` in a run with no base commit reads `not_started` with `at_base: true` and makes no checkout (offline)
- CRO-AC4 (CRO-B4): After a fixture check that ran a command that overwrites a named file returns, after one that raises and after one ended at its limit, every file of the workspace holds the bytes it held when the check started, the status, index, branch list, worktree list and refs of the scratch repository equal what they were then and the checkout's folder is gone; where the base holds a symbolic link at a named path, the command reads the workspace's bytes and the file the link led to holds the bytes it held (a scratch git repository, real runs, offline)
- CRO-AC5 (CRO-B5): A fixture command that counts its starts and is asked for at the base with `reuse=True` and an overlay starts once while the command, the base commit and the named files' bytes and executable bits are unchanged, also in another check of the thread after another file of the workspace changed, and the reused call makes no checkout; it starts when a named file's bytes or executable bit change, the base commit differs or a branch the command names moves, and each time it is asked for with no overlay after an overlaid run, in the workspace after one, and with an overlay after a run with none (a scratch git repository, real runs, offline)
- CRO-AC6 (CRO-B6): A fixture call at the base whose overlay names `.git/config` of a workspace whose `.git` is a folder, a path with a NUL byte, or a file whose name is 256 bytes long, each beside a file the workspace holds, starts no process, makes no checkout, raises no exception and reads `not_started` with the reason `overlay path in the git folder`, `overlay path holds a NUL byte` or `overlay path name too long`, and a call whose overlay names a file whose name is 255 bytes long starts the command (a scratch git repository, a fixture workflow run by the engine, offline)
- CRO-AC7 (CRO-B7): A fixture call at the base whose overlay names 501 files, or files that hold 33,554,433 bytes in all, starts no process, makes no checkout and reads `not_started` with the reason `overlay names too many files` or `overlay files too large`, and a call that names 500 files, one whose files hold 33,554,432 bytes in all and one that names a path twice and 500 distinct paths start the command (a scratch git repository, a fixture workflow run by the engine, offline)
- CRO-AC8 (CRO-B8): A fixture workflow run by the engine whose check asks for a command at the base, with an overlay and with none, while the engine's `PYTHONPATH` holds a symbolic link that loops, gets from each call a run that reads `not_started` and `at_base: true` with the reason `not a base run: environment cannot be cleaned`, starts no process and makes no checkout, also when an earlier run of the thread holds a result for the same call, and every file of the workspace, cache folders included, holds the bytes it held before the call; with a `PYTHONPATH` that holds a folder that does not exist outside both trees, an empty entry, a `~` entry or a relative folder the command starts (a scratch git repository, offline)
- CRO-AC9 (CRO-B9): A fixture command at the base that reaches a changed file of the workspace through a package installed in editable mode, and one that reaches it through a variable other than `PYTHONPATH`, start, and each run reads `at_base: true` with no `refused` (a scratch git repository, offline)
- CRO-AC10 (CRO-B10): A fixture workflow run by the engine whose check asks for Python commands at the base, with `python_path` and with none, while the engine's `PYTHONPATH` names the workspace, a folder of it, the main checkout or a symbolic link that leads into the workspace, gets from each call a started run that reads `at_base: true` with no `refused`; a command that prints which version of a module it imports prints the base commit's where the workspace holds a changed file; a command that prints its `PYTHONPATH` prints the folders of `python_path` of the base checkout, then each entry that led into the workspace or the main checkout as the same place of the base checkout, or not at all where the base checkout lacks it, then each other entry in its order; and every file of the workspace, cache folders included, holds the bytes it held before the call (a scratch git repository, offline)
- CRO-AC11 (CRO-B11): A fixture Python command at the base with a `python_path` that names a folder of the base checkout, run with a path file in a site folder that lists the workspace, prints the base commit's version of a module that the folder and the workspace both hold and the workspace's version of a module that only the workspace holds (a scratch git repository, offline)
