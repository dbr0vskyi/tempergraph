# Review depth follows the mode and signals, and eval suite trials are left out

Stands beside [`the-loop-has-no-built-in-limit-on-its-work`](the-loop-has-no-built-in-limit-on-its-work.adr.md): the review money caps it names are settings with no default; what it decides about review depth stands.

| | |
|---|---|
| Status | proposed |
| Date | 2026-12-24 |
| Authors | Claude (discovery session of a delivery run) |
| Supersedes | [`review-depth-follows-the-improvement-mode-and-named-signals`](review-depth-follows-the-improvement-mode-and-named-signals.adr.md) |

## Context

A trial of an eval suite is a run of the engine, so its exit counts as a final exit of the improvement loop. The loop may then start a judging session and a session review for it, whose cost no suite figure holds. A suite's cost is meant to be what the suite shows, so such a trial must start none. This record replaces [`review-depth-follows-the-improvement-mode-and-named-signals`](review-depth-follows-the-improvement-mode-and-named-signals.adr.md). It restates every part of that decision that still holds and changes one thing: a trial of an eval suite has no final exit.

## Current state

- A trial of a `step` or `workflow` suite run or of a bench run is a run with origin `trial` (`plugins/tempergraph/engine/src/tempergraph/improve/suites.py`, lines 545-548 and 619; `plugins/tempergraph/engine/src/tempergraph/improve/trials.py`, lines 292-293).
- Every exit writes its findings, evidence and session digests with no model call, and the switch that turns the loop off stops only the hand-over to the loop child (`plugins/tempergraph/engine/src/tempergraph/run/runner.py`, lines 607-623 and 652).
- Under `auto` the review plan reads a trial in full (`plugins/tempergraph/engine/src/tempergraph/improve/review.py`, lines 89-93).
- A step trial's repository and state root are a scratch folder that is removed with the trial (`plugins/tempergraph/engine/src/tempergraph/improve/suites.py`, lines 544-554), while a workflow trial or a bench cell runs in a worktree of the repository and its thread stays in the repository's state root (`plugins/tempergraph/engine/src/tempergraph/improve/trials.py`, lines 292-298).
- A version's first five final exits, and the periodic turns after them, are counted from the ledger rows of exits 0, 4 and 5, trials among them (`plugins/tempergraph/engine/src/tempergraph/improve/review.py`, lines 103-108; `plugins/tempergraph/engine/src/tempergraph/improve/lenses.py`, lines 50-53 and 66-93).
- The window of real runs and the count of threads that reached a final exit already leave trials out ([PRO-B8](../specs/promotion-check.spec.md), [FFD-B14](../specs/friction-filing-decisions.spec.md)).

## Forces

- C1 (constraint): a trial of an eval suite starts no session of the improvement loop. Source: the fourth acceptance criterion of `batch-queue/tasks/es1-a-paid-measurement-keeps-every-result-it-paid-for-and-says-truly-what-it-measured.md`.
- C2 (constraint): a person can ask for a review of any thread the state root keeps. Source: [SRV-B14](../specs/session-review.spec.md), [SRV-B23](../specs/session-review.spec.md).
- F1: an author of a dev-mode workflow wants to see, after every run, whether instructions were followed.
- F2: stable-mode spend should follow problems, not clean runs.
- F3: a new workflow's prompts that work but waste turns raise no signal.
- F4: what the loop reads about a fixed case that is run several times, and in a dry run, misleads more than it teaches.
- F5: a person should be able to read why a trial failed without paying a model to read it.
- F6: a version's first reads and the loop's periodic turns belong to runs that do real work, not to measurements.

## Options considered

### A suite trial has no final exit

How it works: the plan of the replaced record holds for every other run, and an exit of an eval suite trial is not final, so no lens runs, no session starts and it enters no count of final exits; what every exit writes with no model call is still written.
For: meets C1, C2, F2, F4 and F6, and F3 for real runs. Against: every count of final exits has to tell an eval suite trial from a proposal trial.

### A suite trial keeps its final exit and the loop is not started for it

How it works: the exit is final, as with the loop switched off: it writes the same model-free records, its lenses included, and no hand-over to the loop child is made.
For: meets C1, C2, F2 and F4, keeps the records that F5 asks for, and is the smallest change. Against: a suite's trials use up a new version's first reads (F3, F6), and a periodic turn that falls on a trial is lost with its model-free cost rules (F6).

### One sampling rate for every run

How it works: review each run with one probability, whatever its mode.
For: simple. Against: dev authors miss runs they care about (F1) and stable spend does not follow problems (F2); read trials too, it breaks C1.

### Signals only, or full reading, in every mode

How it works: review only what a signal points at, or everything.
For: signals only is cheapest (F2). Against: wasteful prompts raise no signal (F3); full reading everywhere makes cost follow all spend (F2).

## Decision

We will set review depth per run by a plan ([SRV-B13, SRV-B14, SRV-B15, SRV-B16, SRV-B5](../specs/session-review.spec.md)) from one workflow setting, `improvement.session_review` (`auto`, `full`, `signals`, `off`; default `auto`):

- **Dev mode** reads `full`: every step and judge session of each final exit, condensed, under a per-run cap, with a per-instruction `conformance[]` table.
- **Probation** reads `full` for the units a new version changed, for its first 5 final exits, in either mode; an authoring trial reads `full`.
- **Stable mode** reads `signals`: only the sessions and turn slices a named signal points at (retry bursts and blocked criteria, spent retries, timeouts by shape, tool access and repeats, idle burn and context bloat, cost outliers, agent rescues, a person's pushback or outcome miss, a judge passing unread or at low confidence, unknown tool names), plus one audited session every 20th clean run.
- A signal whose cluster already holds 3 corroborated observations on the version is **saturated** and reads nothing until the version changes.
- Spend is capped per reviewer session in input tokens, per run as a share of the run's own cost and in dollars, and per day in stable mode with SIL's cap.

A person can always ask for a review with `improve review`. A trial of an eval suite is a measurement and not a run the loop learns from: its exit is not final ([EVS-B41](../specs/eval-suites.spec.md)), so no plan is made for it and it counts in none of the numbers above. A trial of a proposal keeps what its own specs ask for.

## Decision rationale

The first two options differ only in what a suite trial's exit counts for and in the lenses its record names; the first is chosen for that difference.

- C1: met. No lens runs for a suite trial, so no session of the loop starts for it.
- C2: met for every thread the state root keeps. A workflow trial or a bench cell keeps its thread, and `improve review` plans it `full`. A step trial's thread is removed with its scratch folder, so there is none to ask for, today and under every option here.
- F1: met for real runs. No option that meets C1 reads a suite trial.
- F2: met. A suite adds no spend to the loop.
- F3: met. A new version's first five final exits are real runs.
- F4: met. Nothing of a suite trial is read by a model unless a person asks.
- F5: met for a workflow trial and a bench cell, whose findings and digests stay with the thread, as under the second option. For a step trial it is given up under every option: its records go with the scratch folder, and what stays is its result row and, for a trial that waits for a person, what [LVM-B17](../specs/live-measurements.spec.md) keeps. Keeping a step trial's records would move where a trial runs, which nothing here asks for.
- F6: met. A suite trial enters no count of final exits. The second option, the smaller change, is given up for F3 and F6.

The sampling and single-depth options leave an author (F1) or a stable workflow (F2) worse served, and each still has to leave trials out to meet C1.

## Consequences

- A suite's cost is what its trials and their judges cost.
- An author building a workflow gets, after every real run, which instructions, lessons, skills and subagents were followed.
- Stable workflows pay for reading only where a signal says something went wrong, and stop paying once a cause is explained.
- No lens runs on a suite's trials, so the loop files, proposes and reads nothing from them.
- A suite's trials count toward no version's first five final exits and no periodic turn.

## Risks

- A fault that only suite trials show goes unnoticed. Limited by: real runs of a dev-mode workflow are read in full, and a suite's failures are in its rows. Noticed by: trials that pass and cost much more than real runs in `evals report` (`cost_per_pass`).
- A count of final exits takes a suite trial in by mistake. Limited by: one behaviour states the rule ([EVS-B41](../specs/eval-suites.spec.md)). Noticed by: a `review_planned` record of depth `signals` among a stable-mode version's first five real runs.
- Slices miss the turn that matters. Limited by: slices merge per session, and a person can run `improve review --full`. Noticed by: an observation whose turn is outside the slices read.

## Assumptions

- A1: the last 40 turns of an attempt usually hold why it failed or was sent back (SRV-B16, SRV-B5). Check: compare the turns that observations cite with the slices read. If wrong: observations miss causes and the slices grow.
- A2: real runs give a dev-mode author enough observations that suite trials add little. Check: count the observations real runs give against those a person asks for on trials. If wrong: a prompt's fixes are learnt later than they could be.

## Revisit when

After 20 dev-mode reviews: compare spend to the caps and the share of observations per signal, and set the parameters from data.
A person runs `improve review` on an eval suite trial three times in one month.
