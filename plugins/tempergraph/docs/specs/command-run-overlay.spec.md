# Command run overlay

## Purpose

A check that asks for a command at the run's base commit can name files of the workspace to lay over the base checkout, so that the command measures the base's own source with those files added or changed and with no other file of the workspace. A call that names at least one path has an overlay; a call that names none has none and is an ordinary run at the base. This spec owns the overlay: the paths a call may name and the refusals, what the checkout holds, that nothing outside the checkout changes, and the key of the stored result of such a run. A run with an overlay is a run at the base in every other respect ([CHK-B12, CHK-B18](check-contract-and-command-runs.spec.md)), and its checkout is a base checkout that [CHK-B21](check-contract-and-command-runs.spec.md) removes. Workflow authors, who write the check that names the files, and the people who read what a check ran depend on it. The reasons are in the [decision](../adr/a-check-may-lay-named-workspace-files-over-the-base-checkout.adr.md).

## Depends on

- `check-contract-and-command-runs.spec.md`: a command at the base (CHK-B18), a run at the base that cannot start (CHK-B19), the removal of the base checkout (CHK-B21)
- `command-run-environment.spec.md`: the refusal of a Python path outside the workspace (CRE-B4)
- `workspace-and-concurrency.spec.md`: the state root (WSP-B8, WSP-B15)

## Does not own

- A command at the base: the checkout, its folder, launch, limit, output file and record, the run that cannot start, the reuse of a run with no overlay and the removal of the checkout: `check-contract-and-command-runs.spec.md`
- What the `check` record lists of a command, the paths of its overlay included: `command-run-reuse.spec.md`
- The folders a run at the base puts first on the Python import path: `command-run-environment.spec.md`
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

WHEN `run` is called with `at_base=True`, `reuse=True` and an `overlay` THE engine SHALL return an earlier run of this thread with the same key, marked `reused: true` and making no checkout, the key a digest of argv, working folder, resolved program path, `python_path`, the base commit and each named path with the bytes and executable bit of its file as the workspace holds it when the call is made, and of nothing else.

- GIVEN a run stored with the overlay `a.py` and `b.py` WHEN the same command is asked for at the same base commit with the overlay `b.py`, `a.py` and `b.py`, after another file of the workspace changed, THEN no process starts, no checkout is made and the run reads `reused: true`
- GIVEN a run stored with the overlay `a.py` WHEN `a.py` holds other bytes or the other executable bit and the same call is made THEN the command runs
- GIVEN a run stored with an overlay WHEN the same command is asked for at the base with no overlay, or in the workspace, THEN it runs, and so it does for a call with an overlay after a run with none

## Acceptance criteria

- CRO-AC1 (CRO-B1): In a scratch git repository with a commit and, after it, a changed file, an added file, a second changed file and a script made executable, a fixture command run at the base with an overlay that names the first changed file, the added file and the script prints the workspace's bytes of those three and the base commit's bytes of the second changed file and finds the script executable, and the same command run at the base with no overlay right after in the same check finds only the base commit's files (real runs, offline)
- CRO-AC2 (CRO-B2): A fixture call whose overlay names a path where the workspace holds no file, a folder, `../x`, an absolute path, a symbolic link that leads out of the workspace or a file under `.tempergraph`, also beside a file the workspace holds, starts no process, makes no checkout and reads `not_started` with the reason `overlay path names no file`, `overlay path outside the workspace` or `overlay path in the state root` for its cause (a scratch git repository, real runs, offline)
- CRO-AC3 (CRO-B3): A fixture call with an overlay and `at_base=False` starts no process and reads `not_started` with the reason `overlay needs at_base`, the same call with an empty overlay runs the command in the workspace, and a call with an overlay and `at_base=True` in a run with no base commit reads `not_started` with `at_base: true` and makes no checkout (offline)
- CRO-AC4 (CRO-B4): After a fixture check that ran a command that overwrites a named file returns, after one that raises and after one ended at its limit, every file of the workspace holds the bytes it held when the check started, the status, index, branch list, worktree list and refs of the scratch repository equal what they were then and the checkout's folder is gone; where the base holds a symbolic link at a named path, the command reads the workspace's bytes and the file the link led to holds the bytes it held (a scratch git repository, real runs, offline)
- CRO-AC5 (CRO-B5): A fixture command that counts its starts and is asked for at the base with `reuse=True` and an overlay starts once while the command, the base commit and the named files' bytes and executable bits are unchanged, also in another check of the thread after another file of the workspace changed, and the reused call makes no checkout; it starts when a named file's bytes or executable bit change or the base commit differs, and each time it is asked for with no overlay after an overlaid run, in the workspace after one, and with an overlay after a run with none (a scratch git repository, real runs, offline)
