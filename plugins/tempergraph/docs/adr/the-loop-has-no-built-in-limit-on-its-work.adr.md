# The loop has no built-in limit on its work, proposes for each cause it finds in every mode, and a person merges

Stands beside [`the-loop-tries-a-prompt-or-lessons-change-on-real-runs`](the-loop-tries-a-prompt-or-lessons-change-on-real-runs.adr.md).

Stands beside [`step-level-trials-run-beside-whole-run-trials-with-a-stated-strength`](step-level-trials-run-beside-whole-run-trials-with-a-stated-strength.adr.md).

Stands beside [`first-release-is-simple-trusted-workflows-on-one-machine`](first-release-is-simple-trusted-workflows-on-one-machine.adr.md).

Stands beside [`the-loop-judges-the-findings-of-earlier-pauses-at-every-final-exit`](the-loop-judges-the-findings-of-earlier-pauses-at-every-final-exit.adr.md).

Stands beside [`review-depth-follows-mode-and-signals-outside-eval-trials`](review-depth-follows-mode-and-signals-outside-eval-trials.adr.md).

Stands beside [`a-thread-that-ends-without-a-final-exit-is-handed-to-the-loop`](a-thread-that-ends-without-a-final-exit-is-handed-to-the-loop.adr.md).

## Context

The owner said, on 2026-12-28, "we discussed previously there should not be limits, including by default, we could set them but it's optional and might be used by some consumers", on 2026-12-24 "I mean we should not have limits" and on 2026-12-23 "we should have proposal not only in stable mode but always". Only these words are the owner's; that the nine caps of [LLIM-B1](../specs/loop-limits.spec.md) are the ones meant, and that spend is shown by kind of work, are an agent's readings.

This record replaces [`the-loop-proposes-for-each-cause-it-finds-in-every-mode`](the-loop-proposes-for-each-cause-it-finds-in-every-mode.adr.md) whole and restates every part of its decision that still holds. That record names stable mode's default of 50 USD as a daily limit in force; the default goes, with every other built-in value of the nine caps of the loop on its own work. The size bounds of one session's input and of an issue's text (lists cut for length) are not these caps.

## Current state

- The built-in values of the caps, among them 50 USD for the daily limit in stable mode, sit in the parameter table, whose record holds a value, a provenance and a source and no kind (`improve/params.py` in the engine, its parameter table).
- A new issue lists the first five of its candidates (`improve/prebinding.py`, the constant `RELATED_MAX`).
- `report --loop` counts loop spend as children, proposer and trials (`improve/loop_report.py`).
- The issue cap `loop_issue_cap` has no default and `config show` says `none` for it ([ICAP-B18](../specs/loop-issue-cap.spec.md)).
- The loop proposes in `dev` and in `stable` mode at `propose` or `trial`, a workflow that declares no level is at `file`, and a machine may lower a level and never raise it ([PRP-B23](../specs/loop-own-proposals.spec.md), [LOP-B13](../specs/loop-own-proposals.spec.md)).

## Forces

- C1 (constraint): the loop proposes in every mode, for whoever sets the level. Source: the owner, 2026-12-23.
- C2 (constraint): a person merges, no level merges and the loop drafts no engine code. Source: [PRP](../specs/improvement-proposals.spec.md).
- C3 (constraint): no count limit holds back a report or a proposal; evidence keeps the loop from repeating itself. Source: the owner, 2026-12-24.
- C4 (constraint): no built-in value of a money or count cap stops the loop's work in any mode. Source: the owner, 2026-12-28.
- C5 (constraint): the evidence thresholds and the size bound of one session's input keep their values. Source: the owner, 2026-12-28.
- F1: a finding becomes a change to review without a person writing it.
- F2: a reviewer can tell a measured change from an unmeasured one.
- F3: proposer sessions and trials cost money, a trial of a large workflow hundreds of dollars.
- F4: the volume of proposals and what the loop spends, by kind of work, is visible.
- F5: one setting stops the proposals.
- F6: a person or a package can give a bound and see it with its layer.
- F7: a proposal publishes no work that a person has not published.

## Options considered

### No built-in limit, each cap an optional setting, a proposal for each open cause, level `file` by default

How it works: the nine caps are run settings that a person or a package gives, and with none given the loop does its whole work; it drafts a proposal for each open cause; a workflow that declares no level stays at `file`.
For: C1 to C5, F1, F4 to F7. Against: a machine that sets `propose` spends with no ceiling until a person gives one (F3).

### Keep some or all of the cap defaults

How it works: the stable-mode daily limit, or every cap, keeps its number and a setting raises it.
Against: breaks C4.

### One proposal a day for each workflow, or a cap on the proposals open at a time

How it works: a count limit of one a day, or no new proposal while a number of them wait.
Against: breaks C3.

### Propose by default

How it works: a package that declares no level is at `propose`.
Against: on one machine's store a run's findings belong to 32 open causes on average, so a first run would start 30 to 60 proposer sessions, many for one root cause (F3).

### Trial by default

How it works: the default level is `trial`, so a proposal opens a pull request only after a trial shows it better.
For: every pull request carries a measurement (F2). Against: trials cost much (F3), and a workflow with no reviewed case set opens nothing (F1).

### Merge automatically after a passing trial

How it works: a proposal that is shown better merges without a person.
Against: breaks C2; small trials confirm only large effects.

## Decision

We will give the loop no built-in limit on its work, propose for each open cause in every mode with no count limit, keep `file` as the default level for now, and leave the merge to a person.

- After a final exit the loop drafts a proposal for each workflow-side cause (side, unit and cause word; equal root causes under other symptoms are not recognised here) that a finding of the run belongs to and that has no live proposal, best ranked first, one after the other.
- A cause whose last proposal was refused, or whose trial did not show it better, is proposed again only when what its unit reads, its findings or the proposer's brief and rules differ, unless that proposal ended for a reason of the environment; otherwise it is passed over as `nothing_new`.
- Autonomy is a per-workflow ladder (`record`, `file`, `propose`, `trial`): a workflow that declares none is at `file`, a machine may only lower a level, a value that names no level is read as `file`, and the improvement mode does not decide whether the loop proposes. The default goes to `propose` when equal root causes are recognised.
- No money or count cap has a value of its own, in any mode: each is a run setting that a person or a package may give, shown by `config show` with its layer or as `none`, and honoured as given. What a daily limit leaves is the cost cap of each proposer and judge session.
- The thresholds and the size bound of a session's input keep their values; a parameter says whether it is a cap or a threshold, and why, and a cap holds no value.
- What the loop spent is shown by kind of work in `report --loop`, the loop's summary and an inline exit's output; `report --loop` shows the volume and cost of proposals for each run.
- A proposal's branch is pushed only when its starting commit is on the remote, and its pull request is based on the default branch or the branch the checkout stood on; no level merges and the loop drafts no engine code.

The behaviours are in [the loop's limits](../specs/loop-limits.spec.md), [the loop's own proposals](../specs/loop-own-proposals.spec.md) and [IMD](../specs/improvement-data.spec.md).

## Decision rationale

- C1: met; the mode is out of the rule. C2: met; every level ends at a draft pull request at most. C3: met; no number holds back a proposal, and the evidence rule stops repeats. C4: met; no cap has a value of its own. C5: met; thresholds and the input size bound are not caps.
- F1: met for every workflow with a cluster of findings. F2: met in part; an untried proposal says so, and only a trial measures one. F3: given up in part; a machine at `propose` or `trial` spends with no ceiling until a person gives one; the level `file` holds that back.
- F4: met; spend is shown by kind of work, capped or not. F5: met; the level `file` in a settings file stops the proposals. F6: met; each cap is a setting with its layer shown. F7: met; nothing unpublished is pushed.

## Consequences

- A reviewer gets a patch and a rule sentence instead of an issue, from either mode; a machine that sets `propose` or `trial` spends with no ceiling until a person gives one, and one that sets nothing sees no proposal.

## Risks

- A machine that sets `propose` spends a large sum on many proposals at its first run. Limited by: the default level `file`, a cap that a person or a package gives, and the change note naming the settings. Noticed by: the spend lines of `report --loop`.
- A reviewer merges an untried change as if it were measured, or draft pull requests pile up unread. Limited by: the pull request saying that nothing measured it, no level merging and the evidence rule. Noticed by: merged proposals that the post-release watch does not hold, and the volume in `report --loop`.

## Assumptions

- A1: "including by default" covers the nine caps of LLIM-B1 and not only the issue cap. Check: the owner reads the list. If wrong: a record that replaces this one gives the cap the owner meant to keep a default.
- A2: a value a settings file already holds, such as 50 USD, stays a given value, and the kinds of LLIM-B7 are the split the owner wants. Check: `config show` on such a machine; the owner reads one report. If wrong: an upgrade step removes the value, or the kinds are redrawn.
- A3: a draft pull request can be opened in the workflow's repository, the evidence rule stops a refused cause from coming back, and an untried draft pull request is worth a reviewer's time. Check: proposals with no pull request, refusals of one cause over a week, the share of untried proposals that merge. If wrong: `propose` is not made the default.

## Revisit when

- Issue #727 is closed.
- The loop's spend in `report --loop` for one machine passes 500 USD in 30 days.
- Ten proposals have been merged and held after release.
