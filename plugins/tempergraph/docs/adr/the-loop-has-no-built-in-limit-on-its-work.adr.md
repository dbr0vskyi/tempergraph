# The loop has no built-in limit on its work, proposes for each cause it finds in every mode, and a person merges

Stands beside [`the-loop-tries-a-prompt-or-lessons-change-on-real-runs`](the-loop-tries-a-prompt-or-lessons-change-on-real-runs.adr.md): its stable-mode daily limit is a setting with no default; the rest stands.

Stands beside [`step-level-trials-run-beside-whole-run-trials-with-a-stated-strength`](step-level-trials-run-beside-whole-run-trials-with-a-stated-strength.adr.md): its trial cap is a setting with no default; the rest stands.

Stands beside [`first-release-is-simple-trusted-workflows-on-one-machine`](first-release-is-simple-trusted-workflows-on-one-machine.adr.md): its daily and trial caps are settings with no default; the rest stands.

Stands beside [`the-loop-judges-the-findings-of-earlier-pauses-at-every-final-exit`](the-loop-judges-the-findings-of-earlier-pauses-at-every-final-exit.adr.md): its daily cap is a setting with no default; the rest stands.

## Context

The owner said, on 2026-12-28, "we discussed previously there should not be limits, including by default, we could set them but it's optional and might be used by some consumers", on 2026-12-24 "I mean we should not have limits" about what the loop reports or proposes, and on 2026-12-23 "we should have proposal not only in stable mode but always". Only these words are the owner's; that the nine caps of [LLIM-B1](../specs/loop-limits.spec.md) are the ones meant, and that spend is counted by kind, are an agent's readings.

This record replaces [`the-loop-proposes-for-each-cause-it-finds-in-every-mode`](the-loop-proposes-for-each-cause-it-finds-in-every-mode.adr.md) whole. That record names stable mode's default of 50 USD as a daily limit in force. The default goes, with every other built-in value of a money or count cap on the loop's work; each part of the earlier decision that still holds is restated under `Decision`.

## Current state

- The daily limit is the run setting `daily_cap_usd`; stable mode supplies 50 USD when none is set (`plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py`, lines 51-56; [LOP-B1](../specs/loop-own-proposals.spec.md)).
- A session review, a cause analysis, a trial and a month of trials read `review.run_share`, `review.run_cap_usd`, `review.max_sessions.signals`, `analysis.cap_usd`, `trial.cap_usd` and `trial.monthly_cap_usd` as numbers with defaults (`plugins/tempergraph/engine/src/tempergraph/improve/review.py`, lines 355 and 400-411; `plugins/tempergraph/engine/src/tempergraph/improve/analysis.py`, lines 515-517; `plugins/tempergraph/engine/src/tempergraph/improve/trials.py`, lines 253-257; [SRV-B21](../specs/session-review.spec.md), [CAN-B26](../specs/cause-analysis.spec.md), [PRP-B7](../specs/improvement-proposals.spec.md)).
- A new issue lists the first five of its candidates ([PBD-B7](../specs/cause-prebinding.spec.md)).
- The issue cap `loop_issue_cap` has no default and `config show` says `none` for it ([ICAP-B18](../specs/loop-issue-cap.spec.md)).
- A parameter record holds a value, a provenance and a source and no kind ([IMD-B23](../specs/improvement-data.spec.md)).
- `report --loop` counts loop spend as children, proposer and trials, and `loop_summary` holds none ([IMD-B28](../specs/improvement-data.spec.md)).

## Forces

- C1 (constraint): the loop proposes in every mode, whoever sets the level. Source: the owner, 2026-12-23.
- C2 (constraint): a person merges, no level merges and the loop drafts no engine code. Source: [PRP](../specs/improvement-proposals.spec.md).
- C3 (constraint): no count limit holds back a report or a proposal; evidence keeps the loop from repeating itself. Source: the owner, 2026-12-24.
- C4 (constraint): no built-in value of a money or count cap stops the loop's work in any mode; a limit exists only where a person or a package gives one. Source: the owner, 2026-12-28.
- C5 (constraint): the evidence thresholds and the size bound of one session's input keep their values. Source: the owner, 2026-12-28.
- F1: a finding becomes a change to review without a person writing it.
- F2: a reviewer can tell a measured change from an unmeasured one.
- F3: what the loop spends is visible by kind of work, so that a person can set a limit where they want one.
- F4: the volume of what the loop proposes is visible.
- F5: one setting stops the proposals.
- F6: a person or a package can give a bound and see it with its layer.
- F7: a proposal publishes no work that a person has not published.

## Options considered

### No built-in value for any cap, each an optional setting, spend shown by kind

How it works: the nine caps of LLIM-B1 are run settings that a person or a package gives; with none given the loop does its whole work; a parameter record says whether it is a cap or a threshold, and a cap record holds no value.
For: C4, C5, F3, F6. Against: a machine that enables proposals and sets nothing spends with no ceiling.

### Keep the defaults and let a person raise them

How it works: the cap defaults stay and a setting raises one.
Against: breaks C4.

### Remove only the daily limit's stable-mode default

How it works: the other eight caps keep their numbers.
Against: breaks C4, since a review, an analysis or a trial still stops at a number nobody chose.

### Remove the caps and their settings

How it works: no cap exists and no setting bounds the work.
Against: gives up F6, and the owner said the caps may be set.

## Decision

We will give the loop no built-in limit on its work, propose for each open cause in every mode with no count limit, and leave the merge to a person.

- After a final exit the loop drafts a proposal for each workflow-side cause (the cluster key: side, unit and cause word) that a finding of the run belongs to and that has no live proposal, best ranked first, one after the other.
- A cause whose last proposal was refused, or whose trial did not show it better, is proposed again only when what its unit reads, its findings (a further sighting is no change) or the proposer's brief and rules differ; a proposal that ended for a reason of the environment may be tried at the next run; otherwise the cause is passed over as `nothing_new`, counted.
- Autonomy is a per-workflow ladder (`record`, `file`, `propose`, `trial`); a workflow that declares none is at `file`, a machine may only lower a level, and the improvement mode does not decide whether the loop proposes.
- No money or count cap has a value of its own, in any mode: the daily limit and the room a proposal needs under it, a cause analysis, a trial and a month of trials, a run's review money, share and sessions, and the related items a new issue lists. Each is a run setting that a person or a package may give, shown by `config show` with its layer or as `none`; a given limit bounds the work by that value alone, and what a daily limit leaves is the cost cap of each proposer and judge session.
- The thresholds and the size bound of a session's input keep their values; each parameter record says whether it is a cap or a threshold, and why.
- What the loop spent is counted by kind of work and shown by `report --loop`, the loop's summary and an inline exit's output.
- A proposal's branch is pushed only when its starting commit is on the remote, and its pull request is based on the default branch or the branch the checkout stood on; `report --loop` shows the volume and cost of proposals; no level merges and the loop drafts no engine code.

The behaviours are in [the loop's limits](../specs/loop-limits.spec.md) and the specs named under `Current state`.

## Decision rationale

- C1, C2, C3: met; the mode is out of the rule, every level ends at a draft pull request, and no number holds back a proposal while the evidence rule stops repeats.
- C4: met; no cap has a value of its own, and a setting is the only way a bound arises.
- C5: met; thresholds and the input size bound are not caps and are unchanged.
- F1: met for every workflow with a cluster of findings.
- F2: met in part; an untried proposal says so, and only a trial measures one.
- F3: met; spend is counted by kind, capped or not.
- F4: met; the report shows the volume and the cost of each run.
- F5: met; the level `file` in a settings file stops the proposals.
- F6: met; each cap is a setting with its layer shown.
- F7: met; nothing unpublished is pushed.

## Consequences

- A machine that sets `propose` or `trial` starts proposer sessions, judges and trials with no ceiling until a person gives one, and a session review reads every session its plan names.
- A new parameter cannot be added without a kind and a reason, and a cap cannot be added with a value.

## Risks

- A machine spends a large sum before anyone sets a limit. Limited by: the default level `file`, spend shown by kind, and the settings. Noticed by: the spend lines of `report --loop` and of a loop's summary.
- A reviewer merges an untried change as if it were measured. Limited by: the pull request saying that nothing measured it, and no level merging. Noticed by: merged proposals that the post-release watch does not hold.

## Assumptions

- A1: "including by default" covers the nine caps of LLIM-B1 and not only the issue cap. Check: the owner reads the list. If wrong: the cap the owner meant to keep gets a default again by a record that replaces this one.
- A2: a value a settings file already holds, such as 50 USD, stays a given value. Check: `config show` on a machine with such a file. If wrong: an upgrade step removes it.
- A3: the kinds of LLIM-B7 are the split the owner wants spend read by. Check: the owner reads one report. If wrong: the kinds are redrawn in LLIM-B7 and the report's members renamed.

## Revisit when

- Issue #727 is closed.
- The loop's spend in `report --loop` for one machine passes 500 USD in 30 days.
