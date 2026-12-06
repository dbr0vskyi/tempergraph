# A long command takes a turn that every run on the machine shares

Replaced by [`a-command-takes-the-machines-turn-unless-its-records-show-it-short`](a-command-takes-the-machines-turn-unless-its-records-show-it-short.adr.md), which restates this record's decision on the turn and changes which commands take it. This record stays as it was accepted and holds the options and the reasons.

## Context

Runs that share one machine slow each other's long verification commands, and a command slowed past its limit is killed for it: two runs' suites ended each other twice in one day, and a suite that takes 18.5 minutes alone was killed again in its run alone while another run's suite ran ([issue 400](https://github.com/dbr0vskyi/tempergraph/issues/400), [issue 189](https://github.com/dbr0vskyi/tempergraph/issues/189)). A run alone is alone only within its own run (KIL-B9). The owner answered on 2026-12-04 that the engine queues a request so that two runs' gates can share the machine (`batch-queue/tasks/g1-gates-share-the-machine.md`, line 3). This record does not replace [`a-preview-leaves-a-command-that-cannot-finish-to-the-gate`](a-preview-leaves-a-command-that-cannot-finish-to-the-gate.adr.md): it takes that record's call of a heavy command from recorded durations and adds a place where such commands take turns.

## Current state

- A command's limit counts from the start of its process, and the engine ends its process group at the limit (`plugins/tempergraph/engine/src/tempergraph/run/commands.py` lines 179-203, CHK-B12).
- A check has one clock for all its commands, set when the check starts, and a command is given the smaller of its own limit and the seconds left on it (`plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 118-120, 165 and 581, CHK-B12, CHK-B16).
- `retry` at a `command_killed` pause runs each killed command by itself in the engine's own process, and nothing in that run waits for another run (KIL-B9; `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 1687-1718).
- A preview reads the thread's `command_runs.jsonl` and leaves a command to the gate when its latest run was killed or ran past a share of the seconds it can be given, and the gate's own check has no such rule (LTG-B3, LTG-B4; `plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 166-169 and 235-248).
- A run holds an operating-system lock for its thread that the system frees when the process ends however it ends, and `is_held` probes it without creating it (WSP-B9, DUR-B4; `plugins/tempergraph/engine/src/tempergraph/durability/lock.py` lines 63-93 and 124-138).
- An exclusive lock that waits and then gives up exists, and the loop's issue cap already takes such locks in the home folder (`plugins/tempergraph/engine/src/tempergraph/durability/lock.py` lines 96-113; `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` lines 1234-1241, ICAP-B12).
- The home folder is the one place every state root on a machine shares, and a thread's runs write lock files in it beside their other files (`plugins/tempergraph/engine/src/tempergraph/store/layout.py` line 66, LOS-B10, LOS-B20, LOS-AC6).
- Observers read append-only files and read-only verbs, with no socket and no daemon ([ADR `observers-read-files-not-sockets`](observers-read-files-not-sockets.adr.md)).
- The suite of this repository can be run in shares with `--shard K/N`, each share a command with its own limit (TST-B21).

## Forces

- C1 (constraint): No socket and no daemon. Source: [ADR `observers-read-files-not-sockets`](observers-read-files-not-sockets.adr.md)
- C2 (constraint): A run that has the machine to itself changes in nothing: the same start, the same limits, no wait in its records, and a command the engine does not know to be long never waits. Source: criterion 4 of `batch-queue/tasks/g1-gates-share-the-machine.md`
- C3 (constraint): The wait is bounded and ends in a pause of its own that spends none of the kill retries, and a holder that is gone frees the turn. Source: criterion 3 of `batch-queue/tasks/g1-gates-share-the-machine.md`
- C4 (constraint): The engine names no workflow. Source: EWB-B6 in `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`
- F1: Two runs' long commands do not slow each other past their limits.
- F2: Few new moving parts: the records and the locks the engine already has.
- F3: Runs in different repositories on one machine are covered.
- F4: A short command is not held up behind a long one.
- F5: The first start of a command that has no record is protected.

## Options considered

### A. One turn in the home folder for commands the records call long

How it works: a run takes an operating-system lock in the home folder before it starts a command that its thread's records call long, shares it with its other commands and gives it up when the last of them ends; a waiter of another run polls, asks the holder's run lock whether the holder is gone, records its wait and, past a run setting's seconds, stops and pauses the gate.
For: F1, F2 (the run lock, the exclusive lock and the thread's records), F3 and F4. Against: F5, and one run at a time leaves a machine with room for two idle.

### B. Shares of the suite

How it works: each repository lists several shorter commands in its commands file in place of one (`--shard K/N`, TST-B21).
For: F2, as the engine changes nothing. Against: F1 (two runs still slow each other), F3 (each repository must change, and a suite may not split) and no wait is shown, which criterion 2 of the task asks for.

### C. One turn for each state root

How it works: the same lock under the state root, shared by the threads of one repository.
For: F2 and F4. Against: F3, since two repositories on one machine still contend, and F1 with them.

### D. A service that hands out turns

How it works: a process on the machine keeps a queue and answers each run over a socket.
Against: breaks C1.

### E. Every command takes the turn

How it works: every command a check starts, long or not, takes the turn.
For: F1 and F5. Against: breaks C2, since a short command and a first start would wait, and F4.

## Decision

We will take option A. A gate's check and a run alone start a long command only while their run holds the machine's turn, one turn for every run that uses the same home folder, held by one run at a time and shared by that run's commands. The turn is freed when the last of them ends or when the holder's run lock is no longer held; the seconds of a wait count against no limit; a preview never waits; and a wait that passes `command_turn_wait_s` pauses the gate with reason `machine_busy`. The behaviours are TRN-B1 to TRN-B24 in `plugins/tempergraph/docs/specs/command-turns.spec.md`, and LTG-B8 says which commands are long.

## Decision rationale

- C1 is met: the turn is a lock file and the wait is read from the run log, with no socket and no daemon.
- C2 is met: a command that is not long never waits (TRN-B2), one that finds the turn free or held by its own run, as parallel items do, starts without a wait (TRN-B15, TRN-B18), its limits are unchanged (TRN-B5), and a turn that cannot be taken starts the command (TRN-B17).
- C3 is met: the bound is a run setting and its end is a pause that charges nothing (TRN-B6 to TRN-B9), and a holder whose run lock is released frees the turn (TRN-B4).
- C4 is met: no rule names a workflow.
- F1 is met for every command the records call long, and given up for a start the records do not show.
- F2 is met: a lock helper, the run lock and `command_runs.jsonl` are the only parts, plus one record kind.
- F3 is met: the home folder is shared by every state root.
- F4 is met: only a long command takes the turn.
- F5 is given up: the first start of a command with no record waits for nothing, and when it is killed the kill and its run alone (KIL-B9), which takes the turn, protect the next start.

## Consequences

- A long command waits at most as long as `command_turn_wait_s` says, and `status`, `wait` and `why` show the wait while it lasts.
- The clock of a check stops while it waits, so a long wait cannot kill the command that waited.
- A run's long commands start together and two runs' take turns, so a machine with room for two runs' commands holds one run's at a time.
- A preview leaves a long command to the gate while another run holds the turn, and the gate's own check takes its turn.
- The first run of a command in a thread is not protected, and nothing is read from other threads' records.

## Risks

- A holder's runner is lost while its command goes on as a process of its own, and the next run takes the turn at once. Limited by: the command's own limit ends it, and a run killed by the overlap pauses with `command_killed`. Noticed by: a `command_killed` pause that follows a `turn_wait` record of state `taken` while an older run's lock was released.
- A waiter loses the turn to later askers until its bound passes. Limited by: the bound and the pause with `retry`. Noticed by: `turn_wait` records of state `spent`.
- The home folder lies on a file system without operating-system locks. Limited by: a turn that cannot be taken starts the command without a wait (TRN-B17). Noticed by: `command_killed` pauses of runs that overlapped.

## Assumptions

- A1: The records of a thread predict a command's next duration within the margin the share leaves (the assumption of the record on the preview). Check: compare the `duration_s` of consecutive finished rows of one command. If wrong: commands are called long that are not and wait for nothing, or are missed and killed.
- A2: A default of 3,600 seconds covers two long commands ahead of a run before a person is asked, with the check's limit at its default of 1,800 seconds. Check: the `waited_s` of records of state `taken`. If wrong: runs pause for a person that would have got a turn, or a stuck turn goes unnoticed for an hour.
- A3: The file system of the home folder supports the operating-system file locks that the run lock already needs (WSP-B9). Check: run `plugins/tempergraph/engine/tests/test_wait_lock_release.py`, which needs the run lock to release, on that machine. If wrong: TRN-B17 applies and that machine has no protection.

## Revisit when

The `turn_wait` records of a month of runs show more waits that end `spent` than waits that end `taken`
Issue #189 is closed
