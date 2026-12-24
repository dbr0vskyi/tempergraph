# A stored command run leaves out the paths a check names

Widens [`a-stored-command-run-is-keyed-on-the-trees-content`](a-stored-command-run-is-keyed-on-the-trees-content.adr.md): with no path named, that record's key and rule hold unchanged; with paths named by a check, the key is computed over the tree without them.

Stands beside [`a-command-that-reads-a-commit-is-keyed-on-that-commit`](a-command-that-reads-a-commit-is-keyed-on-that-commit.adr.md): the paths a check names stay out of the tree as this record decides, and the commits a command reads stay in its key.

## Context

[The accepted record](a-stored-command-run-is-keyed-on-the-trees-content.adr.md) keys a stored command run on every file of the tree outside the state root and allows no exception. The owner decided on 2026-12-01, recorded on issue #189, that a check may name paths that are no part of the question "has the tree changed". This record states that decision. It widens the accepted record and does not replace it: a call that names no path keeps the accepted record's key and rule, and a call that names paths gets the key computed over the tree without them.

The need was measured on four finished threads of one workflow that ran suites of 2,000 to 3,500 s (`batch-queue/tasks/r3e-a-stored-command-result-survives-changes-a-check-names.md`, section Measured). In each thread with a suite, a later gate started the suite again after an earlier gate had passed it, and between the two gates the tree differed only in files the run's own bookkeeping wrote: one notes file and, in one thread, six generated files. No stored result was returned in any row. A repeated suite costs its own seconds and the wait of every other thread for the machine's turn behind it. The rules are in [`command-run-reuse.spec.md`](../specs/command-run-reuse.spec.md).

## Current state

- The key of a stored run is made by `reuse_key` in `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 527-549): it hashes argv, working folder and resolved program, `python_path` when it is not empty, and each file of the tree by path, executable bit and bytes.
- The tree is listed by `_tree_files` in `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 552-563): the files git tracks and the untracked files it does not ignore, or every file outside git, and it drops only the paths that start with `.tempergraph`, the state root.
- `CheckContext.run` takes `reuse` and no list of paths (`plugins/tempergraph/engine/src/tempergraph/run/checks.py`, lines 206-207), and `_stored` finds a row by its key and `at_base` alone (same file, lines 566-591).
- A thread has one store of its own, `runs/<workflow>/<task id>/command_runs.jsonl` (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, line 2033), so a run is returned only to the thread that stored it.
- The script cache already leaves out workspace-relative paths when it hashes a tree, by exact match (`tree_hash` in `plugins/tempergraph/engine/src/tempergraph/run/scriptcache.py`, lines 62-78).
- A row is the one that KIL-B2 and KIL-B22 describe in `plugins/tempergraph/docs/specs/killed-commands.spec.md`.

## Forces

- C1 (constraint): A stored result is never returned for a tree that differs in a file outside the paths the call names. Source: criteria 1 and 2 of `batch-queue/tasks/r3e-a-stored-command-result-survives-changes-a-check-names.md`
- C2 (constraint): A call that names no path keeps the key and the behaviour of the accepted record. Source: criterion 1 of the same task, and [the accepted record](a-stored-command-run-is-keyed-on-the-trees-content.adr.md)
- C3 (constraint): The engine reads the paths from no file of the workspace; check code gives them. Source: the same task, sections Proposed design and Out of scope
- C4 (constraint): The engine names no workflow. Source: `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md` (EWB)
- F1: A long command is not started again for a tree that differs only in files the run's own bookkeeping wrote, which cost thousands of seconds a thread and the turn of the other threads.
- F2: A check that leaves out too much can have a stale result returned for a tree the command was not measured on.
- F3: A check author states the paths with no pattern language to learn.
- F4: What a result did not cover can be read afterwards.

## Options considered

### A. The call names the paths and the key holds them (chosen)

How it works: `run` takes a list of paths relative to the workspace. The key is a digest of what it was before, of the named paths when there are any, and of the tree without the files at those paths; the row of the run and the `check` record state the paths.
For: a call that names other paths gets another key (C1), a call that names none adds nothing to the key (C2), the check's code gives the paths (C3), no workflow is named (C4), a gate that names the files its run's bookkeeping writes is answered from the earlier gate (F1), a path is a file or a folder taken literally (F3), the row and the record state the paths (F4). Against: a caller can name more than it should (F2).

### B. The call names the paths and the key is the tree without them, the paths themselves not in the key

How it works: as A, with the key made of the tree without the named files only.
Against: breaks C1. A run stored by a call that left out a file, when that file is absent from the tree, has the key of a call that leaves out nothing, so a call that counts every file is answered from a run measured with a file it did not see.

### C. A declaration the engine reads, a file of the workspace or a setting that names the paths

How it works: a workflow or a repository declares the paths once, and the engine leaves them out of every key.
For: one list serves every command (F1). Against: the engine reads a file for the paths (C3), the list applies to commands that read those files (F2), and a new surface has to be specified and audited.

### D. Keep the key on every file and let the workflow avoid changing files between its gates

How it works: nothing changes in the engine; a workflow writes its bookkeeping files before its first gate runs its commands.
For: no result is returned for a tree that differs in any file (C1, F2), and the key is as it was (C2). Against: a file the run's own steps write after the first gate still changes the key, and the engine cannot tell it from a change of code (F1).

## Decision

We will let the call that asks for a stored result name workspace paths. `run` takes `leave_out`, a list of paths relative to the workspace, each a file or a folder matched by whole path components. The key of the call is a digest of argv, working folder, `python_path`, resolved program path, the named paths when there are any, and the content of the tree without the files at those paths. A call that names no path has the key of the accepted record. The row of the run and the `check` record state the paths that were left out. The engine reads the paths from no file.

## Decision rationale

- C1 is met: a path is left out of the content only for the call that names it, and the named paths are part of the key, so a call that names other paths or none is not answered from the run.
- C2 is met: a call that names no path adds nothing to the key.
- C3 is met: the paths are an argument of the call, and the engine reads no file for them.
- C4 is met: the argument and the rule name no workflow, and the proofs use an engine fixture.
- F1 is met for a caller that names the same paths in the gates that run the same commands.
- F2 is given up in part: a caller can leave out a file its command reads. It is limited by F4, because the row and the record state the paths, and by the list being written in the check's own code.
- F3 is met: a path is a file or a folder, taken literally, with no pattern to learn.
- F4 is met: `left_out` is on the run in the row and on the entry of the `check` record.

## Consequences

- A check that names the same paths in each gate is answered from the earlier gate's result when only files at those paths changed. A check that names other paths, or none, runs the command: one extra run, never a wrong answer.
- Rows stored by a call that named no path are as they were, so rows of earlier runs stay found by calls that name none.
- A result recorded while a left-out file held one content is returned when it holds another. That is what leaving a file out means.

## Risks

- A check leaves out a file its command reads, and a stale result is returned. Limited by: the paths are written in the check's own code, and a command that reads the file is asked for with no path. Noticed by: `left_out` on the entry of a `reused` command in a `check` record.
- A long list of paths makes each row and record that holds it long. Limited by: a check names the few files its bookkeeping writes. Noticed by: the size of `command_runs.jsonl`.

## Assumptions

- A1: the paths are an argument of the engine's call, given by check code, and no declaration file or setting is needed. Check: the workflow package's next request states its paths in check code. If wrong: a declaration surface (workflow model, audit) must be specified.
- A2: with no path named the key is unchanged, so stored rows of older runs stay found. Check: the existing tests of the key pass unchanged. If wrong: an upgrade costs one extra run.
- A3: a file or a folder named literally is enough to name the bookkeeping files of a run. Check: the paths named by the first check that uses the argument. If wrong: a pattern rule is decided in a new record.

## Revisit when

A result is returned for a command that reads a file its call left out, found in a `check` record whose entry names that file in `left_out`.
Issue #189 is closed
