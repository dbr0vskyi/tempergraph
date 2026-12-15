# A run at the base is refused when its environment reaches the workspace

Replaced by [`a-run-at-the-base-gets-the-base-checkouts-source-first`](a-run-at-the-base-gets-the-base-checkouts-source-first.adr.md), which restates this record's decision on the routes the engine does not read, the visible refusal and the ordinary commands, and changes the refusal of every run whose environment reaches the workspace into a cleaning of its entries. This record stays as it was accepted and holds the options and the reasons.

Stands beside [`a-check-may-lay-named-workspace-files-over-the-base-checkout`](a-check-may-lay-named-workspace-files-over-the-base-checkout.adr.md): that record's Risks name an installed copy of the code; this record decides what the engine refuses and what it states.

## Context

A check runs a command at the base commit to learn what the base does, not what the workspace does. The engine starts that command with its own environment, so a `PYTHONPATH` entry that leads into the workspace makes the command import the workspace's files, and write caches into them, while its run reads as an ordinary base result. The accepted record limits this only by putting the checkout's own folders first, which hides nothing the base lacks, and the open question of CHK-B18 keeps any change of a command's environment for the owner. This record does not replace [the accepted record](a-check-may-lay-named-workspace-files-over-the-base-checkout.adr.md); it draws a boundary that record did not address: what a base run is refused for and what the engine says it does not look at.

## Current state

- A command starts with the engine's own environment less credential names, `PYTHONPATH` included (`command_env` in `plugins/tempergraph/engine/src/tempergraph/run/commands.py`; CRE-B1 in `plugins/tempergraph/docs/specs/command-run-environment.spec.md`).
- A run at the base puts the base checkout's `python_path` folders first and keeps the inherited entries after them (`python_path_value` in `plugins/tempergraph/engine/src/tempergraph/run/commands.py`; CRE-B3 and CRE-B7 in the same spec).
- On the base commit nothing compared an inherited entry with the workspace or the main checkout before a run at the base started (`CheckContext.run` and `_run_at_base_here` in `plugins/tempergraph/engine/src/tempergraph/run/checks.py`).
- The open question of CHK-B18 asks whether a run at the base should put the checkout ahead of an installed copy, and ends `Until answered: no` (`plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`, line 236).
- On the base commit a refused call returned `not_started` with `refused` in `extra`, made no checkout and was not added to the check's runs, so the check record listed no entry for it (`CheckContext.run` and `command_entries` in `plugins/tempergraph/engine/src/tempergraph/run/checks.py`; CRO-B2 in `plugins/tempergraph/docs/specs/command-run-overlay.spec.md`).
- On the base commit the overlay spec stated no limit of isolation of a run at the base (`plugins/tempergraph/docs/specs/command-run-overlay.spec.md`, CRO-B1 to CRO-B5).

## Forces

- C1 (constraint): The environment of a command stays the engine's own less credentials. Source: CRE-B1; the open question of CHK-B18, owner: engine owner
- C2 (constraint): The engine names no workflow. Source: EWB-B2 in `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`
- C3 (constraint): A call in the workspace, a call at the base in an environment that leads nowhere into the workspace, the key (CRO-B5, CHK-B20) and the clean-up (CHK-B21) stay as they are. Source: criterion 4 of `batch-queue/tasks/n5b-a-base-run-reads-nothing-of-the-live-workspace-and-a-run-that-did-not-start-is-not-a-failure.md`
- F1: A result that a check reads as the base's own is the base's.
- F2: A refusal is visible in the check record with its reason and is never returned as a result.
- F3: The engine claims no more than it can see: a route it does not read is stated as such.
- F4: Detection starts no process and reads no file of an interpreter's installation.

## Options considered

### A. Refuse a call whose inherited `PYTHONPATH` leads into the workspace or the main checkout, and state the routes not read (chosen)

How it works: before any key, stored result, checkout or process, the engine reads the entries of the `PYTHONPATH` its own environment holds and refuses the call when one names a place inside the workspace or the main checkout. The run reads `not_started` with a reason; CRO-B9 states the routes the engine does not read.
For: C1, C2, C3; F1 for the route it reads; F2; F3; F4. Against: F1 for every route it does not read.

### B. Take the entries that lead into the workspace out of the command's environment

How it works: the engine rewrites the `PYTHONPATH` of a run at the base so that no entry leads into the workspace, and returns the result.
For: F1 for that route with no refusal. Against: breaks C1, since the environment of the command changes before the owner has answered the open question.

### C. State the limit and change nothing

How it works: the overlay spec says that a run at the base can read the workspace through the environment, and the engine returns the run as it does now.
For: C1, C2, C3, F4. Against: F1 and F2, since a run that read the workspace is returned as a base result.

### D. Read the interpreter's installation for pointers to the workspace before each run at the base

How it works: the engine finds the program's interpreter, reads its site files for an installed pointer and refuses a call whose pointer leads into the workspace.
For: F1 for more routes. Against: F4, since it needs each interpreter's layout, and F3, since other routes would stay unread.

## Decision

We will refuse a run at the base when an entry of the engine's `PYTHONPATH` names a place inside the workspace or the main checkout (option A), with the reason `not a base run: environment reaches the workspace or main checkout`, list the refused call in the check record like any other command that did not run to its end, and state in the overlay spec the routes the engine does not read.

## Decision rationale

- C1 is met: the environment of the command is untouched. C2 is met: the rule names `PYTHONPATH` and no workflow. C3 is met: a call in the workspace and a call in a clean environment take no new step.
- F1 is met for the route the engine reads and given up for the others, which the spec states. F2 is met: a refused call is a `not_started` entry with a reason. F3 is met by CRO-B9. F4 is met: the rule reads the environment's value and paths only.
- Option B is set aside because it breaks C1; options C and D lose on F1, F2 and F4.

## Consequences

- A run at the base started where `PYTHONPATH` names the workspace is refused each time, so the reason is in the record until the environment is repaired.
- A workflow that compares a base run with its own run reads `not_started` and a reason for that environment, never a result.
- A result stored for a call in a clean environment does not answer the same call in an exposed one, since the refusal comes before any key is looked up (CHK-B20 and CRO-B5 name the order).
- An installed copy that leads to the workspace, another variable and a path in a file the command reads stay open, and the spec says so.

## Risks

- A development shell that sets `PYTHONPATH` at the workspace makes every call at the base a refusal. Limited by: the reason names the cause in the check record, and a call in the workspace is not refused. Noticed by: entries with the reason `not a base run: environment reaches the workspace or main checkout` in `check` records.
- A command at the base passes for code the base lacks through an installed pointer. Limited by: CRO-B9 states the route and a workflow's comparison allows for it (CHK-B18). Noticed by: a base run that passes where the base commit lacks the code.
- A relative entry is read as safe because it resolves from the command's folder in the checkout, and a command that changes folder into the workspace could still import from it. Limited by: the checkout is outside the workspace. Noticed by: a base run whose command names the workspace's path in its own files.

## Assumptions

- A1: the engine can see no other route before a start without starting a process, because no engine code reads an interpreter's site files (`plugins/tempergraph/engine/src/tempergraph/run/commands.py` and `plugins/tempergraph/engine/src/tempergraph/run/checks.py`). Check: read both files for `.pth`, `direct_url` and `sys.path`. If wrong: more routes are refused and CRO gains behaviours.
- A2: the main checkout is a live tree beside the workspace, since it may be dirty or on another commit (WTR-B6 in `plugins/tempergraph/docs/specs/worktree-mode.spec.md`). Check: the first refusal that names it. If wrong: the main checkout leaves CRO-B8.
- A3: a refusal before any stored result is the order a reader expects. Check: the first thread whose base result was stored in a clean environment and asked for again in an exposed one. If wrong: the order is reversed and CRO-B8 changes.

## Revisit when

The owner answers the open question of CHK-B18 on an installed copy.
A workflow reports a command at the base that read the workspace's code by a route this record does not refuse.
