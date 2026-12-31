# A thread's package content

## Purpose

A thread of a workflow loaded from a package runs on one package content from its start to its end: the content registered for its workflow when it started, with a tried change over it where the thread takes one (`real-run-tryouts.spec.md`). Registering the workflow again changes what new threads start on and none of the content of a thread that has started; a thread takes the registered content only when a person asks to move it, or when it holds none. This spec owns which content a thread runs on, the two versions `status` and `why` show, the move, what a thread that holds no content takes and where a switch's rules and a check's fixtures are read from ([ADR `a-thread-keeps-the-package-content-it-started-on`](../adr/a-thread-keeps-the-package-content-it-started-on.adr.md)). People who register packages while threads live, people who resume threads and the monitor depend on it.

## Depends on

- `caller-provenance.spec.md`: the caller block a resume records (PRV-B17)
- `complexity-routing.spec.md`: the rules file a switch reads (CXR-B7)
- `durability-and-resume.spec.md`: the status row (DUR-B11)
- `engine-cli.spec.md`: the resume verb (CLI-B10)
- `eval-suites.spec.md`: a check's fixtures (EVS-B9)
- `local-observability-store.spec.md`: the store verbs (LOS-B15)
- `real-run-tryouts.spec.md`: the tried change a thread takes, and keeps on a move (TRY-B19, TRY-B22)
- `run-events.spec.md`: `run_started` and `workflow_changed` (EVT-B10, EVT-B11)
- `run-outcome.spec.md`: the trust a check's fixtures give a criterion (OUT-B13)
- `state-and-run-migration.spec.md`: the tests of a move (MIG-B15)
- `stop-document.spec.md`: the stop document (STD-B1, STD-B19)
- `subworkflow-unit.spec.md`: a child workflow as a unit (SWF-B1)
- `version-metadata.spec.md`: the content digest and the version id (VER-B15)

## Does not own

- The tests a move must pass, the notice it writes and which engine a thread runs on: `state-and-run-migration.spec.md`
- The tests applied to each child workflow at a move: `subworkflow-unit.spec.md`
- Registering a package and the registry entry of a workflow: `engine-update.spec.md`
- The content digest and the form of a version id: `version-metadata.spec.md`
- What a switch's rules file holds and how a switch reads it: `complexity-routing.spec.md`
- Where a check's fixtures lie and what they hold: `eval-suites.spec.md`

## Behaviours

### TPC-B1 A thread starts on the registered content

WHEN a thread of a workflow loaded from a package starts THE engine SHALL take as the thread's content the package content registered at that moment for the workflow and for each child workflow its sub-workflow units run ([SWF-B1](subworkflow-unit.spec.md)), with a tried change over it for a thread that takes one ([TRY-B19](real-run-tryouts.spec.md)), package content being the files that the `content_digest` of [VER-B15](version-metadata.spec.md) covers.

- GIVEN a workflow registered at version `0.1.0+aaaaaaaaaaaa` WHEN a thread starts THEN its `status` row shows `workflow_version` `0.1.0+aaaaaaaaaaaa`
- GIVEN the same workflow registered again as `0.1.0+bbbbbbbbbbbb` WHEN a second thread starts THEN its row shows `0.1.0+bbbbbbbbbbbb` and the first thread's row shows `0.1.0+aaaaaaaaaaaa`
- GIVEN a parent whose sub-workflow unit runs a registered child WHEN a thread of the parent starts THEN the content registered for the child at that moment is part of the thread's content

### TPC-B2 A thread keeps its content

WHEN a thread runs in any process after the package registered for its workflow has changed THE engine SHALL read the thread's units, checks, judges, criteria, prompts and every other file of its content from the content it holds, a change of [TRY-B19](real-run-tryouts.spec.md) over it included, so that registering the workflow again changes none of that content in the thread.

- GIVEN a thread running on version 1 and the workflow registered again as version 2 with a check that fails WHEN the thread's next gate runs its check THEN version 1's check runs and no record of the thread holds a result of version 2's check
- GIVEN a thread paused on version 1 and the workflow registered again as version 2 WHEN it is resumed without a request to move it THEN it runs on version 1 and no `workflow_changed` record is written
- GIVEN two threads of one workflow, started on versions 1 and 2 and both running WHEN each runs its next gate's check THEN each runs its own version's check

### TPC-B3 The thread's version and the registered version are shown

WHEN `status` prints a thread ([DUR-B11](durability-and-resume.spec.md)), or `why` prints the stop document of a thread that is not running ([STD-B1](stop-document.spec.md)), THE engine SHALL give `workflow_version`, the version id ([VER-B15](version-metadata.spec.md)) its latest process ran on, and `registered_version`, the version id of the package registered for its workflow when the command runs, each null where there is none.

- GIVEN a thread started on `0.1.0+aaaaaaaaaaaa` and the workflow registered again as `0.1.0+bbbbbbbbbbbb` WHEN `status --json` runs THEN its row holds `workflow_version` `0.1.0+aaaaaaaaaaaa` and `registered_version` `0.1.0+bbbbbbbbbbbb`
- GIVEN that thread paused WHEN `why <thread>` runs THEN its text names both ids, and with `--json` the document holds both keys with the same values
- GIVEN a thread of a workflow with no package WHEN `status --json` runs THEN its row holds `registered_version` null

### TPC-B4 A move is a request on the resume

WHEN a person resumes a thread ([CLI-B10](engine-cli.spec.md)) with `--use-registered` THE engine SHALL make the registered content, and that of each child workflow, the thread's content once the tests of [MIG-B15](state-and-run-migration.spec.md) pass, with the thread's tried change over it ([TRY-B22](real-run-tryouts.spec.md)), so that this resume and every later process of the thread run on it.

- GIVEN a thread on version 1, version 2 registered with a changed prompt and the thread's path intact WHEN `resume --use-registered` runs THEN the thread resumes on version 2, its `run_started` holds `moved_from` with version 1 and the caller of the resume, and one `workflow_changed` names the unit
- GIVEN the same thread WHEN `resume` runs without the option THEN it resumes on version 1
- GIVEN a thread whose version equals the registered one WHEN `resume --use-registered` runs THEN it resumes and no `workflow_changed` record is written

### TPC-B5 A thread that holds no content takes the registered one

WHEN a thread that holds no content resumes, as a thread of a workflow with no package does and a thread for which no content was kept, THE engine SHALL take the workflow as it is registered or built in as the thread's content, under the tests of [MIG-B15](state-and-run-migration.spec.md) as for a move.

- GIVEN a thread for which no content was kept and a registered version equal to its latest process's WHEN it resumes THEN it resumes and no `workflow_changed` record is written
- GIVEN the same thread and a registered version without the unit the thread is paused at WHEN it resumes THEN it exits 2 naming the break and writes nothing
- GIVEN a thread of a workflow with no package WHEN it resumes after the workflow's declared version changed THEN the tests of MIG-B15 apply as for a move

### TPC-B6 Content leaves with its thread

WHEN `store prune` removes a thread ([LOS-B15](local-observability-store.spec.md)) THE engine SHALL remove the content kept for it and leave the content kept for every thread it does not remove.

- GIVEN a finished thread past the retention rule and a paused thread WHEN `store prune` runs THEN the content kept for the finished thread is gone and the paused thread's content is as it was
- GIVEN the same threads WHEN `store prune --dry-run` runs THEN no content is removed

### TPC-B7 A switch's rules and a check's fixtures come from the registered folder

WHEN a process of a thread, or the validation or the tests of its move (TPC-B4), read a switch's rules file ([CXR-B7](complexity-routing.spec.md)), a check's fixtures ([EVS-B9](eval-suites.spec.md)), files the package keeps outside its content (TPC-B1), THE engine SHALL read them from the folder the thread's content was registered from, unless a repository override of the rules file exists ([CXR-B7](complexity-routing.spec.md)), whether the thread started on that content or a move gave it.

- GIVEN a thread that holds version 1 of a package whose switch reads a rules file, the file lying in the registered folder and not in the thread's content WHEN a process of the thread reaches the switch THEN the file in the registered folder decides the arm
- GIVEN the same thread, the package registered as version 2 and the rules file in the registered folder WHEN `resume --use-registered` runs THEN the validation of the move finds the file, the resume is not refused for it and the thread resumes on version 2
- GIVEN a thread on version 1 and the package registered as version 2 with an edited prompt and an edited rules file WHEN the thread resumes without the option THEN version 1's prompt is used and the edited rules file decides the arm

### TPC-B8 A refused move names what the registered package lacks

WHEN the validation or the tests of a move (TPC-B4) refuse the resume because the registered package lacks a prompt, template or skill file a unit reads or the rules file of a switch, or because the registered package does not load, THE engine SHALL name the folder the package is registered from in the reason, with the file's path in the package or the reason it does not load, and never a scratch copy.

- GIVEN a thread on version 1, version 2 registered and the rules file its switch reads deleted from the registered folder WHEN `resume --use-registered` runs THEN it exits 2 and the reason holds the registered folder's path followed by the rules file's path in the package
- GIVEN that refused resume WHEN the thread's content, its records and its `status` row are read THEN each is as it was before the resume
- GIVEN a thread on version 1 and version 2 registered with a file its package needs to load deleted from the registered folder WHEN `resume --use-registered` runs THEN it exits 2, the reason holds the registered folder's path and what is missing, no scratch folder's path, and the thread's held content stays that of version 1
- GIVEN a thread that is resumed without the option and a file its units read missing WHEN the resume is refused THEN the reason names no registered folder
- GIVEN the same package with the rules file restored in the registered folder WHEN `resume --use-registered` runs THEN the thread resumes on version 2

## Acceptance criteria

- TPC-AC1 (TPC-B1, TPC-B2): With an engine fixture package registered at version 1 and again as version 2 whose check fails, a thread started on version 1 gates by version 1's check while it runs and after a resume that asks no move and no record of it holds a result of version 2's check, a thread started after the second registration gates by version 2's check, and two threads started on the two versions and running together each gate by their own version's check
- TPC-AC2 (TPC-B1, TPC-B2): A fixture parent paused inside a child workflow, and one that has not yet reached it, run the child's units on the version of the child registered when the parent started, after the child is registered again with a changed check
- TPC-AC3 (TPC-B3): The `status --json` row of the fixture thread holds `workflow_version` of version 1 and `registered_version` of version 2, `why` names both ids in its text and holds both in its `--json` document, the two are one id for a package registered once, and `registered_version` is null for a fixture workflow with no package
- TPC-AC4 (TPC-B4): A resume of the fixture thread with `--use-registered` runs the next gate's check of version 2, writes one `workflow_changed` ([EVT-B11](run-events.spec.md)) and a `run_started` ([EVT-B10](run-events.spec.md)) whose `moved_from` holds version 1 and whose `caller` is that of the resume ([PRV-B17](caller-provenance.spec.md)), kind `agent` under `--as-agent`; a resume without the option runs version 1's check; and a resume with the option when the two versions are equal writes no `workflow_changed`
- TPC-AC5 (TPC-B5): A fixture thread for which no content was kept resumes on the registered content with one `workflow_changed` when the version differs and every test of MIG-B15 passes, and exits 2 writing nothing when a test fails; a fixture thread of a workflow with no package does the same
- TPC-AC6 (TPC-B6): After `store prune` on a state root with a finished fixture thread past the retention rule and a paused one, the content kept for the finished thread is gone from the state root and the paused thread's content keeps its hash, and after `store prune --dry-run` both are present
- TPC-AC7 (TPC-B7): With an engine fixture package whose switch reads a rules file kept outside its content, a thread started on it decides the switch by the file in the registered folder, and a thread on an older version that `resume --use-registered` moves to a newer registered version is not refused for that file, shows the newer version as `workflow_version` in its `status` row and decides the switch by the same file
- TPC-AC8 (TPC-B7): With an engine fixture package whose switch reads a rules file kept outside its content, and whose prompt and rules file are edited after a thread started on it, the thread resumed without `--use-registered` runs the prompt of its own version and decides the switch by the edited rules file
- TPC-AC9 (TPC-B7): With an engine fixture package that keeps the must-pass and must-fail fixtures of a check outside its content, the outcome record of a thread started on it and that of a thread moved to it give the check's criterion the trust `deterministic` ([OUT-B13](run-outcome.spec.md))
- TPC-AC10 (TPC-B8, TPC-B4): A `resume --use-registered` of a fixture thread on an older version, after a newer version is registered and the rules file its switch reads is deleted from the registered folder, exits 2 with a reason that holds the registered folder's path followed by the file's path in the package, the state root keeps the hash it had and the thread's held content stays that of the older version
- TPC-AC11 (TPC-B8, TPC-B4): A `resume --use-registered` of a fixture thread on an older version, after a newer version is registered whose package no longer loads, exits 2 with a reason that holds the registered folder's path and the reason it does not load and no scratch folder's path, the state root keeps the hash it had, the thread's held content stays that of the older version and no scratch folder is left
