# Lost-runner hand-over

## Purpose

A thread whose runner was lost, so that its newest segment never wrote an exit, is handed to the improvement loop by one verb, `handover`, and by no other. `status`, `attention` and `why` write nothing for such a thread: they list it as waiting for hand-over and name the verb. This spec owns the verb's selection, its result and its exit codes and what `status` and `attention` show of a lost runner; what a hand-over records and starts is owned by [runs-without-a-final-exit](runs-without-a-final-exit.spec.md). Why a verb of its own, and what calls it: [ADR `a-lost-runner-is-handed-to-the-loop-by-a-verb-of-its-own`](../adr/a-lost-runner-is-handed-to-the-loop-by-a-verb-of-its-own.adr.md).

## Depends on

- `durability-and-resume.spec.md`: the status document (DUR-B11)
- `engine-cli.spec.md`: the selector of `status` (CLI-B12); a selector that names no thread (CLI-B29)
- `run-control.spec.md`: `stop` on a thread that is not running (RCT-B3)
- `runs-without-a-final-exit.spec.md`: a lost runner is a final exit (SIL-B29); recorded once (SIL-B30); a hand-over that cannot be recorded leaves nothing (SIL-B32)

## Does not own

- What a hand-over writes, which loop it starts and how often: `runs-without-a-final-exit.spec.md`
- The stop document and the verb it names: `stop-document.spec.md`
- The other keys of a status row: `durability-and-resume.spec.md`
- The other items of `attention`: `engine-cli.spec.md`

## Behaviours

### LRH-B1 No other verb hands a lost runner over

WHEN a verb other than `handover` runs THE engine SHALL hand no lost runner (SIL-B29) over to the loop.

- GIVEN a lost runner WHEN `status`, `status <thread>`, `attention` and `why <thread>` each run THEN every file of the state root and of the home folder keeps its hash, no ledger row records the thread, no ticket is written and no process starts
- GIVEN a lost runner WHEN `stop <thread>` runs THEN it exits 2 as [RCT-B3](run-control.spec.md) says and writes nothing

### LRH-B2 The verb takes what `status` takes

WHEN `handover [<selector>]` is given THE engine CLI SHALL hand over each lost runner (SIL-B29) among the threads that `status` lists for the same selector ([CLI-B12](engine-cli.spec.md)): the thread that a thread id or an alias names, the threads of the workflow that a workflow name names or, with no selector, every thread of the state root.

- GIVEN lost runners in workflows `a` and `b` WHEN `handover a` runs THEN those of `a` are handed over and those of `b` are not
- GIVEN two lost runners of one workflow WHEN `handover` names the thread of the first THEN only the first is handed over
- GIVEN a lost runner, a finished thread and a thread whose run lock is held WHEN `handover` runs with no selector THEN only the lost runner is handed over

### LRH-B3 The verb says what it did

WHEN `handover` has dealt with the threads it selected THE engine CLI SHALL print one JSON document with `schema_version` and `threads`, one entry for each lost runner it met, holding `thread_id` and `result`: `handed_over` for a segment it recorded, `already_handed_over` for one an earlier hand-over recorded and `failed` for one it could not record, and no entry for a thread that is not a lost runner.

- GIVEN a lost runner, a finished thread and a thread whose run lock is held WHEN `handover` runs THEN `threads` holds one entry, for the lost runner, with `result` `handed_over`
- GIVEN a lost runner that an earlier `handover` recorded WHEN `handover` runs a second time THEN its entry reads `already_handed_over` and nothing is written
- GIVEN a lost runner and a ledger that cannot be written WHEN `handover` runs THEN its entry reads `failed` and nothing is recorded for the thread ([SIL-B32](runs-without-a-final-exit.spec.md))

### LRH-B4 The verb's exit code

WHEN `handover` ends THE engine CLI SHALL exit 5 when an entry reads `failed`, exit 2 before any write when its selector names no thread, as [CLI-B29](engine-cli.spec.md) says of a reader, and exit 0 in every other case.

- GIVEN a state root with a lost runner and one with none WHEN `handover` runs on each THEN both exit 0, the second with no entry
- GIVEN a lost runner and a ledger that cannot be written WHEN `handover` runs THEN it exits 5
- GIVEN a selector that is not a workflow name and names no thread WHEN `handover` runs THEN it exits 2 before any write

### LRH-B5 `status` and `attention` name the verb

WHEN `status` or `attention` reads a lost runner (SIL-B29) whose segment no hand-over has recorded (SIL-B30) THE engine CLI SHALL name `tempergraph handover <thread>` for it, in the thread's row of `status` as `hand_over` ([DUR-B11](durability-and-resume.spec.md)) and in `attention` as the command of an item of kind `lost_runner`.

- GIVEN a lost runner whose newest record is 6 days old, the window being at its default of 7 days WHEN `status <thread>` runs THEN its row holds `hand_over` with `tempergraph handover <thread>`
- GIVEN that thread WHEN `attention --json` runs THEN `items` holds one item of kind `lost_runner`, with that command and the age of the thread's newest record
- GIVEN that thread after `handover` recorded it, and a lost runner whose newest record is 8 days old WHEN `status` and `attention` run THEN neither names the verb for either

### LRH-B6 A lost runner is shown without text of its run

WHEN `status`, `attention` or `handover` shows a lost runner THE engine CLI SHALL show no text of the thread's request, outputs, feedback or records.

- GIVEN a lost runner whose request, outputs, feedback and check notes each hold a distinct canary word WHEN `status`, `attention` and `handover` run THEN no canary word is in any of their output

## Acceptance criteria

- LRH-AC1 (LRH-B1): With the hash and size of every file of a fixture state root and of the home folder taken before and after, `status`, `status <thread>`, `attention` and `why <thread>` on a fixture lost runner leave them unchanged, no ledger row records the thread, no ticket is written and no process starts, and `stop <thread>` exits 2 and leaves them unchanged too
- LRH-AC2 (LRH-B2): On a fixture state root with lost runners in two workflows, `handover` with a workflow name hands over only the lost runners of that workflow, with a thread id only that thread and with no selector every one, and writes nothing for a finished thread or a thread whose run lock is held
- LRH-AC3 (LRH-B3): On a fixture state root with a lost runner, a finished thread and a thread whose run lock is held, `handover` prints one entry, for the lost runner, with `result` `handed_over`; a second run prints it with `already_handed_over` and writes nothing; with a fixture ledger that cannot be written the entry reads `failed`
- LRH-AC4 (LRH-B4): `handover` exits 0 on a fixture state root with a lost runner and on one with none, 5 when the fixture ledger cannot be written and 2 before any write for a selector that names no thread
- LRH-AC5 (LRH-B5): On a fixture lost runner whose newest record is 6 days old, `status <thread>` holds `hand_over` with `tempergraph handover <thread>` and `attention` lists one item of kind `lost_runner` with that command; after `handover` recorded it, and for a fixture lost runner whose newest record is 8 days old, neither names the command
- LRH-AC6 (LRH-B6): A canary word placed in the request, an output, the feedback and the check notes of a fixture lost runner is in no output of `status`, `attention` or `handover`
