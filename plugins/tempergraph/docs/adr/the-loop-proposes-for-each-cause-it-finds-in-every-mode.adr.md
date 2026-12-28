# The loop proposes for each cause it finds in every mode, with no count limit, and a person merges

Replaced by [`the-loop-has-no-built-in-limit-on-its-work`](the-loop-has-no-built-in-limit-on-its-work.adr.md), which restates this record's decision and removes the default of 50 USD and every other built-in value of a money or count cap on the loop's work. This record stays as it was accepted and holds the options and the reasons.

## Context

The loop of [SIL](../specs/self-improvement.spec.md) detects well, but its bottleneck is what follows a finding: a person chooses every issue, writes every brief and merges every fix, and loop-filed issues wait for an owner ([F1](../research/self-improvement-gap-analysis.rsrch.md), G1 and G5). Public systems that improve themselves either draft and score changes against a dataset or modify their own code, and the latter were seen gaming their own evaluator ([F1, F5](../research/self-improving-agent-systems.rsrch.md)). A loop that proposes only for a workflow in `stable` mode that asked for it does not make a running workflow better.

The owner said, on 2026-12-23, "we should have proposal not only in stable mode but always", and on 2026-12-24: "I don't think one issue per day per workflow make sense, it's silly", "I mean we should not have limits" and "If we reported to much we could analyze it and correct approach of reporting and analysis. But magic number limit is silly". Only these words are the owner's. That the loop drafts a proposal for each open cause, that a proposal is not repeated without new evidence, and that a money limit binds only where one is in force, are readings of those words by an agent.

This record replaces [`improvement-closes-through-measured-proposals`](improvement-closes-through-measured-proposals.adr.md): the default autonomy level changes, the improvement mode no longer decides whether the loop proposes, and the rest of that decision is restated here.

## Current state

- The loop runs the proposer only for a workflow in `stable` mode at `propose` or `trial`, and records nothing when it does not (`plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py`).
- A workflow that declares no level is at `file`, and a machine may lower a level and never raise it (`plugins/tempergraph/engine/src/tempergraph/improve/proposals.py`).
- The daily limit `daily_cap_usd` gives no limit in `dev` mode (`plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py`).
- The pull request of a proposal that had no trial says `Not trialled` (`plugins/tempergraph/engine/src/tempergraph/improve/proposals.py`).
- What is listed as waiting for a person holds no proposal (`plugins/tempergraph/engine/src/tempergraph/observe/attention.py`).

## Forces

- C1 (constraint): the loop proposes in `dev` mode as in `stable`, for whoever sets the level, and the owner wants it always. Source: the owner, 2026-12-23.
- C2 (constraint): a person decides what merges, no level merges and the loop drafts no engine code. Source: [PRP](../specs/improvement-proposals.spec.md).
- C3 (constraint): no count limit holds back a report or a proposal; what keeps the loop from repeating itself is evidence. Source: the owner, 2026-12-24.
- C4 (constraint): a money limit that is in force binds the loop's proposals and trials; `dev` mode with none set has none, as trunk has it for the loop's reviews. Source: [SIL-B20](../specs/self-improvement.spec.md).
- F1: a finding should become a change to review without a person writing it.
- F2: a reviewer must be able to tell a measured change from an unmeasured one.
- F3: proposer sessions and trials cost money, and a trial of a large workflow costs hundreds of dollars.
- F4: the volume of what the loop proposes must be visible, so that a person can correct the approach.
- F5: a person who wants no proposals must be able to stop them with one setting.
- F6: a proposal must not publish work that a person has not published, nor show more than its own change.

## Options considered

### Propose for each open cause in every mode, evidence in place of a count

How it works: after a run the loop drafts a proposal for each workflow-side cause that a finding of the run belongs to and that has no live proposal, best ranked first, one after the other. A cause whose last proposal ended refused is proposed again only when the package, the cause's findings or the proposer's brief differ from then, and one that ended for a reason of the environment may be tried again at once. A limit that is in force is the cost cap of each session. The report shows the volume.
For: C1, C3, F1, F4. Against: many proposals can come after one run (F3); the owner reads the report and corrects the approach.

### One proposal a day for each workflow

How it works: a count limit of one a day.
Against: breaks C3.

### A cap on the number of proposals open at a time

How it works: no new proposal while a number of them wait.
Against: breaks C3.

### Open the step in every mode, and keep `file` as the default for now

How it works: the mode no longer decides, and a workflow proposes where its package or a settings file says `propose` or `trial`; a package that declares none stays at `file`, as released.
For: C1 holds with one setting in any mode, and no machine starts proposing by itself. Against: a machine that was never configured does not propose until the default changes.

### Propose by default

How it works: a package that declares none is at `propose`.
Against: on one machine's store a finished run's findings belong to 32 open workflow-side causes on average (3 to 67; 165 distinct over the last 25 runs), so the first run that ends would start 30 to 60 proposer sessions one after the other, at 0.4 to 2.2 USD each, and open a draft pull request for each that passes, many for the same root cause under other names.

### Trial by default

How it works: the default level is `trial`, so a proposal opens a pull request only after a trial shows it better.
For: every pull request carries a measurement (F2). Against: trials cost much (F3), and a workflow with no reviewed case set opens nothing (F1).

### Merge automatically after a passing trial

How it works: a proposal that is shown better merges without a person.
Against: breaks C2; small trials confirm only large effects ([F3](../research/self-improvement-gap-analysis.rsrch.md)).

## Decision

We will propose for each open cause in every mode, with no count limit, and a person merges.

- After a final exit the loop drafts a proposal for each workflow-side cause that a finding of the run belongs to and that has no live proposal, best ranked first, one after the other. A cause is the cluster key (side, unit and cause word); equal root causes under other symptoms are not recognised by this decision.
- A cause whose last proposal ended refused, or whose trial did not show it better, is proposed again only when what the cause's unit reads (its prompt, tools, judge, check, criteria, lessons and the declared step files; the whole package where the unit is not known, a coarse point), the cause's findings (a further sighting of a finding is no change) or the version of the proposer's brief and rules differ from then; a proposal that ended for a reason of the environment may be tried again at the next run. Otherwise the cause is passed over with the reason `nothing_new`, counted.
- Autonomy is a per-workflow ladder (`record`, `file`, `propose`, `trial`). A workflow that declares no level is at `file`, as released, a machine may only lower a level, and a value that names no level is read as `file`. The default goes to `propose` when equal root causes are recognised (requests of their own), so that the first run does not start dozens of sessions for one cause.
- The improvement mode does not decide whether the loop proposes.
- A daily limit binds where one is in force: `daily_cap_usd` set by a person in any mode, and in `stable` mode its default of 50 USD. What is left of it is the cost cap of each proposer and judge session, and the step stops, with the reason, when the room is gone. In `dev` mode with none set there is none, and no cap is passed.
- A proposal's branch is pushed only when the commit it starts from is on the remote, and its pull request is based on the default branch or on the branch the checkout stood on.
- `report --loop` shows how many causes were seen, proposals drafted, refused, skipped, opened, merged and closed without a merge, and what they cost, in total and for each run.
- No level merges and the loop drafts no engine code.

The behaviours are in [the loop's own proposals](../specs/loop-own-proposals.spec.md), [PRP](../specs/improvement-proposals.spec.md), [SIL](../specs/self-improvement.spec.md) and [IMD](../specs/improvement-data.spec.md).

## Decision rationale

- C1: met where the level is `propose` or `trial`; the mode is out of the rule. The default follows later.
- C2: met; every level ends at a draft pull request at most.
- C3: met; no number holds back a proposal, and the evidence rule keeps a refused cause from being proposed after every run.
- C4: met; the limit in force is the cost cap of each session.
- F1: met for every workflow with a cluster of findings, with no case set needed.
- F2: met in part; an untried proposal says so and claims no improvement, and only a trial measures one.
- F3: given up in part, since an unconfigured machine in `dev` mode spends without a limit; `daily_cap_usd` and the level `file` bound it.
- F4: met; the report shows the volume and the cost for each run.
- F5: met; a settings file that sets the level to `file` stops the proposals, and `record` and `file` stay open to packages.
- F6: met; nothing unpublished is pushed, and the base is a branch that holds the starting commit.

## Consequences

- A reviewer gets a patch and a rule sentence instead of an issue, from either mode, and the post-release watch covers every merged proposal ([SIL](../specs/self-improvement.spec.md)).
- A machine that sets `propose` or `trial` starts proposer sessions and opens draft pull requests in the workflow's repository, for each open cause, with no limit on their number or, in `dev` mode with no `daily_cap_usd`, on their cost. A machine that sets nothing sees no change.
- A workflow needs a reviewed case set only to be trialled.
- A proposal whose pull request cannot be opened stays on the machine and waits for a person.

## Risks

- A reviewer merges an untried change as if it were measured. Limited by: the pull request saying that nothing measured it, and no level merging. Noticed by: merged proposals that the post-release watch does not hold.
- Draft pull requests pile up unread, or one cause is proposed again and again. Limited by: no new proposal for a cause with a live one, the evidence rule, and the level `file`. Noticed by: the volume in `report --loop`, which the owner reads to correct the approach.
- A machine that sets `propose` spends on many proposals at its first run. Limited by: `daily_cap_usd`, the default staying `file`, and the change note naming the settings. Noticed by: the loop's cost in the report.
- The same root cause under different symptoms is proposed several times. Limited by: nothing yet; it is a request of its own. Noticed by: the volume and the refusals in the report.

## Assumptions

- A1: workflow packages live in a repository where a draft pull request can be opened. Check: count the proposals that have no pull request. If wrong: proposals wait on the machine and reach no reviewer.
- A2: the evidence rule is enough to keep a refused cause from coming back after every run. Check: refusals for one cause over a week in the report. If wrong: the evidence is widened or the cause is held.
- A3: an untried draft pull request is worth a reviewer's time. Check: the share of them that merge. If wrong: `propose` is not made the default.

## Revisit when

- Ten proposals have been merged and held after release.
- The issue backlog stops shrinking with proposals on.
- Half of thirty untried proposals are closed without merging.
