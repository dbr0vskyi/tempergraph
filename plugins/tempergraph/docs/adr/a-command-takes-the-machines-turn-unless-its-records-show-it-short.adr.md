# A command takes the machine's turn unless its records show it short

Replaced by [`a-command-takes-the-machines-turn-only-when-known-or-declared-long`](a-command-takes-the-machines-turn-only-when-known-or-declared-long.adr.md), which restates this record's decision and changes which commands take the turn and which finished commands leave a row. This record stays as it was and holds the options and the reasons.

## Context

Runs that share one machine slow each other's long verification commands, and a command slowed past its limit is killed for it (issue 400). The turn built for them protects only a command whose latest recorded run was killed or took more than 0.8 of its limit, so a suite that takes 0.5 to 0.8 of its limit, and a command with no record, start beside another run's suite (issue 437). The owner decided on 2026-12-05 (D40) that a command's first start may wait for the turn, within the bound of every wait, and that a run alone still starts every command at once.

This record replaces [`a-long-command-takes-a-turn-that-every-run-on-the-machine-shares`](a-long-command-takes-a-turn-that-every-run-on-the-machine-shares.adr.md) whole. It changes which commands take the turn and restates every other part of that decision under Decision, so that it reads without the replaced record.

## Current state

- A wait for the turn moves the check's clock, so it counts against no limit (TRN-B5; `plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 301-323).
- A command takes the turn only when the latest row of the same command in its thread's `command_runs.jsonl` was killed or ran over `self_check_defer_share` (0.8) of its seconds; with no row, or a row at 0.5 to 0.8, it starts at once. The preview's heavy rule reads the same function and share (`checks.py` lines 273-288 and 490-508, `plugins/tempergraph/engine/src/tempergraph/settings.py` line 213; LTG-B3, LTG-B8, TRN-B2).
- A preview in the workspace never takes the turn; at the base it takes it when free and otherwise leaves the command (`checks.py` lines 180-188, 234-236 and 333-343; TRN-B16). A script's commands run with no turn (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 1357-1360 and 1370-1377; SCR-B5).
- A killed run leaves a row always; a finished run only when its call asked for reuse, and a script's command only when killed (`checks.py` lines 199-203, `nodes.py` lines 1359-1360; KIL-B1, CHK-B13).
- The turn is one lock file in the home folder, held by one run at a time and shared by that run's commands; a wait is bounded by `run.command_turn_wait_s` (3,600 seconds) and a spent wait pauses the gate with reason `machine_busy` (`plugins/tempergraph/engine/src/tempergraph/run/command_turn.py` lines 53-135, `settings.py` lines 206-207; TRN-B1, TRN-B6 to TRN-B9, TRN-B18).
- Two threads recorded full-suite runs at 0.67 to 0.8 of their limit, and the owner runs up to four runs at once (`batch-queue/tasks/g2-long-commands-never-overlap.md`, Measured; `batch-queue/HANDOVER.md` line 369).

## Forces

- C1 (constraint): No socket and no daemon. Source: the Purpose of `plugins/tempergraph/docs/specs/run-events.spec.md`
- C2 (constraint): A run that has the machine to itself changes in nothing: each command starts at once under the same limit with no wait recorded, and its previews start and leave the same commands by default. Source: criterion 4 of `batch-queue/tasks/g2-long-commands-never-overlap.md`
- C3 (constraint): A wait is bounded by `command_turn_wait_s`, counts against no limit, ends in a pause of its own that spends none of the kill retries, and a holder that is gone frees the turn. Source: criterion 3 of `batch-queue/tasks/g1-gates-share-the-machine.md`, criterion 5 of the g2 task file, D40 (`batch-queue/HANDOVER.md` line 295)
- C4 (constraint): The engine names no workflow. Source: EWB-B6
- C5 (constraint): What a preview leaves to the gate is decided by `self_check_defer_share` alone, so that no setting of the turn moves a preview. Source: criterion 4 of the g2 task file; LTG-B3, LTG-B4
- F1: Two runs' commands that a slow-down can push past their limits never run together, whether a command took 0.5 to 0.8 of its limit or has no record.
- F2: Few new moving parts: the records, the lock and the settings the engine already has.
- F3: Runs in different repositories on one machine are covered.
- F4: A command the records show short is not held up behind a long one.
- F5: A command with no record is protected at its first start.
- F6: One quick run, such as a failure at once, does not leave a long command's next run unprotected.

## Options considered

### A. Every command takes the turn unless its records show it short

How it works: a command is short only when its thread's records hold a run of it, none was killed and the longest took at most a share of its seconds, a setting of its own; every other command is long. A script's command and a preview's workspace command take the turn as a check's does.
For: F1 to F6. Against: a command that leaves no finished row has no record and takes the turn at every start.

### B. Only a command the records call heavy takes the turn (the replaced decision)

How it works: a command takes the turn when its latest run was killed or took more than `self_check_defer_share` of its seconds; a command with no record never waits.
For: F2, F3, F4. Against: F1, a command at 0.5 to 0.8 of its limit starts beside another run's suite; F5; F6; lowering the share to catch it breaks C5, since previews then leave more.

### C. Every command takes the turn

How it works: every command starts in the turn, known short or not.
For: F1, F5. Against: F4, a command recorded short waits behind a suite at every start.

### D. Other means

How it works: the records of other threads are read as well; or a declaration marks the long commands; or each repository lists shorter commands (TST-B21); or one turn sits under each state root; or a process queues requests over a socket.
For: F4 for the first two. Against: F2 and F5 for the first two, a scan of other threads' files or a declaration in each repository, and a command none ran or marked stays unprotected; F1 and F3 for the third and fourth; the fifth breaks C1.

## Decision

We will take option A. A gate's check, a run alone and a script start a command that is not short only while their run holds the machine's turn, one turn for every run that uses the same home folder, held by one run at a time, shared by that run's commands and freed when the last of them ends or the holder's run lock is gone. A preview takes it only when it is free and otherwise leaves the command to the gate, never waiting. A command is short only when its thread's records hold a run of it, none of its runs was killed at its limit and the longest took at most `command_turn_short_share` (default 0.25) of the seconds it can be given; every other command is long. A wait counts against no limit, and one that passes `command_turn_wait_s` stops the command and pauses the gate with reason `machine_busy`, a script's with reason `environmental`. The behaviours are TRN-B1 to TRN-B26 (`command-turns.spec.md`), SCR-B13 (`script-units-and-hybrid-steps.spec.md`) and, for what a preview calls heavy, LTG-B8.

## Decision rationale

- C1 is met: the turn is a lock file and the wait is read from the run log.
- C2 is met: a run alone finds the turn free or its own, so each command starts at once with no wait recorded (TRN-B1, TRN-B15, TRN-B18) under its own limits (TRN-B5), and a preview is unchanged (TRN-B16).
- C3 is met: the bound is a run setting and its end is a pause that charges nothing (TRN-B4, TRN-B6 to TRN-B9).
- C4 is met: no rule names a workflow.
- C5 is met: the short share is a key of its own (TRN-B26) and LTG-B3 reads `self_check_defer_share` alone.
- F1 is met for every command the records do not show short; 0.25 leaves a short command room for a fourfold slow-down.
- F2 is met: the lock, the run lock and `command_runs.jsonl` are the parts, plus one setting.
- F3 is met: the home folder is shared by every state root.
- F4 is met for a command with a record and given up for one with none (D40).
- F5 is met: a command with no record takes the turn at its first start.
- F6 is met: the longest recorded run decides, so a quick run never makes a long command short.

## Consequences

- A command with no record waits for another run's long command at most `command_turn_wait_s`, and `status`, `wait` and `why` show the wait.
- A command whose finished runs leave no row, such as one asked for without reuse or a script's command, has no record at any start and waits like a first start.
- A script whose wait is spent ends its attempt as an environmental failure that charges nothing.

## Risks

- A command short in its records is slowed past its limit. Limited by: the share of 0.25; a kill makes the command long. Noticed by: a `command_killed` pause whose `last_finished_s` is within the share.
- Commands that leave no row wait behind another run's suite at each start. Limited by: the bound; asking for reuse records a finished run. Noticed by: `turn_wait` records of commands that end in seconds.
- A holder's runner is lost while its command goes on. Limited by: the command's own limit. Noticed by: a `command_killed` pause that follows a `turn_wait` record `taken` after a lock was released.
- A waiter loses the turn to later askers until its bound passes. Limited by: the bound. Noticed by: `turn_wait` records of state `spent`.

## Assumptions

- A1: The records of a thread predict a command's next duration within the margin the share leaves. Check: compare the `duration_s` of consecutive rows of one command. If wrong: a command is called short that is not and is killed, or long and waits for nothing.
- A2: Other runs slow a command at most fourfold. Check: compare the `duration_s` of runs marked `overlapped` with those that are not. If wrong: the share is lowered.
- A3: The home folder's file system supports the locks that the run lock needs (WSP-B9). Check: run `plugins/tempergraph/engine/tests/test_wait_lock_release.py` there. If wrong: TRN-B17 applies and that machine has no protection.

## Revisit when

Issue #400 is closed
The `turn_wait` records of a month of runs show more waits that end `spent` than waits that end `taken`
