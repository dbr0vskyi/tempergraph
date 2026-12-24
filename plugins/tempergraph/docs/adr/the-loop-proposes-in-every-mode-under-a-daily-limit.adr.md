# The loop proposes in every mode under a daily limit, and a person merges

## Context

The loop of [SIL](../specs/self-improvement.spec.md) detects well, but its bottleneck is what follows a finding: a person chooses every issue, writes every brief and merges every fix, and loop-filed issues wait for an owner ([F1](../research/self-improvement-gap-analysis.rsrch.md), G1 and G5). Public systems that improve themselves either draft and score changes against a dataset or modify their own code, and the latter were seen gaming their own evaluator ([F1, F5](../research/self-improving-agent-systems.rsrch.md)). The owner wants workflows that get better by being run. A loop that proposes only for a workflow in `stable` mode that asked for it does not give that.

This record replaces [`improvement-closes-through-measured-proposals`](improvement-closes-through-measured-proposals.adr.md): the default autonomy level changes, and the rest of that decision is restated here.

## Current state

- The loop runs the proposer only for a workflow in `stable` mode at `propose` or `trial`, and records nothing when it does not (`plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py`).
- A workflow that declares no level is at `file`, and a machine may lower a level and never raise it (`plugins/tempergraph/engine/src/tempergraph/improve/proposals.py`).
- The daily limit `daily_cap_usd` gives no limit in `dev` mode (`plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py`).
- The pull request of a proposal that had no trial says `Not trialled` (`plugins/tempergraph/engine/src/tempergraph/improve/proposals.py`).
- What is listed as waiting for a person holds no proposal (`plugins/tempergraph/engine/src/tempergraph/observe/attention.py`).

## Forces

- C1 (constraint): the loop proposes in `dev` mode as in `stable`, and a machine that was never configured proposes too. Source: the owner, 2026-12-23.
- C2 (constraint): a person decides what merges, no level merges and the loop drafts no engine code. Source: [PRP](../specs/improvement-proposals.spec.md).
- C3 (constraint): no spend on proposals the loop starts itself is without a daily limit. Source: the owner, 2026-12-23.
- F1: a finding should become a change to review without a person writing it.
- F2: a reviewer must be able to tell a measured change from an unmeasured one.
- F3: proposer sessions and trials cost money, and a trial of a large workflow costs hundreds of dollars.
- F4: a person should have as few numbers to set as possible.
- F5: a person who wants no proposals must be able to stop them with one setting.

## Options considered

### Propose by default in every mode, under one daily limit

How it works: the improvement mode no longer decides whether the loop proposes, a workflow that declares no level is at `propose`, and `daily_cap_usd` also bounds what the loop spends on its own proposals and trials in `dev` mode.
For: a running workflow gets draft changes (F1), one number bounds them (F3, F4) and `file` stops them (F5). Against: most are untried, so their text has to say so (F2), and an unconfigured machine spends (F3).

### Open the step in every mode and keep `file` as the default

How it works: the mode no longer decides, and a workflow proposes only where its package or a settings file says `propose`.
Against: breaks C1.

### A second daily limit for proposals

How it works: a new run setting bounds proposals and trials in every mode, and `daily_cap_usd` stays the limit of `stable` mode.
For: proposals are tuned apart from the judges (F3). Against: two numbers, and both apply in `stable` mode (F4).

### Trial by default

How it works: the default level is `trial`, so a proposal opens a pull request only after a trial shows it better.
For: every pull request carries a measurement (F2). Against: trials cost much (F3), and a workflow with no reviewed case set opens nothing (F1).

### Keep issues only

How it works: the loop files issues and drafts nothing.
Against: breaks C1.

### Merge automatically after a passing trial

How it works: a proposal that is shown better merges without a person.
Against: breaks C2; small trials confirm only large effects ([F3](../research/self-improvement-gap-analysis.rsrch.md)).

### Search over many candidates for a cluster

How it works: the loop drafts and trials several changes for one cluster and keeps the best.
For: a higher ceiling (F1). Against: many times the trial cost (F3).

## Decision

We will propose by default in every mode, under one daily limit.

- A proposal is one small, typed change to one workflow package, drafted by a gated proposer workflow or by a person and classified by the engine. At the level `trial`, or when a person asks, it is measured in a trial against the current version on a fixed case set. It is delivered as a draft pull request that carries the trial report, or says that nothing measured it.
- Autonomy is a per-workflow ladder (`record`, `file`, `propose`, `trial`). A workflow that declares no level is at `propose`, and a machine may only lower a level.
- The improvement mode does not decide whether the loop proposes.
- `daily_cap_usd` (default 50 USD) bounds what the loop spends on its own proposals and trials in every mode, and skips the loop's judges only in `stable` mode.
- No level merges, and the loop drafts no engine code.

The behaviours are in [the loop's own proposals](../specs/loop-own-proposals.spec.md), [PRP](../specs/improvement-proposals.spec.md), [SIL](../specs/self-improvement.spec.md) and [IMD](../specs/improvement-data.spec.md).

## Decision rationale

- C1: met; the mode is out of the rule, and the default level allows the step.
- C2: met; every level ends at a draft pull request at most.
- C3: met; the one limit counts the loop's proposals and trials in every mode.
- F1: met for every workflow with a cluster of findings, with no case set needed.
- F2: met in part; an untried proposal says so and claims no improvement, and only a trial measures one.
- F3: met by the limit and by trials staying opt-in; given up in part, since an unconfigured machine now spends up to the limit in a day.
- F4: met; `daily_cap_usd` is the one number, and its default stays 50 USD because that figure is already in force, so nobody has a second one to learn.
- F5: met; a settings file that sets the level to `file` stops the proposals, and `record` and `file` stay open to packages.

## Consequences

- A reviewer gets a patch and a rule sentence instead of an issue, from either mode, and the post-release watch covers every merged proposal ([SIL](../specs/self-improvement.spec.md)).
- A machine that was never configured starts proposer sessions and opens draft pull requests in the workflow's repository.
- A workflow needs a reviewed case set only to be trialled.
- A proposal whose pull request cannot be opened stays on the machine and waits for a person.

## Risks

- A reviewer merges an untried change as if it were measured. Limited by: the pull request saying that nothing measured it, and no level merging. Noticed by: merged proposals that the post-release watch does not hold.
- A reviewer rubber-stamps a change that a trial showed better. Limited by: the report showing in-sample pairs apart, the noise floor and the guard margins, and a weakening being labelled. Noticed by: the same watch.
- Draft pull requests pile up unread. Limited by: one proposal per workflow per day, none for a cluster that has a live one, and the level `file`. Noticed by: proposals far above merges in the loop report.
- An upgraded machine spends on proposals its owner did not expect. Limited by: the daily limit, and the change note naming the setting that stops them. Noticed by: the loop's rows in the report.

## Assumptions

- A1: workflow packages live in a repository where a draft pull request can be opened. Check: count the proposals that have no pull request. If wrong: proposals wait on the machine and reach no reviewer.
- A2: 50 USD a day holds one proposal and does not surprise a machine's owner. Check: the loop's ledger rows over a week. If wrong: the default is raised or lowered.
- A3: an untried draft pull request is worth a reviewer's time. Check: the share of them that merge. If wrong: the default goes back to `file`.

## Revisit when

- Ten proposals have been merged and held after release.
- The issue backlog stops shrinking with proposals on.
- Half of thirty untried proposals are closed without merging.
