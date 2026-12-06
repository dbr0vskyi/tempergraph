# A command is given seconds from its recorded durations, under a ceiling an operator lowers

## Context

A gate's check gives each command the seconds that remain of one limit that a person declares or sets, so a command that grows past it is killed and the gate pauses until a person raises the limit by hand, although the command is merely long. The task asks that the seconds follow what the command is known to take, that a command that never returns is still ended at a bound an operator can lower, and that a person can read before a run how close each gate's commands are to the limit. The rules are in [`command-limit-from-recorded-durations.spec.md`](../specs/command-limit-from-recorded-durations.spec.md); no earlier record changes with this one.

## Current state

- A command's seconds are the smaller of its own limit and what remains of one deadline that a check sets at its start to `check_timeout_s`, and the check worker is ended 30 s after it (`plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 167-182 and 747; `plugins/tempergraph/engine/src/tempergraph/run/check_worker.py` lines 27 and 177-179; CHK-B12 and CHK-B16 in `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`).
- A command killed at its limit pauses the gate, and `retry` runs it alone under the gate's limit (KIL-B4 and KIL-B9 in `plugins/tempergraph/docs/specs/killed-commands.spec.md`; `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` line 1809).
- Every finished or killed command leaves a row of its duration, its seconds given, the seconds it waited and whether another run overlapped it (KIL-B2, KIL-B18, KIL-B19 and KIL-B22 in the same spec; `plugins/tempergraph/engine/src/tempergraph/run/commands.py` lines 116-127).
- Only the thread's own `command_runs.jsonl` is read, to call a command heavy or long, and a row names no gate, except the row of a command a preview killed (LTG-B8 in `plugins/tempergraph/docs/specs/commands-left-to-the-gate.spec.md`; TRN-B25 in `plugins/tempergraph/docs/specs/command-turns.spec.md`; `plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 271-275, 482-541 and 555-569).
- The state root is the main checkout's `.tempergraph` folder, shared by the repository's threads, and `run --check` creates no thread (`plugins/tempergraph/engine/src/tempergraph/store/layout.py` lines 37-45; `plugins/tempergraph/engine/src/tempergraph/cli/main.py` line 119).
- The engine's own suite took 1,634.66 s against a limit of 1,800 s ("Measured" in `batch-queue/tasks/g4b-gate-limit-follows-durations.md`).

## Forces

- C1 (constraint): A command that never returns is ended with its process tree at a bound that an operator can lower. Source: criterion 3 of `batch-queue/tasks/g4b-gate-limit-follows-durations.md`
- C2 (constraint): A run ended at its limit, one that waited and one that overlapped another run's hold of the turn raise no later limit, and a failing command still fails the gate. Source: criterion 4 of the same task; CLIM-B5 in `plugins/tempergraph/docs/specs/check-time-limit.spec.md`
- C3 (constraint): The engine names no workflow and holds no identifier a workflow declares. Source: EWB in `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`
- C4 (constraint): A person reads before a run each gate's limit and the longest recorded duration of its commands. Source: criterion 5 of the same task
- F1: A command that is merely long is not ended by a limit nobody raised, with no operator action
- F2: A first run in a new thread already knows what the command took before
- F3: The rule is simple to state, to test and to read in a row
- F4: A command that hangs is noticed soon, with few seconds beyond the gate's limit
- F5: Little new state, and a cheap read at each command start

## Options considered

### A. Seconds for each command from the rows of every thread of the workflow, under a ceiling that is a multiple of the gate's limit

How it works: when a command is about to start, the engine reads the longest duration of its runs that finished alone in every thread of the workflow in the state root, gives it 1.25 times that, never above a run setting times the gate's limit (default 2), and moves the check's limit by the seconds beyond what remained. Rows gain the gate, both limits and the source, and `run --check` and `config show` read the same rows.
For: F1, F2 (rows of other threads), F3 (one number for each command, kept in its row), C1, C2 (only runs alone count), C4 (same rows). Against: F4 (a command recorded near the ceiling may hang for twice the limit), F5 (every thread's file is read at a start).

### B. One limit for the whole check, derived when the check starts from the commands recorded for its gate

How it works: when a check starts, the engine sums the longest recorded durations of the commands that earlier checks of the gate ran, multiplies by the margin, caps the sum at the same ceiling and uses it as the check's limit.
For: F3 (one number for each gate), C4. Against: F1 for a check that runs a command more often than the record says, such as the run at the base (CHK-B18), F2 (rows name no gate, a preview's kill aside, so a first run has no sum), F4 (the whole check, hung code included, gets the long limit).

### C. The thread's own rows only

How it works: as A, but only the thread's own `command_runs.jsonl` is read.
For: F5, C3. Against: F2 (a first run in each new thread is killed at the gate's limit although other threads recorded longer finished runs), C4 (`run --check` has no thread).

### D. No derived seconds, only the reading before a run

How it works: `run --check` and `config show` print how close each gate's commands are to the limit, and a person raises the limit.
For: F4, F5, C1, C2. Against: F1 (the limit is raised by hand each time a command grows).

## Decision

We will take option A: a command is given 1.25 times the longest duration of its runs that finished alone, read from every thread of the workflow in the state root, when that is above the gate's limit, never above the gate's limit times the run setting `check_timeout_ceiling` (default 2, from 1 to 4); the check's limit moves by the seconds beyond what remained; the row and the `check` record keep both limits and the duration the longer was read from; and `run --check` and `config show` print before a run the longest recorded duration of each gate's commands, with a notice above `self_check_defer_share` of the limit.

## Decision rationale

- C1 is met: the ceiling bounds the seconds, a command that hangs is ended with its process tree at that product, and a ceiling of 1 gives no second beyond the gate's limit.
- C2 is met: a killed, waiting or overlapped run is not counted, and the check is the same under any seconds.
- C3 is met: the rule reads the engine's own rows and settings and names no workflow.
- C4 is met: the reading uses the rows the derivation uses, so it needs no thread.
- F1 is met up to twice the gate's limit and given up beyond it, where a person raises the limit, which the notice warns of in good time.
- F2 is met by the rows of other threads, which B cannot use before rows name a gate and C does not read.
- F3 is met: each command has one number, and its row says where it came from.
- F4 is given up in part: a command recorded near the ceiling may hang for twice the limit, which the ceiling limits and an operator lowers.
- F5 is given up in part: every thread's file is read at a start, which the plan keeps cheap.

## Consequences

The limit is raised by hand only when a command nears the ceiling, and each row and `check` record says why a command had more seconds. A check as a whole may take longer than the gate's limit, and its worker is ended later by the same seconds. A command is heavy and long by its share of the gate's limit, so those words differ from the seconds a command is given. The engine reads the files of other threads of a workflow, read-only.

## Risks

- One slow run that no overlap explains keeps a command's seconds raised, because the longest run stays. Limited by: the ceiling, and a run that waited or overlapped does not count. Noticed by: `longer_limits` entries in `check` records and the notice of `run --check`.
- A command made slower by a defect runs longer before it is killed. Limited by: the ceiling, and the row and the `check` record name both limits. Noticed by: `longer_limits` entries whose `limit_read_from_s` grows from run to run.
- A row cut short by an append in progress is read. Limited by: a row that cannot be parsed counts for nothing. Noticed by: a recorded duration lower than the rows of the file hold.

## Assumptions

- A1: The longest duration of a command's runs that finished alone predicts its next within a quarter. Check: compare the `duration_s` of consecutive rows of one command across a repository's threads. If wrong: commands that are merely long are killed as before and the margin is raised.
- A2: A row that holds neither `waited_s` nor `overlapped` was a run alone. Check: compare the `duration_s` of such rows with rows that hold the facts. If wrong: an overlapped run raises a command's seconds up to the ceiling.
- A3: One argument list in one folder takes comparable seconds in every thread of a workflow in one repository. Check: compare recorded durations of one command across threads. If wrong: a command is given seconds for growth that happened in another thread's branch only.
- A4: A margin of a quarter and a ceiling of twice the limit suit the engine's own suite, which grew 14 to 19 per cent between measures. Check: count `command_killed` pauses and `longer_limits` entries over the next 10 runs that change the engine. If wrong: the margin or the default ceiling changes in the spec.

## Revisit when

Issue #450 is closed
A `check` record holds `longer_limits` for a command that a pause for `command_killed` then names with a `limit_s` equal to the ceiling's seconds.
