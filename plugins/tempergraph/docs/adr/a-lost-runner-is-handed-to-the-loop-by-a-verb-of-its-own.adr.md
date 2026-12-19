# A lost runner is handed to the loop by a verb of its own

## Context

This record replaces the record [A thread that ends without a final exit](a-thread-that-ends-without-a-final-exit-is-handed-to-the-loop.adr.md) and restates what still holds of its decision.

That record made `status`, `stop` and `attention` hand a lost runner to the loop the first time they read it, so verbs that people, agents and the monitor call only to look at runs could write a ledger row and start a paid loop. The owner decided on issue #319 that the write moves to a verb named for it and that the read verbs write nothing, and chose a new record in place of the old one.

## Current state

- The replaced record decides that `status`, `stop` and `attention` hand a lost runner over, once per thread (`plugins/tempergraph/docs/adr/a-thread-that-ends-without-a-final-exit-is-handed-to-the-loop.adr.md`, lines 21 to 26).
- One function writes the ledger row and the records of an exit for the lost segment and hands it to the loop once per thread (`plugins/tempergraph/engine/src/tempergraph/improve/lost.py`, lines 58 to 119). `status` without `--detail`, `stop` and `attention` call it, and `why` does not (`plugins/tempergraph/engine/src/tempergraph/cli/main.py`, lines 957 to 987, 1151 to 1161 and 1287; `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py`, lines 471 to 477).
- Five behaviours carry an exception for it: [DUR-B4](../specs/durability-and-resume.spec.md), [CLI-B6, CLI-B8](../specs/engine-cli.spec.md), [OVR-B15](../specs/overview.spec.md) and [RCT-B3](../specs/run-control.spec.md); [CLI-B12](../specs/engine-cli.spec.md) says `status` writes nothing.
- A `status` row shows nothing of a lost runner (`plugins/tempergraph/engine/src/tempergraph/durability/status.py`, lines 162 to 246), `attention` lists what waits on a person (`plugins/tempergraph/engine/src/tempergraph/observe/attention.py`, lines 29 to 70), and the stop document names `tempergraph status <thread>` ([STD-B5](../specs/stop-document.spec.md)).
- The monitor runs `status --json` every 5 seconds while a run is alive (`plugins/tempergraph-monitor/docs/specs/data-sources.spec.md`, line 22). The engine's schedules fire workflows and orchestrations, not verbs ([overview](../specs/overview.spec.md), goal G14).

## Forces

- C1 (constraint): No read verb writes or spends for a lost runner, and CLI-B12 holds with no exception. Source: the owner's decision on #319, in `batch-queue/tasks/o1c2-a-lost-runner-is-handed-over-by-a-verb-of-its-own.md`, criterion 1
- C2 (constraint): A lost runner is still handed to the loop when someone asks, with SIL-B29 to SIL-B31 unchanged. Source: the same criterion and `docs/tasks/o1c2.triage.md`, assumption A1
- C3 (constraint): The hand-over is a verb named for it. Source: the same criterion
- C4 (constraint): A lost runner that nobody hands over is seen. Source: the owner's answer to this decision
- F1: A lost runner reaches the loop soon after it is lost, so its findings are made ([research F7](../research/does-the-improvement-loop-find-what-a-reviewer-finds.rsrch.md))
- F2: Spending needs someone's act, and looking never spends
- F3: One command that a person finds where they look
- F4: Little to build: no new process, clock or setting

## Options considered

### A. Keep it: `status`, `stop` and `attention` hand over

How it works: nothing changes.
For: a lost runner reaches the loop within seconds of a look (F1), and nothing is built (F4). Against: breaks C1 and C3, and a look can spend (F2).

### B. A verb of its own, named by the read verbs (chosen)

How it works: `handover [<selector>]` runs the one function over the selected threads and prints what it did; `status`, `attention` and `why` list a lost runner that awaits it, with the command.
For: C1 to C4 hold, the command is one (F3), and only an act spends (F2). Against: a lost runner that nobody hands over gets no loop (F1), and a verb word and three listings are built (F4).

### C. Hand over when `resume` starts

How it works: `resume` records a lost segment before it starts a new one.
For: no read verb writes (C1), and no verb is added (F4). Against: a thread that nobody resumes is never recorded (F1, C4), and the verb is not named for it (C3).

### D. A sweep by each tick of the schedule trigger

How it works: the optional trigger hands over the lost runners of the machine.
For: nobody has to ask (F1), and no read verb writes (C1). Against: a fresh install has no trigger (F1, C4), it spends with nobody asking (F2), and no verb is named for it (C3).

### E. A sub-action, `improve handover`

How it works: the same function under `improve`.
For: no new top-level verb word (F4). Against: `improve` holds the loop's data and proposals, and the verbs that operate a run sit at the top level beside `stop` and `wait` (F3).

## Decision

We will hand a lost runner to the loop only through the verb `handover` (option B), and no other verb hands one over. Of the replaced decision these parts hold and are restated:

- A person's stop of a paused thread, at a gate or before a unit named by `--pause-before`, is an exit with code 4 and reason `person`, and the findings of the thread's earlier pauses reach the loop as [SIL-B27 and SIL-B28](../specs/runs-without-a-final-exit.spec.md) state.
- A runner gone without an exit is written as an exit with code 5 and reason `runner_lost` when `handover` selects it, at most 7 days after its newest record, with no grace period; killed, crashed and timed out are one case ([SIL-B29](../specs/runs-without-a-final-exit.spec.md)).
- That hand-over starts the loop once per thread: a resume neither resets it nor cancels it, a later segment that is lost again is recorded and starts no loop, and a later final exit starts its loop as every final exit does ([SIL-B30, SIL-B31](../specs/runs-without-a-final-exit.spec.md)).
- The engine writes no `run_exit` for the lost segment, so `health.orphaned` keeps saying that the process died.

What changes: `handover [<selector>]` takes what `status` takes, prints one entry for each lost runner and exits 5 when one could not be recorded ([LRH-B2 to LRH-B4](../specs/lost-runner-hand-over.spec.md)). `status` and `attention` list a lost runner that awaits hand-over with `tempergraph handover <thread>`, `why` names it ([LRH-B5](../specs/lost-runner-hand-over.spec.md), [STD-B5](../specs/stop-document.spec.md)), and none of the four, `stop` included, writes or starts anything for it ([LRH-B1](../specs/lost-runner-hand-over.spec.md)).

What calls the verb in practice: a person who read the command in `status`, `attention` or `why`; an agent that its person asked to keep runs going, under the `operate` skill; or a job that the person sets in the operating system's scheduler to run `tempergraph handover` with no selector. The engine installs no such job.

A lost runner that nobody hands over stays listed, in `status`, in `attention` and in `why`, until a hand-over records it, its thread is resumed or its newest record is older than 7 days. After that it is not listed and its segment is never recorded.

## Decision rationale

- C1: met. Only `handover` writes for a lost runner.
- C2: met. `handover` runs the function of today under its window and its once rules.
- C3: met. The verb is `handover`.
- C4: met. The three read verbs list or name a lost runner that awaits hand-over until it is recorded, resumed or 7 days old.
- F1: given up in part. A lost runner that nobody hands over within 7 days gets no loop; the listing and a scheduled `handover` limit it.
- F2: met. A loop starts only when someone runs the verb.
- F3: met. The read verbs print the one command, and the help lists the verb under `Operate runs`.
- F4: met in part. A verb word, a row key and an item kind are built; no process, clock or setting is.

## Consequences

- Looking at runs never writes or spends: the monitor's polls of `status` start nothing, and the five exceptions leave the specs.
- More lost segments stay unrecorded than under the replaced record. A thread resumed before it is handed over keeps its lost segment unrecorded for good; whether `resume` should hand it over is an open question of [self-improvement](../specs/self-improvement.spec.md).
- The `run` and `troubleshoot` skills and the guide on improving workflows stop describing a write by `status`, and `troubleshoot` is read-only with no exception.
- `handover` becomes a reserved verb word ([CLI-B2](../specs/engine-cli.spec.md)).

## Risks

- Lost runners go unhanded because nobody runs the verb within 7 days. Limited by: the listing in three read verbs and a scheduled `handover`. Noticed by: a thread whose detail shows `health.orphaned` and whose ledger holds no `runner_lost` row once the window has passed.
- An agent hands over on its own and spends. Limited by: the `operate` skill's rule of a mandate (`plugins/tempergraph/skills/operate/SKILL.md`, lines 14 and 15), the loop's caps (SRV-B21, SIL-B20, `TEMPERGRAPH_LOOP=off`) and the caller that the verb records ([CLI-B16](../specs/engine-cli.spec.md)). Noticed by: the caller block of the hand-over's first record.

## Assumptions

- A1: A person, an agent or a job runs `handover` within 7 days of the loss. Check: count the lost segments of real runs that pass the window with no `runner_lost` row. If wrong: killed runs lose their findings, and option D is reconsidered
- A2: No workflow is named `handover`. Check: list the registered workflows. If wrong: that workflow cannot be run by its name
- A3: A new key in a `status` row breaks no reader, as rows already gain keys ([DUR-B17](../specs/durability-and-resume.spec.md)). Check: run the monitor's tests on a row with the key. If wrong: the monitor changes first

## Revisit when

Real runs show lost segments whose window passed with no `runner_lost` row, or a person asks that `resume` or `wait` hand a lost runner over.
