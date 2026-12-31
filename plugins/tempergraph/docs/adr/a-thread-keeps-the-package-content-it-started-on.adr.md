# A thread keeps the package content it started on until a person moves it

Stands beside [`threads-move-to-the-new-engine-at-resume-unless-a-release-pins-them`](threads-move-to-the-new-engine-at-resume-unless-a-release-pins-them.adr.md), which decides when a changed workflow reaches a thread at its next resume; this record decides what a package registered again does to a thread that lives, and narrows decision 4 and assumption A3 of that record, leaving its other decisions standing.

Stands beside [`the-loop-tries-a-prompt-or-lessons-change-on-real-runs`](the-loop-tries-a-prompt-or-lessons-change-on-real-runs.adr.md), which lets a thread in a tryout take the registered content with a change of prompt text or lessons over it, and keep it the same way.

Stands beside [`the-state-root-is-denied-whole-and-the-kept-content-is-copied-out`](the-state-root-is-denied-whole-and-the-kept-content-is-copied-out.adr.md), which draws a boundary this record did not address: a session in place reads the content a thread keeps from a copy outside the state root, and the kept folder stays as this record decides.

## Context

A package is registered as a path and every command loads it afresh, so a change to the registered folder reaches every thread of the workflow at the next command. [The accepted record](threads-move-to-the-new-engine-at-resume-unless-a-release-pins-them.adr.md) lets a changed workflow reach a thread at its next resume, for a person who changes a workflow while a run waits (its decision 4 and assumption A3). It did not address a package registered again by an unrelated change, which issue #480 shows failing threads on a check added after they started. This record narrows decision 4 and assumption A3 and leaves the record's other decisions standing; it draws a boundary beside them: registering a package again changes what new threads start on and nothing in a thread that lives, and a thread takes the registered content when a person asks, under the path tests of decision 4. The rules are in [`thread-package-content.spec.md`](../specs/thread-package-content.spec.md).

## Current state

- A registration records a path and no copy, and registering again from the same folder refreshes the entry (UPD-B20 and UPD-B24 in `plugins/tempergraph/docs/specs/engine-update.spec.md`).
- Every command loads each registered package afresh from its path and a resume runs on what that gives (PKG-B16 in `plugins/tempergraph/docs/specs/workflow-package.spec.md`; `catalog.py` lines 73-92 under `plugins/tempergraph/engine/src/tempergraph/`).
- A running thread reads the folder at each use: a check runs in a fresh worker that imports it from there, a prompt is read from the package root, a session gets the folder as its plugin directory, and a child is read from the registry when its unit runs (`run/check_worker.py` line 124, `model/text.py` lines 25-32, `run/nodes.py` line 714 and `run/subrun.py` line 187, same source folder).
- At a resume the engine compares the last recorded version id with the loaded content, then tests the path and resumes on it or refuses; the engine file keeps ids and digests, never files (MIG-B15 in `plugins/tempergraph/docs/specs/state-and-run-migration.spec.md`; `run/runner.py` lines 1085-1103 and `durability/engine_file.py` lines 99-126, same source folder).
- `status` shows the engine of a thread and no workflow version (DUR-B11 in `plugins/tempergraph/docs/specs/durability-and-resume.spec.md`; `durability/status.py` lines 232-238, same source folder).

## Forces

- C1 (constraint): A thread that started under one version keeps grading by that version's checks, judges, criteria and prompts after the package is registered again, live or paused. Source: criterion 1 of `batch-queue/tasks/p1-a-live-thread-keeps-its-package.md`
- C2 (constraint): A move to the registered version is an explicit act, recorded with both versions and who asked, under the tests of MIG-B15. Source: criterion 3 of the same task
- C3 (constraint): A thread started after a registration uses the new version, and a package registered once behaves as before. Source: criterion 4 of the same task
- C4 (constraint): The engine names no workflow. Source: EWB in `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`
- C5 (constraint): The accepted record is not rewritten and stays accepted. Source: the task's rule that no accepted record is rewritten, and the owner's decision
- F1: A landing never fails a thread that began before it for something its plan could not have known
- F2: A person who wants the changed content for a waiting thread gets it with one act
- F3: A fix can still reach a paused thread
- F4: Little new state, removed with the thread
- F5: Few changes to the paths that the registration, catalog and migration tests cover

## Options considered

### A. A copy of the package content with each thread, moved only on request

How it works: a thread keeps the files its version id names, and those of each child workflow, in its own state from its start; every process of it loads from them; a resume option asks for a move, which tests the path with MIG-B15 and keeps the registered files in place of the held ones.
For: C1, C2, C3, C5, F1, F2, F3 (by the move), F4. Against: F5 (every read of the package folder in a run must read the held files).

### B. One copy for each content, keyed by its digest and shared by threads

How it works: the first thread to use a content copies it into a store under the state root keyed by `content_digest`; a thread names its digest; the last thread to leave a digest removes it.
For: C1, C2, C3, C5, F1, F2, F3, and less disk. Against: F4 (a count of the threads that name each digest, a removal a failure leaves half done), F5.

### C. Keep the move at every resume and tell the next attempt which checks are new

How it works: a resume still takes the registered content, and a check that did not exist at the thread's start is reported to the next attempt as new.
Against: breaks C1 (the thread still grades by the changed content).

## Decision

We will take option A: a thread of a workflow loaded from a package keeps the content it started on, with that of each child workflow it runs, and every process of it reads from that content; registering the package again changes what new threads start on and nothing in a thread that lives; a person moves a thread with one request on the resume, under the path tests of MIG-B15; a thread that holds no content takes the registered one at its next resume; and `status` and `why` show the thread's version and the registered one.

## Decision rationale

- C1 is met: every read of the package by a thread, the check workers and sessions of a running process included, comes from the content it holds.
- C2 is met: only a resume that asks moves the thread, under MIG-B15, and `run_started` records both versions and the caller.
- C3 is met: a thread starts on the content registered then, and a package never registered again is read as it was.
- C4 is met: the rule names a package, its version id and its content, no workflow.
- C5 is met: this record narrows decision 4 and assumption A3 of the other one, with a pointer line in each, and restates none of its decisions.
- F1 is met for every thread that holds content; one that holds none takes the registered content once, as before.
- F2 is met by one option on the resume, the act that assumption A3 of the accepted record asks for.
- F3 is met by the move, when a person chooses it.
- F4 is met: the copy leaves with its thread at `store prune`; option B gives this up for less disk.
- F5 is given up in part: a thread's load takes a folder it holds, and files the digest does not cover stay in the registered folder.

## Consequences

Registering a package again no longer fails a thread for a check, criterion or prompt its plan did not know. A person sees two version ids on every thread and moves it with one request. A thread's state grows by its package's size, and a fix reaches a paused thread only when someone moves it.

## Risks

- A thread keeps a content with a defect that a later version fixes, and nobody moves it. Limited by: `status` and `why` show both ids, and the move is one option. Noticed by: a thread whose `registered_version` differs from its `workflow_version` and which keeps failing for a cause the newer version fixes.
- Files outside the content, such as fixtures and calibration scores beside a package, still come from the registered folder. Limited by: what is held is what the digest of VER-B15 covers. Noticed by: the trust class of a criterion in a thread's outcome record differing from its class at the start.
- Held content multiplies a package's size by its threads. Limited by: `store prune` removes it with its thread. Noticed by: the size of a thread in `store usage`.

## Assumptions

- A1: A thread reads no file of its package outside the content its version id names, except files the registered folder still holds. Check: read every use of the package root in the `run` and `improve` folders of `plugins/tempergraph/engine/src/tempergraph/`. If wrong: the held copy holds those files too, or those reads change.
- A2: A person who wants changed content for a waiting thread accepts one option on the resume. Check: count the moves against the threads that fail on a version a person then replaces. If wrong: a move becomes the default for a thread a person names, and this record is revisited.
- A3: A thread that holds no content (a workflow with no package, a thread that started before content was kept, one carried to another machine) takes the registered content once, as MIG-B15 states. Check: resume a fixture thread with no held content on a changed package. If wrong: those threads need a converter or a refusal, and a layout step in MIG.
- A4: The held content lives under the state root with its thread, not in the registry. Check: UPD-B20 gives the entry no copy and LOS-B7 lists the state root. If wrong: the registry entry of UPD-B20 or the run folder of LOS-B8 changes.

## Revisit when

`store usage` shows the content held for threads above a quarter of a state root's bytes
A `workflow_changed` record is written by a resume that did not ask to move a thread that holds content
