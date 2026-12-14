# A command takes the machine's turn only when it is declared long or recorded long

Replaced by [`the-turn-goes-to-the-longest-waiter-and-a-wait-ends-when-it-stalls`](the-turn-goes-to-the-longest-waiter-and-a-wait-ends-when-it-stalls.adr.md), which restates this record's decision, gives the turn to the run that has waited longest and ends a wait when the turn stops passing. This record stays as it was accepted and holds the options and the reasons.

## Context

Runs that share one machine slow each other's long verification commands, and a command slowed past its limit is killed for it (issue 400). A run's own git and gh calls and a script's commands queued behind another run's suite, because a command with no record counted as long and only a call that asked for reuse left a row (issue 437). Whether a first start that nothing shows long may start at once was answered yes by the operator, an agent, at the run's pause (D47); the owner accepted that price on 2026-12-06 (D49).

This record replaces [`a-long-command-takes-a-turn-that-every-run-on-the-machine-shares`](a-long-command-takes-a-turn-that-every-run-on-the-machine-shares.adr.md) whole. It changes which commands take the turn and which finished commands leave a row, and restates the rest of that decision.

## Current state

- Before this change a command was short only when its thread's `command_runs.jsonl` held a run of it, none killed and the longest at most `command_turn_short_share` (0.25) of its seconds, so a command with no record took the turn (`CheckContext._long` and `is_short` in `run/checks.py`; TRN-B25).
- A finished run left a row only when its call asked for reuse, and a script's command asks for none, so a workflow's git and gh calls left none (`CheckContext.run` in `run/checks.py`, `_run_script` in `run/nodes.py`; KIL-B1, CHK-B13).
- The repository's `tempergraph.commands.json` declares prefixes under `commands`, and the engine read that key alone (`repository_commands` in `run/commands.py`; CHK-B11).
- A preview takes the turn when it is free, otherwise leaves a long command to the gate, and leaves a heavy command whichever run holds the turn (`_preview_take` in `run/checks.py`; TRN-B16, LTG-B8).
- The turn is one lock file in the home folder; a wait for it is bounded by `run.command_turn_wait_s` (3,600 seconds), counts against no limit and pauses the gate with reason `machine_busy` when spent, and an unwritable home folder starts the command without a wait (`run/command_turn.py`; TRN-B5 to TRN-B9, TRN-B17).

## Forces

- C1 (constraint): No socket and no daemon. Source: the Purpose of `run-events.spec.md`
- C2 (constraint): A run alone changes in nothing: no wait, the same limits, the same previews. Source: criterion 3 of the g2b task file
- C3 (constraint): A wait is bounded, counts against no limit and pauses the gate without spending a kill retry; a gone holder frees the turn; an unwritable home folder starts the command. Source: criterion 3 of `g1-gates-share-the-machine.md`; TRN-B4, TRN-B17
- C4 (constraint): The engine names no workflow, no suite and no command of a repository. Source: EWB-B6 in `engine-workflow-boundary.spec.md`
- C5 (constraint): A preview calls a command heavy by `self_check_defer_share` alone and waits for nothing. Source: LTG-B3, TRN-B16
- C6 (constraint): Only a command the repository declared long waits at its first start, and no command that is not long waits. Source: criteria 1 and 4 of the g2b task file; D40 in `batch-queue/HANDOVER.md` line 295
- C7 (constraint): A row kept for a command's duration is never reused by a call that asked for none. Source: CHK-B13
- F1: Two runs' commands that a slow-down can push past their limits never run together.
- F2: Few new moving parts.
- F7: Runs in different repositories on one machine are covered.
- F3: A command that is not long is not held up behind one that is.
- F4: A command with no declaration and no record is protected at its first start.
- F5: A quick run, such as a failure at once, does not leave a long command's next run unprotected.
- F6: How long a command takes is learned for every command a thread runs.

## Options considered

### A. A declaration and the thread's records decide

How it works: a command takes the turn only when `tempergraph.commands.json` lists a prefix of it under `long_commands` or its thread's records hold a run of it killed or over a share of its seconds.
For: F1 for a declared or recorded command, F2, F3, F5, F6. Against: F4.

### B. Every command takes the turn unless its records show it short

How it works: a command is short only when its records hold a run of it, none killed and the longest within a share; every other command, one with no record included, is long.
For: F1, F4, F5. Against: breaks C6, since a check's first git or gh call waits for another run's suite, and F3.

### C. Every command takes the turn

How it works: every command starts in the turn, short or not.
For: F1, F4. Against: breaks C6, and F3.

### D. A declaration alone decides

How it works: only a command whose prefix the repository lists takes the turn, and the records play no part.
For: F2, F3. Against: F1, F5 and F6 for a command nobody listed.

### E. Only a command the records call heavy takes the turn (the replaced decision)

How it works: a command takes the turn when its latest run was killed or took more than `self_check_defer_share` of its seconds; a command with no record never waits.
For: F2, F3, F7. Against: F1 for a command at 0.5 to 0.8 of its limit; lowering the share breaks C5, since previews then leave more.

### F. Other means

How it works: the records of other threads are read as well; or each repository lists shorter commands (TST-B21); or one turn sits under each state root; or a process queues requests over a socket.
Against: F2 for the first two; F1 and F3 for the third; the last breaks C1.

## Decision

We will take option A. A gate's check, a run alone and a script start a long command only while their run holds the machine's turn: one turn for every run on the same home folder, held by one run at a time, shared by its commands, freed when the last ends or the holder's run lock is gone. A command is long when the repository's `tempergraph.commands.json` lists a prefix of it under `long_commands` or when its thread's records hold a run of it killed at its limit or longer than `command_turn_short_share` (0.25) of its seconds; any other command starts at once. Every finished command leaves a row, and no call reuses a row whose own call asked for none. A preview takes the turn only when it is free, otherwise leaves a long command to the gate without a wait, and `self_check_defer_share` alone decides what it calls heavy. A wait counts against no limit; one that passes `command_turn_wait_s` (3,600 seconds) pauses the gate with reason `machine_busy`, a script's with reason `environmental`; a turn that cannot be taken starts the command without a wait. The behaviours are TRN-B1 to TRN-B27, KIL-B22, KIL-B23, SCR-B13 and LTG-B8.

## Decision rationale

- C1 is met: a lock file, a key of a file and the run log.
- C2 is met: a run alone finds the turn free or its own, so each command starts at once under its own limits (TRN-B1, TRN-B5, TRN-B18), and its previews are unchanged (TRN-B16).
- C3 is met by TRN-B4 to TRN-B9, TRN-B17 and TRN-B19.
- C4 is met: no rule names a workflow, a suite or a command.
- C5 is met: LTG-B8 reads rows and `self_check_defer_share` alone, and TRN-B16 leaves only a long command.
- C6 is met: only a declared command waits at its first start.
- C7 is met by KIL-B23.
- F1 is met for a declared or recorded command, and 0.25 leaves room for a fourfold slow-down; it is given up for the first start of an undeclared long command.
- F2 is met: rows, lock and settings exist, plus one key of a file the engine reads.
- F7 is met: the home folder is shared by every state root.
- F3 is met for every command that is not long.
- F4 is given up for a command with no declaration and no record: the declaration and the row of its first run protect the start after.
- F5 is met: the longest recorded run decides.
- F6 is met: KIL-B22 gives every finished command a row.

## Consequences

- A command the repository declared long waits at its first start for another run's long command, at most `command_turn_wait_s`; `status`, `wait` and `why` show it.
- A command that is not long never waits: a run's own git and gh calls write no `turn_wait` record and cause no `machine_busy` pause.

## Risks

- The first start of a command that nothing shows long is not protected, so a suite run first beside another run's suite may be slowed past its limit and killed once; the operator, an agent, answered so at the run's pause (D47) and the owner accepted the price on 2026-12-06 (D49). Limited by: the declaration of the repository's suites, and the row of the first run. Noticed by: a `command_killed` pause whose entry has `overlapped` true and a `last_finished_s` of null.
- A command not long in its records is slowed past its limit. Limited by: the share of 0.25, and a kill makes the command long. Noticed by: a `command_killed` pause whose `last_finished_s` is within the share.
- A declaration that lists too short a prefix makes commands long that are not. Limited by: a prefix matches whole words, and the file is read in review. Noticed by: `turn_wait` records of commands that end in seconds.
- A holder's runner is lost while its command goes on, or a waiter keeps losing the turn. Limited by: the command's own limit, TRN-B4 and the bound. Noticed by: `turn_wait` records of state `spent`, and a `command_killed` pause after a `taken` one.

## Assumptions

- A1: The records of a thread predict a command's next duration within the margin the share leaves. Check: compare the `duration_s` of consecutive rows of one command. If wrong: a long command is called not long and killed, or a short one waits for nothing.
- A2: A default of 3,600 seconds covers two long commands ahead of a run before a person is asked, with the check's limit at its default of 1,800 seconds. Check: the `waited_s` of records of state `taken`. If wrong: runs pause for a person that would have got a turn, or a stuck turn goes unnoticed for an hour.
- A3: Other runs slow a command at most fourfold. Check: compare the `duration_s` of rows marked `overlapped` with those that are not. If wrong: the share is lowered.
- A4: The home folder's file system supports the locks that the run lock needs (WSP-B9). Check: run `plugins/tempergraph/engine/tests/test_wait_lock_release.py` there. If wrong: TRN-B17 applies and that machine has no protection.
- A5: A repository's owner lists its long commands, since the owner accepted the unprotected first start of an undeclared long command (D49). Check: the `command_killed` pauses of commands the file does not list. If wrong: a command with no record must wait, by a new record, or each unlisted suite is unprotected at its first start.

## Revisit when

Issue #400 is closed
Issue #189 is closed
The `turn_wait` records of a month of runs show more waits that end `spent` than waits that end `taken`
A `command_killed` pause with `overlapped` true names a command nothing had marked long
