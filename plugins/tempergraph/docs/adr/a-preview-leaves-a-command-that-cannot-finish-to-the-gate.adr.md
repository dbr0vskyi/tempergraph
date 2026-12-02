# A check preview leaves a command that cannot finish inside it to the gate

## Context

The check preview runs the unit's own check inside a step's attempt under the check's one limit, which every command the check starts shares ([ADR `a-step-previews-its-own-check-in-the-attempt`](a-step-previews-its-own-check-in-the-attempt.adr.md), CHK-B17, CHK-B16). A command that needs more seconds than are left holds the session until the limit passes and is killed there, and the check, which decides what a killed command means (CHK-B4), may show the kill to the session as a failure of its change. The owner decided on [issue 189](https://github.com/dbr0vskyi/tempergraph/issues/189), on 2026-11-26 and 2026-12-01, that the engine calls a command heavy from recorded durations with a threshold an operator can set, and that this comes before the reuse of a suite's result across units. This record states that decision and the options weighed. It does not replace the record of the preview: the preview still runs the unit's own check, and what it may leave out is a command the check asks for.

## Current state

- The preview runs the unit's whole check in the check worker with `preview = true`, under the check's limit `check_timeout_s` (1,800 s by default), and stores finished command runs for reuse (CHK-B17, CHK-B16; `plugins/tempergraph/engine/src/tempergraph/run/selfcheck.py` lines 65-105).
- A command's limit is the smaller of its own limit and the seconds left of the check's limit, and a command with fewer seconds left than the check asked for is not started (CHK-B12; `plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 131-171).
- A command killed at its limit leaves a row with `outcome`, `limit_s`, `duration_s`, `prefix` and `cwd` in the thread's `command_runs.jsonl`, and in a preview changes nothing else (KIL-B1, KIL-B2, KIL-B17).
- The duration of the last finished run of a command is already read from those rows to show a pause (KIL-B7; `plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 401-438).
- A preview keeps no memory beyond the ticket of one attempt and prints only the check's result, findings and evidence (`plugins/tempergraph/engine/src/tempergraph/run/selfcheck.py` lines 40-62 and 98-104; `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 698-703).
- The gate's own check runs after the session, starts every command it asks for and pauses with reason `command_killed` when one is killed at its limit (CHK-B17, KIL-B4).
- On one machine from 2026-11-25 to 2026-12-01, 57 of 167 recorded previews of one workflow ended at the check's limit and held their sessions for 28.5 hours, and a further preview that also ended at the limit followed 19 of them ([issue 189](https://github.com/dbr0vskyi/tempergraph/issues/189)).

## Forces

- C1 (constraint): The gate's own check always runs after the session and decides; a preview writes no verdict, fact, artifact or state and spends no budget. Source: CHK-B17
- C2 (constraint): A retry is a fresh session told the last report; no session is resumed. Source: PRM-B5 and the record `a-step-previews-its-own-check-in-the-attempt`
- C3 (constraint): The engine names no workflow: a workflow takes a mechanism through its own check. Source: EWB-B6
- C4 (constraint): The engine calls a command heavy from recorded durations, with a threshold an operator can set. Source: the owner, [issue 189](https://github.com/dbr0vskyi/tempergraph/issues/189), decision of 2026-11-26
- F1: A session does not wait up to the whole limit for a command that cannot finish in it.
- F2: A failure of a command reaches the session as early as possible.
- F3: The session is not told its change failed when only time ran out.
- F4: Few new moving parts: the records the engine already keeps and no new store of durations.
- F5: A wrong call, a command left that would have finished, costs little and shows in the records.

## Options considered

### A. Report only

How it works: the preview still starts every command; one killed at its limit is printed as not finished and its run is marked, so that a check can report it without a failure.
For: F3 and F4, and every command's result stays in the session that made the change. Against: F1, the session still waits the whole limit on each preview that meets such a command; F2 is not helped, since that command never finishes.

### B. Leave it to the gate on the records (chosen)

How it works: in a preview, a command that a kill earlier in the visit or the thread's records show will not finish inside the seconds the preview can give it is not started. Its run is marked, it is printed as not finished with the recorded facts, and the gate's own check starts it. An operator sets the share of those seconds above which a finished run leaves a command.
For: F1, F3 (the lines say time, not failure), F4 (the rows and the last finished duration exist) and F5 (the share is a run setting and the gate always runs the command). Against: F2, a real failure of the command comes back one retry later.

### C. A time limit for each command in a preview

How it works: each command a preview starts gets a limit of its own, shorter than the check's limit, and a command over it is killed and printed as not finished.
For: F1 is bounded. Against: F4, someone must choose and keep true a limit for each command; F2 is not helped.

### D. Continue the session when the command ends

How it works: the engine runs the command beside the session and resumes the session by id with its result.
Against: breaks C2.

## Decision

We will take option B. In a preview, a command that a kill earlier in the visit or the thread's records show will not finish inside the seconds the preview can give it is left to the gate: not started, marked on its run, printed as not finished, and started by the gate's own check. The behaviours are LTG-B1 to LTG-B7.

## Decision rationale

- C1 holds: the gate's check is unchanged and starts every command it asks for (LTG-B6), and the preview writes no state.
- C2 holds: nothing is resumed, and a failure of a left command is an ordinary retry.
- C3 holds: the rule names no workflow, and a check reports a left command without a failure only when it reads the marker on the run (LTG-B1).
- C4 holds: the records are the rows of `command_runs.jsonl` and the share is a run setting (LTG-B3, LTG-B4).
- F1 is met for a command the records call heavy and for a command already killed in the visit; it is given up for the first start of a command with no record, which still waits the whole limit once.
- F2 is given up for a left command: its failure comes back after the session, one retry session later.
- F3 is met: the printed lines and the marker say time, not failure (LTG-B5).
- F4 is met: no new store of durations; the memory of a visit is the one new thing.
- F5 is met: a wrong call costs the gate's own run, which always happens, and the `left_to_gate` count shows it (LTG-B7).

## Consequences

- A command can be killed in a preview at most once in a visit, and previews at the limit are counted from `self_check` records and not from durations.
- A real failure of a left command costs one retry session of the step where a finished preview would have shown it in the same session; the history of [issue 189](https://github.com/dbr0vskyi/tempergraph/issues/189) puts that at a median of 0.18 USD.
- A check that does not read the marker shows its own finding for a left command; only a check that reports it without a failure tells the session it did not fail.
- The first start of a command with no record is not protected: the preview starts it as before.

## Risks

- A command is left that would have finished (an old slow run, a faster machine). Limited by: a finished run within the share starts it again, and the gate always runs it. Noticed by: `left_to_gate` counts in `self_check` records followed by a finished gate run of the same command.
- The default share of 0.8 is a first value with no history behind it. Limited by: it is a run setting an operator changes. Noticed by: `killed` counts in previews, and left commands that finish at the gate, in the `self_check` and `check` records.
- A workflow's check reports a left command as a failure. Limited by: the printed lines say that the gate runs it and stand apart from the findings. Noticed by: previews with a failing result and a `left_to_gate` count above 0.

## Assumptions

- A1: The duration of a command's last finished run predicts its next within the margin the share leaves. Check: compare the `duration_s` of consecutive finished rows of one command in thread logs. If wrong: commands are left that would have finished, or started and killed.
- A2: The seconds a preview can give a command, the smaller of its own limit and the seconds left of the check's limit, is the right base for the share. Check: compare previews' kills with the share's reading in the records. If wrong: the share is measured against the check's whole limit by a later record.
- A3: The checks of the workflows that use the preview read the marker, each in its own package. Check: a fixture check for each such workflow. If wrong: the previews of that workflow print a failing result for a command that was only left.

## Revisit when

Issue #189 is closed
The `self_check` records of a month of runs show retry sessions after a left command that cost more than the waiting the previews saved
