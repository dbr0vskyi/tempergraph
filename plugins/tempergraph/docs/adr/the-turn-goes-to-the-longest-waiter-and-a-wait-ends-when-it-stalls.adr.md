# The turn goes to the run that has waited longest, and a wait ends when the turn stops passing

Replaced by [`a-short-command-takes-a-slot-and-not-the-machines-turn`](a-short-command-takes-a-slot-and-not-the-machines-turn.adr.md), which restates this record's decision, lets a declared command that the records or a declared form show short take a slot and not the turn, and takes a command's key after its wait. This record stays as it was accepted and holds the options and the reasons.

## Context

When several runs wait for the machine's turn, nobody chooses which takes a freed turn, so a run that joined later has passed one that waited for hours, and a bound counted from the first ask paused runs that were moving up a queue of four (issue 440). The request asks that waiting runs be served in the order they asked, see their place and not be paused only because a queue is longer than a fixed number of seconds, while a stuck holder still frees the queue in the end (`batch-queue/tasks/g5-the-turn-goes-to-the-longest-waiter.md`, criteria 1 to 4). The death of a holder (issue 439) is not settled here.

This record replaces [`a-command-takes-the-machines-turn-only-when-known-or-declared-long`](a-command-takes-the-machines-turn-only-when-known-or-declared-long.adr.md) whole. It adds an order of service and a place and changes what ends a wait; it restates the rest of that decision.

## Current state

- A waiter polls the turn file every half second and the first poll after a release takes it, so no order is chosen and no file records who waits (`plugins/tempergraph/engine/src/tempergraph/run/command_turn.py` lines 23 and 94-135).
- A wait is counted from the start of one call and ends `spent` at `run.command_turn_wait_s` (3,600 seconds), whatever happened to the queue meanwhile, and the gate then pauses with reason `machine_busy` (`command_turn.py` lines 117-135; TRN-B6, TRN-B7, TRN-B9).
- A preview takes the turn through the call a waiter polls with, so it can take a freed turn ahead of a waiter (`plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 440-451; TRN-B16).
- The record of a wait holds `state`, `prefix`, `cwd`, `at_base`, `waited_s` and `waiting_seq`, and `status` and `why` show `prefix`, `cwd` and `since` of the oldest open wait and nothing of a place (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 1925-1932, `plugins/tempergraph/engine/src/tempergraph/durability/status.py` lines 174-179; TRN-B15, DUR-B21, STD-B24).
- The turn file names one holder, and the folder `locks/command-turn/` is listed whole among the files every run writes in the home folder (`command_turn.py` lines 105-110, `plugins/tempergraph/engine/src/tempergraph/store/layout.py` lines 152-156; LOS-B20).
- On 2026-12-06 a run waited about three hours and was passed twice by later runs, and another waited 3,600 and then 7,200 seconds and paused `machine_busy` both times, so the operator raised the bound by hand (`batch-queue/tasks/g5-the-turn-goes-to-the-longest-waiter.md` lines 14-18).
- The replaced record decides which commands take the turn, that every finished command leaves a row, what a preview does and that a spent wait pauses the gate ([the replaced record](a-command-takes-the-machines-turn-only-when-known-or-declared-long.adr.md), Decision; TRN-B1 to TRN-B27).

## Forces

- C1 (constraint): No socket and no daemon. Source: the Purpose of `run-events.spec.md`
- C2 (constraint): A run alone, and two runs whose commands are not long, change in nothing. Source: criterion 5 of `batch-queue/tasks/g5-the-turn-goes-to-the-longest-waiter.md`; TRN-B1, TRN-B2
- C3 (constraint): A wait counts against no limit and pauses the gate without spending a kill retry, a gone holder frees the turn, an unwritable home folder starts the command, and every wait ends in finite time. Source: criterion 4 of that file; TRN-B4, TRN-B5, TRN-B17, TRN-B19
- C4 (constraint): The engine names no workflow, no suite and no command of a repository. Source: EWB-B6 in `engine-workflow-boundary.spec.md`
- C5 (constraint): A preview calls a command heavy by `self_check_defer_share` alone and waits for nothing. Source: LTG-B3, TRN-B16
- C6 (constraint): Only a command the repository declared long, or its thread's records show long, waits. Source: TRN-B2, TRN-B25, TRN-B27
- C7 (constraint): A row kept for a command's duration is never reused by a call that asked for none. Source: CHK-B13, KIL-B23
- C8 (constraint): Runs that wait take the turn in the order they asked, and a waiting run that is gone gives up its place. Source: criteria 1 and 2 of that file
- C9 (constraint): A waiting run reads its place, the run it waits for and the number ahead as ids and numbers only. Source: criterion 3 of that file
- F1: Two runs' commands that a slow-down can push past their limits never run together.
- F2: Few new moving parts.
- F3: A command that is not long is not held up behind one that is.
- F4: A command with no declaration and no record is protected at its first start.
- F5: A quick run, such as a failure at once, does not leave a long command's next run unprotected.
- F6: How long a command takes is learned for every command a thread runs.
- F7: Runs in different repositories on one machine are covered.
- F8: A run that keeps moving up the queue is not paused because the queue is longer than a fixed number of seconds.
- F9: Every waiter, not only the first, is paused within a bounded time behind a holder that is stuck.
- F10: The operator reads the bound as one number in one setting.

## Options considered

### A. A queue by earliest ask, and a wait that ends after `command_turn_wait_s` seconds in which the turn passes to no other run

How it works: runs that wait are listed in a file of the turn's folder in the order of their first ask, the turn goes to the first live one and a dead entry is dropped; the count restarts each time the turn passes to another run.
For: C1, C8, C9, F2, F8, F9, F10. Against: a holder whose one command outlasts the setting pauses the first waiter, as it does today.

### B. The same queue, and a bound that grows with the number ahead

How it works: a wait ends after `command_turn_wait_s` times one plus the number of runs ahead when it asked.
For: C8, C9, F2, F10. Against: F8, since holders that each outlast the setting pause a run that moves up on schedule, and F9, since behind a stuck holder the last waiter waits longest.

### C. The same queue, and the fixed bound from the first ask

How it works: only the order and the place change, and the operator raises the setting for each queue by hand.
For: C8, C9, F2. Against: F8 and F10.

### D. No queue, and a larger default bound

How it works: only the default of `command_turn_wait_s` rises.
Against: breaks C8.

### E. A scheduler process that queues requests over a socket

How it works: a daemon owns the order and hands the turn to a requester.
Against: breaks C1.

## Decision

We will take option A. A gate's check, a run alone and a script start a long command only while their run holds the machine's turn: one turn for every run on the same home folder, held by one run at a time, shared by its commands, freed when the last ends or the holder's run lock is gone. A command is long when the repository's `tempergraph.commands.json` lists a prefix of it under `long_commands` or when its thread's records hold a run of it killed at its limit or longer than `command_turn_short_share` (0.25) of its seconds; any other command starts at once. Every finished command leaves a row, and no call reuses a row whose own call asked for none. A preview takes the turn only when no other run holds it or waits for it, otherwise leaves a long command to the gate without a wait, and `self_check_defer_share` alone decides what it calls heavy. Runs that wait take the turn in the order of their first ask, each run holding one place in files of the turn's folder; a run that has stopped waiting or is gone gives up its place; the record of a wait names its place, the number ahead and the holder's thread and prefix, and `status` and `why` show them. A wait counts against no limit; one that goes `command_turn_wait_s` (3,600 seconds) with the turn passing to no other run, counted from its ask or from the last pass if that was later, pauses the gate with reason `machine_busy`, a script's with reason `environmental`; a turn that cannot be taken starts the command without a wait. The behaviours are TRN-B1 to TRN-B27, TRQ-B1 to TRQ-B6, KIL-B22, KIL-B23, SCR-B13, LTG-B8, DUR-B21 and STD-B24.

## Decision rationale

- C1 is met: the queue is a file in a folder the turn already uses, written under the lock the turn file uses.
- C2 is met: a run alone finds the turn free or its own and no run waits, so each command starts at once (TRN-B1, TRN-B18, TRQ-B1), and a command that is not long never asks (TRN-B2).
- C3 is met: behind a stuck holder every waiter ends within `command_turn_wait_s` of its ask or of the holder's start, and every wait ends within the number of runs ahead plus one times that count (TRN-B7); TRN-B4, TRN-B5, TRN-B17 and TRN-B19 are as before.
- C4 is met: no rule names a workflow, a suite or a command.
- C5 is met: LTG-B8 reads rows and `self_check_defer_share` alone, and TRN-B16 leaves a long command to the gate.
- C6 is met: only a declared or recorded command waits. C7 is met by KIL-B23.
- C8 is met by TRQ-B1, TRQ-B5 and TRQ-B6. C9 is met by TRQ-B3 and TRQ-B4, which DUR-B21 and STD-B24 show.
- F1, F3, F5, F6 and F7 are met as the replaced record decided, and F4 is given up for a command with no declaration and no record; the queue changes none of them.
- F2 is met: one file in a folder the turn already uses, and no new process.
- F8 is met: the count restarts each time the turn passes to another run (TRN-B7). F9 is met: behind a stuck holder the turn passes to no other run, so each waiter is paused within the count of its ask.
- F10 is met: `run.command_turn_wait_s` keeps its key, range and default (TRN-B6).

## Consequences

- A wait can last longer than `command_turn_wait_s`, and at most the number of runs ahead plus one times that many seconds after its ask.
- A run whose spent wait is retried takes a place after every run that waits then, and a preview leaves a long command to the gate while a run waits for the free turn.
- The `turn_wait` record gains `place`, `ahead`, `holder` and `holder_prefix` on `waiting` and on the state `moved`, and `cut_short` on a wait ended with its check's worker.

## Risks

- A holder whose one command outlasts `command_turn_wait_s` pauses the run at the front of the queue though nothing is wrong. Limited by: the operator raises the setting for the longest single hold, not for a queue. Noticed by: `spent` records of `place` 1 with a `waited_s` near the setting.
- An entry of a run that is gone, or of a waiting process killed while its run lives, blocks the runs behind it. Limited by: an entry whose run lock is not held is dropped and a gone waiting process gives up its place within 5 seconds (TRQ-B5, TRQ-B6). Noticed by: a `taken` record more than 5 seconds after the turn was free.
- A run of an earlier release in the same home folder ignores the queue. Limited by: one engine version for the runs of a machine. Noticed by: `taken` records out of the order of their `waiting` records.
- The first start of a command that nothing shows long is not protected, so a suite run first beside another run's suite may be slowed past its limit and killed once; the owner accepted the price on 2026-12-06. Limited by: the declaration of the repository's suites and the row of the first run. Noticed by: a `command_killed` pause whose entry has `overlapped` true and a `last_finished_s` of null.
- A command not long in its records is slowed past its limit, or a declaration makes commands long that are not, or a holder's runner is lost while its command goes on. Limited by: the share of 0.25, a kill that makes the command long, whole-word prefixes, the command's own limit and TRN-B4. Noticed by: a `command_killed` pause whose `last_finished_s` is within the share, and `turn_wait` records of state `spent`.

## Assumptions

- A1: The records of a thread predict a command's next duration within the margin the share leaves. Check: compare the `duration_s` of consecutive rows of one command. If wrong: a long command is called not long and killed, or a short one waits for nothing.
- A2: A default of 3,600 seconds without the turn passing is longer than one holder's command, with the check's limit at its default of 1,800 seconds, so a run is paused for a person only when its holder is stuck. Check: the `waited_s` of `spent` records at `place` 1. If wrong: runs pause for a person that would have got a turn, or a stuck turn goes unnoticed for an hour.
- A3: Other runs slow a command at most fourfold. Check: compare the `duration_s` of rows marked `overlapped` with those that are not. If wrong: the share is lowered.
- A4: The home folder's file system supports the locks that the run lock needs (WSP-B9). Check: run `plugins/tempergraph/engine/tests/test_wait_lock_release.py` there. If wrong: TRN-B17 applies and that machine has no protection.
- A5: A repository's owner lists its long commands, since the owner accepted the unprotected first start of an undeclared long command. Check: the `command_killed` pauses of commands the file does not list. If wrong: a command with no record must wait, by a new record, or each unlisted suite is unprotected at its first start.
- A6: The runs ahead of a waiter take the turn one after another, so a turn that passes to no other run for the count is stuck. Check: compare the `holder` of `moved` records with the `taken` records. If wrong: a queue that moves with long gaps pauses its runs and the operator raises the setting.
- A7: A run paused for a spent wait may take a place at the end of the queue when it is retried, since the pause releases its run lock and with it its place. Check: ask the owner whether a retried run keeps the place of its first ask. If wrong: a record of paused waits that outlives the run is needed, and TRQ-B5 is rewritten.

## Revisit when

Issue #400 is closed
Issue #189 is closed
Issue #440 is closed
The `turn_wait` records of a month of runs show more waits that end `spent` than waits that end `taken`
A `command_killed` pause with `overlapped` true names a command nothing had marked long
