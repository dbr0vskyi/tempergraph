# Review depth follows the mode and signals, and eval suite trials are left out

| | |
|---|---|
| Status | proposed |
| Date | 2026-12-24 |
| Authors | Claude (discovery session of a delivery run) |
| Supersedes | [`review-depth-follows-the-improvement-mode-and-named-signals`](review-depth-follows-the-improvement-mode-and-named-signals.adr.md) |

## Context

A trial of an eval suite is a run of the engine, so its exit started the improvement loop, which paid for a judging session and a session review on each trial. A suite that is meant to measure a step then cost more than its trials, in no figure it printed, and what was learnt was deleted with the trial's folder. This record replaces [`review-depth-follows-the-improvement-mode-and-named-signals`](review-depth-follows-the-improvement-mode-and-named-signals.adr.md). It restates every part of that decision that still holds and changes one thing: the plan is not made for a trial of an eval suite.

## Current state

- A step or workflow trial is a run with origin `trial` (`plugins/tempergraph/engine/src/tempergraph/improve/suites.py`).
- A run that exits is handed to the loop unless the loop is off or the workflow is built in, marked a trial by its origin (`plugins/tempergraph/engine/src/tempergraph/run/runner.py`).
- Under `auto` the review plan reads a trial in full (`plugins/tempergraph/engine/src/tempergraph/improve/review.py`).
- A step trial's repository and state root are a scratch folder that is removed with the trial (`plugins/tempergraph/engine/src/tempergraph/improve/suites.py`).
- The task measured about 0.04 USD of loop sessions beside a trial's own 0.15, and one judgement blamed the workflow for a delivery that a dry run always skips (`batch-queue/tasks/es1-a-paid-measurement-keeps-every-result-it-paid-for-and-says-truly-what-it-measured.md`).

## Forces

- C1 (constraint): a trial of an eval suite starts no session of the improvement loop. Source: the fourth acceptance criterion of `batch-queue/tasks/es1-a-paid-measurement-keeps-every-result-it-paid-for-and-says-truly-what-it-measured.md`.
- C2 (constraint): a person can always ask for a review. Source: [SRV-B14](../specs/session-review.spec.md).
- F1: an author of a dev-mode workflow wants to see, after every run, whether instructions were followed.
- F2: stable-mode spend should follow problems, not clean runs.
- F3: a new workflow's prompts that work but waste turns raise no signal.
- F4: what the loop reads about a fixed case that is run several times, and in a dry run, misleads more than it teaches.
- F5: a person should still be able to read why a trial failed without paying a model to read it.

## Options considered

### Mode and signals set depth, eval suite trials left out

How it works: the plan of the replaced record for every run that is not an eval suite trial; the exit of such a trial is not a final exit of the loop, so no lens starts a session for it, while what every exit records without a model call is still written.
For: meets C1, C2, F1, F2, F3, F4 and F5. Against: no observation comes from a suite unless a person asks for one.

### Eval suite trials run with the loop off

How it works: each trial is started with the loop switched off, so neither its sessions nor its model-free records are made.
For: meets C1; the smallest change. Against: a person loses the findings and digests of a failed trial, which cost nothing (F5).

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

A person can always ask for a review with `improve review`. A trial of an eval suite is a measurement and not a run the loop learns from: its exit is not final ([SIL-B9](../specs/self-improvement.spec.md), [EVS-B41](../specs/eval-suites.spec.md)), so no plan is made for it. A trial of a proposal keeps what its own specs ask for.

## Decision rationale

The first option is the only one that meets both constraints and keeps F5.

- C1: met. No lens starts a session for an eval suite trial.
- C2: met. A person's `improve review` is planned as for any thread that is kept.
- F1: met. Real runs of a dev-mode workflow are planned as before.
- F2: met. The stable-mode signals are unchanged and trials add no spend.
- F3: met for real runs; a new workflow's wasted turns that only a suite trial shows go unread.
- F4: met. Nothing is read from suite trials unless a person asks.
- F5: met. A trial's model-free records are still written.

The loop-off option gives up F5 to make a smaller change. The sampling and single-depth options leave an author (F1) or a stable workflow (F2) worse served, and each still has to leave trials out to meet C1.

## Consequences

- A suite's cost is what its trials and their judges cost.
- An author building a workflow gets, after every real run, which instructions, lessons, skills and subagents were followed.
- Stable workflows pay for reading only where a signal says something went wrong, and stop paying once a cause is explained.
- No finding, lesson or proposal comes from a suite's trials.

## Risks

- A fault that only suite trials show goes unnoticed. Limited by: real runs of a dev-mode workflow are read in full. Noticed by: trials that pass and cost much more than real runs in `evals report` (`cost_per_pass`).
- A step trial's thread is removed with its scratch folder, so nobody can ask for its review afterwards. Limited by: a waiting trial keeps what grading needs ([LVM-B17](../specs/live-measurements.spec.md)). Noticed by: `improve review` finding no such thread.
- Slices miss the turn that matters. Limited by: slices merge per session, and a person can run `improve review --full`. Noticed by: an observation whose turn is outside the slices read.

## Assumptions

- A1: the last 40 turns of an attempt usually hold why it failed or was sent back (SRV-B16, SRV-B5). Check: compare the turns that observations cite with the slices read. If wrong: observations miss causes and the slices grow.
- A2: real runs give a dev-mode author enough observations that suite trials add little. Check: count the observations real runs give against those a person asks for on trials. If wrong: a prompt's fixes are learnt later than they could be.

## Revisit when

After 20 dev-mode reviews: compare spend to the caps and the share of observations per signal, and set the parameters from data.
A person runs `improve review` on an eval suite trial three times in one month.
