# A run is a thread, counted under the versions of its first segment

## Context

The run statistics aggregate ([RSA](../specs/run-statistics-aggregate.spec.md)) counts runs from published rows, which hold one row for each segment of a thread. A thread that pauses and resumes can run its segments on different engine versions and workflow versions, so the aggregate must say what a run is, which segment decides a thread's version, and whether a cause is counted per thread or per segment. The choice fixes every per-version figure and every comparison between files built at different times, and it differs from the way the engine counts a cause for its own loop, so it will be questioned and is costly to change once numbers have been read.

## Current state

- Published rows hold one line for each segment that ended, keyed by machine, thread id and segment (`batch-queue/tasks/ss1-aggregate-from-published-rows.md`, section Measured).
- The engine counts each record of a run log under the version of the segment that holds it, and a run once under every version one of its segments ran on ([CRV-B2](../specs/cause-rates-by-version.spec.md); `plugins/tempergraph/engine/src/tempergraph/improve/rates.py` lines 60-119).
- The engine's run row gives the cost, running time and repeats of one segment, and its supervision counters give the thread's record so far (`plugins/tempergraph/engine/src/tempergraph/observe/rows.py` lines 161-243; `plugins/tempergraph/engine/src/tempergraph/run/supervision.py` lines 36-107; [SUP-B10](../specs/supervision-metrics.spec.md)).
- In the earlier hand-built count 8 of 65 threads changed version between segments, and most versions hold 2 to 7 threads (`batch-queue/tasks/ss1-aggregate-from-published-rows.md`, section Measured; `batch-queue/tasks/ss3-site-friction-and-versions.md`, section Measured).
- A version with fewer than 10 runs is shown as counts only, never as a rate (`batch-queue/HANDOVER.md`, section "Decided 2026-12-05, the run statistics page (D44)", decision 1), and the engine states no cause rate under `rate.min_runs` ([CRV-B7](../specs/cause-rates-by-version.spec.md)).
- No spec counts a thread's figures under one version: searched `plugins/tempergraph/docs/specs` for "first segment", "cumulative" and "per thread".

## Forces

- C1 (constraint): a thread is one run, and every figure is counted per run. Source: criterion 5 of `batch-queue/tasks/ss1-aggregate-from-published-rows.md`
- C2 (constraint): the figures come from the published rows alone, so the rule may use no record the rows do not hold. Source: criterion 1 of `batch-queue/tasks/ss1-aggregate-from-published-rows.md`
- C3 (constraint): a version with fewer than 10 runs shows counts only, so the count in a version's cell is a count of whole runs. Source: decision 1 of D44 in `batch-queue/HANDOVER.md`
- F1: each run is in one cell of a kind of group, so that the cells of the versions add up to all runs and "4 of 7" reads as runs.
- F2: a pause or a failure counts against the version that produced it, as the engine's cause rates do.
- F3: a thread's cell does not move when a later segment is published, so a file rebuilt later keeps the cell of a run it already held.
- F4: the rule is one sentence and a small fixture proves it.

## Options considered

### A. Per thread, the first segment decides

How it works: all figures of a thread are counted under the engine version and the workflow version of its first published segment, the one with the lowest segment number among its rows.
For: C1, C2, C3, F1, F3, F4. Against: F2, because the friction of later segments on a newer version counts against the version the run started on.

### B. Per thread, the last segment decides

How it works: all figures of a thread are counted under the versions of its last published segment.
For: C1, C2, C3, F1, F4. Against: F2, because a new version is charged with the pauses that older versions raised in threads it only finished; F3, because a thread moves to another cell when a later segment is published.

### C. Per segment, on the segment's own version

How it works: each record is counted under the version of the segment that holds it, and a thread is one run of every version one of its segments ran on, as [CRV-B2](../specs/cause-rates-by-version.spec.md) counts.
For: C2, F2. Against: C3, because a cell then holds parts of runs and "4 of 7" no longer reads as runs; F1, because a run is in several cells and the versions' runs add up to more than all runs; F3, because a thread enters another cell when a later segment is published.

## Decision

We will count a thread as one run, under the engine version and the workflow version of its first published segment, with all of its figures, and count a cause per thread: the answers of a cause per run, never per segment.

## Decision rationale

- C1: met, a thread is one run in every group.
- C2: met, the rule reads the segment number and the versions of the rows only.
- C3: met, a cell counts whole runs and the cells of a kind of group partition the runs.
- F1: met, a run is in one group of each kind.
- F2: given up. The friction of a later segment on a newer version counts against the version the run started on. The engine's own cause rates keep counting per segment for the loop ([CRV-B2](../specs/cause-rates-by-version.spec.md)), which this record leaves as it is.
- F3: met, the first published segment of a thread does not change when later ones are published.
- F4: met, "the first segment decides" is one sentence and one fixture.

## Consequences

- The versions' runs add up to all runs, so a reader can print "n of N" for a version.
- A cell of a cause, a decision or a step holds whole runs and so never exceeds its denominator; the number of answers is a separate figure with its own name, never a `{count, denominator}` pair. (Operator's decision at landing, open to the owner's correction.)
- A version's cell fills as threads start on it, so it lags a release.
- The public figures and the engine's cause rates can differ for a thread that changed version; the file names its rule set, so a reader can tell which rule counted.
- Counting per segment later would give another file from the same rows, under another rule set name.

## Risks

- A thread that starts on an older version and is fixed by a newer one adds its friction and its finish to the older version's cell. Limited by: the rule set is named in the file and its rules are stated beside it, and few threads change version. Noticed by: comparing a version's cell with the engine's `improve rates` rows for the same cause.
- A thread whose first segments were never published is counted under the version of its earliest published segment. Limited by: the rule says the lowest segment number among its rows. Noticed by: a thread in the rows whose lowest segment number is not 0.

## Assumptions

- A1: the first published segment of a thread ran on the version that started it. Check: the lowest segment number of each thread in the rows is 0. If wrong: a thread with missing early segments counts under a later version.
- A2: threads that change version stay few. Check: count the threads of the rows whose segments ran on more than one version. If wrong: old versions are charged for much later work and this decision is reopened.

## Revisit when

More than a quarter of the threads in the published rows hold segments of more than one engine version or more than one workflow version.
