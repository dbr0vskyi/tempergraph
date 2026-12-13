# A thread continues another from an adjustment given at its start

Stands beside [`a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it`](a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it.adr.md), which decides that a change to a criterion is made outside the run and leaves the continuing of an adjusted task as separate work; this record decides how that work is done.

## Context

A caller who adjusts a task outside a run, and goes on from the earlier work, today starts a new thread by hand under a new task id: the link to the earlier thread is lost, a criterion the caller left out is nowhere marked as not met, and nothing counts it. The owner decided on 2026-12-05 that after an adjustment a new run starts from the adjusted request and from the old run's branch, that the old run ends with its task as written, and that a criterion left out is listed as not met, never shown or counted as met, and counted per run (`batch-queue/tasks/h2c-a-continued-thread-starts-from-the-adjusted-request-and-lists-what-was-left-out.md`). This record does not replace the accepted record and weakens nothing it states. The rules are in [`thread-continuation.spec.md`](../specs/thread-continuation.spec.md), [`run-outcome.spec.md`](../specs/run-outcome.spec.md) (OUT-B37, OUT-B38), [`central-run-stats.spec.md`](../specs/central-run-stats.spec.md) (CST-B25, CST-B26) and [`criteria-stay-as-stated.spec.md`](../specs/criteria-stay-as-stated.spec.md) (CRS-B5).

## Current state

- The accepted record says that continuing an adjusted task as a new run is separate work it does not build (`plugins/tempergraph/docs/adr/a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it.adr.md`, Consequences).
- A rerun is the one link between two threads: `rerun_of` in `run_started`, a `lineage.json` in the source's run folder and a copy of the source's resolved input (RRN-B8 and RRN-B17 in `plugins/tempergraph/docs/specs/reruns-and-feedback.spec.md`; `run/rerun.py` lines 204-206 and 249 under `plugins/tempergraph/engine/src/tempergraph/`).
- A start at a branch tip exists as `--worktree-base ref:<name>`, with `base_branch` the pull request base, and it links nothing (WTR-B21 in `plugins/tempergraph/docs/specs/worktree-mode.spec.md`; `workspace.py` lines 222-232).
- `resume` and `rerun` take no request word and the `resume` parser has no `--input`, though CLI-B10 lists it (`cli/main.py` lines 127-179; CLI-B10 in `plugins/tempergraph/docs/specs/engine-cli.spec.md`).
- A file request is recorded by its path and no digest of its content (`catalog.py` lines 127-133).
- The outcome record's verdict reads the final criteria only (OUT-B18 in `plugins/tempergraph/docs/specs/run-outcome.spec.md`; `run/outcome_record.py` lines 108-121), and no row or figure counts a criterion left out (CST-B9 in `plugins/tempergraph/docs/specs/central-run-stats.spec.md`; `observe/rows.py` lines 225-243).
- The caller block holds no request or reason text (PRV-B16 in `plugins/tempergraph/docs/specs/caller-provenance.spec.md`), and an agent's decision names one of six reason words (CLI-B24 and CLI-B30 in `plugins/tempergraph/docs/specs/decision-reasons.spec.md`).

## Forces

- C1 (constraint): Nothing inside a run changes what a gate's criteria say; a change to a criterion is made outside the run. Source: the accepted record, and CRS-B1 to CRS-B4 in `plugins/tempergraph/docs/specs/criteria-stay-as-stated.spec.md`
- C2 (constraint): The engine reads no request text; a criterion of the task is a label the caller gives with a reason. Source: `batch-queue/tasks/h2c-a-continued-thread-starts-from-the-adjusted-request-and-lists-what-was-left-out.md`
- C3 (constraint): The engine names no workflow. Source: EWB-B2 in `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`
- C4 (constraint): The earlier thread is unchanged by a continuation. Source: criterion 1 of `batch-queue/tasks/h2c-a-continued-thread-starts-from-the-adjusted-request-and-lists-what-was-left-out.md`
- C5 (constraint): A sink row holds numbers, names from fixed lists and hashes, never free text. Source: CST-B11 in `plugins/tempergraph/docs/specs/central-run-stats.spec.md`
- F1: A continuation by hand becomes a recorded, countable act
- F2: A criterion left out is never shown or counted as met
- F3: No adjustment is dropped silently, and none takes effect without its record on a new thread
- F4: Little new machinery and little change to the words and closed lists that exist

## Options considered

### A. The adjustment is given at the start of a new thread that names the one it continues

How it works: `run --continues <thread>` takes entries of a label and a reason, starts at the earlier branch's tip through the existing `ref:` base, writes `continues` in the start record, status and detail, lists `left_out[]` in the outcome record with the verdict at most `met_with_open`, adds a count to the rows, and makes `resume` and `rerun` refuse a changed task.
For: C1 to C5, F1, F2, F3. Against: F4 in part (new options, one file digest, two row fields).

### B. Keep continuing by hand under a new task id

How it works: the caller starts `run --worktree-base ref:<branch>` with a new task id and writes the adjustment in a note, as today.
For: F4. Against: F1 (no link), F2 (nothing marks a criterion left out) and F3 (`resume` and `rerun` stay open to a changed task).

### C. The adjustment is given to the same thread with `resume`

How it works: `resume` takes the entries and the thread's later gates and outcome use them.
Against: breaks C1 and C4, since the run would hold and apply an adjustment and the thread would change.

### D. The engine reads the request and finds the criteria left out

How it works: the engine parses the adjusted request and compares its criteria with the earlier request's.
Against: breaks C2 and C3, since it needs a request grammar that every workflow shares.

### E. A new verdict word for a run that left a criterion out

How it works: option A with a verdict such as `met_with_left_out` in place of `met_with_open`.
For: F2 (a program that counts `met` and `met_with_open` as met never counts the run). Against: F4 (the verdict type, OUT-B19, OUT-B26 and the sets of met words in the improvement code change).

## Decision

We will take option A: a thread continues another when its start names it with `--continues` and gives the adjustment as labels with reasons; the engine reads no request text, the earlier thread is not written, a left-out criterion is listed as not met and caps the verdict at `met_with_open`, its count is a number in the rows, and a thread that exists refuses a changed task.

## Decision rationale

- C1 is met: the caller gives the adjustment before any gate, no part of a run writes it, and CRS-B5 pins that each gate is graded by the criteria its content states.
- C2 is met: an entry is a label and a reason, and the engine checks only their form (CTN-B2).
- C3 is met: the rules say thread, criterion, branch and gate, and no workflow.
- C4 is met: a continuation writes nothing in the earlier thread's folder (CTN-B9), so no `lineage.json` of the earlier thread is written, unlike a rerun's source.
- C5 is met: only the count `criteria_left_out` reaches a sink row (CST-B25); labels and reasons stay in the local records.
- F1 is met by `continues` in `run_started`, status and detail, and by the count in the rows and `stats`.
- F2 is met for the criterion, which is listed with the status `left_out` and read as met by nothing, and for the run: the verdict is never `met`, and no met rate, met share or trial measure that counts `met_with_open` counts a record that lists a criterion left out (OUT-B39).
- F3 is met: `resume`, a rewind and `rerun` refuse a changed task and a request file whose bytes changed (CTN-B11, CTN-B13).
- F4 is met in part: the base, the verdict words and the closed lists of rows stay, and the cost is the options, one digest and two row fields.

## Consequences

Continuing an adjusted task is a recorded act that status, detail and the outcome record show and `stats` counts. A request file that a thread started with can no longer be edited and resumed; the edit goes to a new thread. An adjusted request file has to exist at the earlier branch's tip, since a file request is read at the base ref. A run that left a criterion out reads `met_with_open` beside runs that are open for another reason, and only `left_out[]` and the count tell them apart; a reader of the verdict word alone still counts it as met.

## Risks

- A caller leaves a criterion out to get a passing run. Limited by: the gates grade by the content's criteria (CRS-B5), the verdict is never `met`, and the entry holds who gave it and the reason. Noticed by: `criteria_left_out` per workflow in `stats`.
- A request file edited for a harmless reason blocks `resume`. Limited by: the refusal says to continue with `run --continues`, and a file that is gone is not refused. Noticed by: refusals of `resume` that name the request file.
- A label that names no criterion is counted. Limited by: a label is the caller's own name and the engine reads no request text (CTN-B2). Noticed by: a count that differs from the number of criteria the request holds.

## Assumptions

- A1: The adjustment is part of the request a caller gives at the start, so no part of a run writes it and CRS-B1 to CRS-B4 hold. Check: CRS-AC4 and CTN-AC3. If wrong: CRS needs an exception and this record is replaced whole.
- A2: Capping at `met_with_open` and leaving such a record out of every met count (OUT-B39) is enough without a new verdict word. Check: the owner's reading of the first `stats` output with the count. If wrong: option E replaces this record.
- A3: The branch a thread recorded is the branch its worktree used (`run/rerun.py` lines 195-201 read it from the thread's `workspace`). Check: CTN-AC2. If wrong: CTN-B5 reads another field.

## Revisit when

Runs with a left-out criterion are more than a quarter of the runs of one workflow over 20 runs after the change
A lasting ruling given with `resume` is allowed to stand in for an adjustment of a criterion
