# A check may lay named workspace files over the base checkout

Widens [`a-check-runs-a-command-at-the-runs-base-in-a-checkout-the-engine-makes`](a-check-runs-a-command-at-the-runs-base-in-a-checkout-the-engine-makes.adr.md): with no file named, that record's checkout, refusals, reuse and clean-up hold unchanged; with files named by a check, the checkout also holds a copy of each.

Stands beside [`a-run-at-the-base-is-refused-when-its-environment-reaches-the-workspace`](a-run-at-the-base-is-refused-when-its-environment-reaches-the-workspace.adr.md): what a run at the base is refused for when its environment leads into the workspace, and what the engine does not look at.

## Context

[The accepted record](a-check-runs-a-command-at-the-runs-base-in-a-checkout-the-engine-makes.adr.md) lets a check run a command at the run's base commit in a clean checkout. It gives a check no way to run a command against the base's source with some of the workspace's files in place, so a test written for a change cannot be shown to fail at the base for the reason being measured. Issue #592 is the first need; the task is named under C1. This record widens the accepted record and does not replace it: the clone, CHK-B19, CHK-B21 and the reuse of CHK-B20 for a call that names no file stand. The rules are in [`command-run-overlay.spec.md`](../specs/command-run-overlay.spec.md).

## Current state

- The accepted record decides a throwaway clone detached at the base commit, outside the workspace, removed when the check ends (CHK-B18 to CHK-B21 in `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`).
- `CheckContext.run` takes `at_base` and `leave_out` and no argument that names files to lay over a checkout (`plugins/tempergraph/engine/src/tempergraph/run/checks.py`, lines 206-208; CRR-B3).
- `base_checkout` clones with `--shared --no-checkout` into a new folder and checks the base commit out detached; nothing is copied into it afterwards (`plugins/tempergraph/engine/src/tempergraph/git.py`, lines 287-299; `checks.py`, lines 511-526).
- A run at the base looks up its stored result before it makes the checkout, by a key that holds no file of the workspace (`checks.py`, lines 318-324 and 537-544; CHK-B20); the key of a run in the workspace hashes each file by path, executable bit and bytes (`checks.py`, lines 560-591; CRR-B2).
- A Python path outside the workspace starts nothing and returns `not_started: true` with `refused` in `extra` (`checks.py`, lines 215-218; CRE-B4).
- The folder that holds the checkout is removed when the check returns, raises or its worker is ended (`checks.py`, lines 528-534; `plugins/tempergraph/engine/src/tempergraph/run/check_worker.py`, lines 176-180; CHK-B21).
- The entry of the `check` record for a command holds its state, prefix, folder, `at_base` and `left_out` (`checks.py`, lines 900-919; CRR-B6), and the tree leaves out paths that start with `.tempergraph`, the state root (`checks.py`, lines 594-605).

## Forces

- C1 (constraint): The checkout holds the base commit's files and exactly the named files; a changed file that is not named is not visible. Source: criterion 1 of `batch-queue/tasks/n5-a-check-runs-a-command-at-the-base-with-named-files-laid-over-it.md`
- C2 (constraint): The workspace and its git state are as they were whether the check returns, raises or is ended at its limit, and the checkout is gone. Source: criterion 2 of the same task; CHK-B21
- C3 (constraint): A path that names no file, lies outside the workspace or lies in the state root is refused, not skipped. Source: criterion 2 of the same task
- C4 (constraint): A stored result returns only for the tree it was measured on, under a key that equals no other. Source: criterion 3 of the same task; CRR-B1; CHK-B20
- C5 (constraint): A call that names no file keeps its key, run, record and checkout. Source: criterion 4 of the same task
- C6 (constraint): The engine registers nothing in the repository for the checkout and removes no worktree with `--force`. Source: CHK-B21; WTR-B23 in `plugins/tempergraph/docs/specs/worktree-mode.spec.md`
- C7 (constraint): The engine names no workflow. Source: EWB-B2 in `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`
- F1: One launch site and one record serve every command (CHK-B12).
- F2: A check author names files as paths in code, with no patch format to learn.
- F3: A result is not run again for the same base and files.
- F4: What a result was measured with can be read afterwards, paths only.
- F5: The laying costs no more than copying the files named.

## Options considered

### A. A copy of the named files in a folder made for the call (chosen)

How it works: `run` takes `overlay`, a list of workspace paths. The engine checks every path first, builds from the base checkout a folder made for the call, writes each named file into it with its executable bit, runs the command there and removes the folder with the checkout. The key adds the sorted paths and a digest of each file's bytes and executable bit under a marker no other key carries; the `check` record's entry names the paths.
For: exactly the named files (C1); the workspace is only read (C2, C6); paths checked first (C3); the key holds the content (C4); no overlay, no change (C5); one launch site (F1); paths in code (F2); a hit makes no checkout (F3); paths on the entry (F4). Against: a folder for each overlaid call (F5).

### B. Write the files into the context's one base checkout and take them out after the command

How it works: the engine writes the named files into the shared checkout, runs, and restores the base's file at each path.
For: no second folder (F5). Against: a failed restore, a command's own writes or a worker ended at the limit leave the shared checkout other than the base for a later call (C1, C5).

### C. A commit of the named files on the base commit, checked out in the clone

How it works: the engine commits the files in the clone and checks the commit out.
Against: the clone's `HEAD` is no longer the base commit, which a command that reads git state sees (F1).

### D. The call carries the bytes, or the engine applies the workspace's whole change

How it works: either `run` takes pairs of a path and bytes, or the engine applies the workspace's diff over the base.
Against: breaks C3 for bytes, as the engine reads no file to refuse a link out or a state-root path; breaks C1 for the diff, as a changed file not named is visible.

## Decision

We will let `run` take `overlay`, a list of workspace paths, and lay a copy of each named file over a checkout of the base commit made for the call (option A). An overlay needs `at_base=True`. A path that names no file of the workspace, leaves it or lies in the state root refuses the call before anything is made, with `not_started` and a reason in `extra`. The key of the stored result adds the sorted paths and the bytes and executable bit of each file to what the key of a run at the base holds, under a marker no other key carries. The entry of the `check` record names the paths and no content.

## Decision rationale

- C1 to C7 are met: the folder holds the base and the named copies only (C1); the workspace is only read and the folder goes with the checkout (C2); every path is checked before anything is made (C3); the key holds the content under a marker of its own (C4); a call with no overlay takes no new step (C5); nothing is registered in the repository (C6); the rules name no workflow (C7).
- F1, F3 and F4 are met: one launch site and record, a stored key answers with no checkout, the entry names the paths and no content. F2 is met: a path is written in code.
- F5 is given up in part: each overlaid call has a folder of its own. It is limited by checking the paths first and removing the folder with the checkout.

## Consequences

- A check can run a command at the base with a new or changed file in place, so a proof of a change can be shown to fail there.
- A call with an overlay costs a folder and a copy of each named file, and its result is kept under a key of its own.
- A row of an overlaid run holds `at_base` true and the argument list and folder of the plain command, so a reader that matches rows by those fields, such as KIL-B10, cannot tell the two apart.

## Risks

- A check names too few files, and the command fails at the base for a file it needed, not for the reason measured. Limited by: the entry names the paths, and the check names every file its proof needs. Noticed by: `overlay` on the entry of a base command that fails with a missing file.
- A package installed in editable mode loads the workspace's code in place of the checkout's, so a command at the base can pass for code the base lacks. Limited by: `python_path` puts the checkout's own folders first (CRE-B7). Noticed by: a command at the base that passes where the base lacks the code.
- A reader of rows that matches by argument list and folder answers a call with files laid from a plain run, or the reverse. Limited by: the key of CRO-B5 for the store, and a test of the runs alone with and without files laid. Noticed by: `reused: true` on an `overlay` entry that no earlier call with the same files made.

## Assumptions

- A1: A file's bytes and executable bit are all of it that a command reads from the copy. Check: the first check that names a file. If wrong: the copy and the key gain the attribute.
- A2: Added and changed files are enough; a file the change deleted stays visible at the base. Check: the first request that uses the argument. If wrong: a way to remove a file is decided.
- A3: A folder that only the files laid would create is not a folder of the base, so CHK-B19 stops a command that starts there. Check: the first check that names a file in a new folder. If wrong: the folder test reads the checkout with the files laid.
- A4: Reading the named files for the key is cheap beside a run of the command, so no cap on their number or size is needed. Check: the durations of checks that name files. If wrong: a cap is decided.

## Revisit when

A `check` record shows a command with `overlay` returned as `reused` for a file that held other bytes when it was asked.
Issue #592 is closed
