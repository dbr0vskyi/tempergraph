# The loop tries a prompt or lessons change on real runs

Stands beside [`improvement-closes-through-measured-proposals`](improvement-closes-through-measured-proposals.adr.md): adds a measure on real runs, merges nothing.

Stands beside [`paired-trial-on-a-fixed-case-set`](paired-trial-on-a-fixed-case-set.adr.md): compares runs that arrive, not kept cases.

Stands beside [`lessons-are-versioned-workflow-content`](lessons-are-versioned-workflow-content.adr.md): a tryout changes no package.

Stands beside [`a-thread-keeps-the-package-content-it-started-on`](a-thread-keeps-the-package-content-it-started-on.adr.md): a tryout thread keeps the registered content with the change over it.

Stands beside [`a-run-carries-scrubbed-thread-state-on-its-own-branch`](a-run-carries-scrubbed-thread-state-on-its-own-branch.adr.md): a thread that uses a tried change is not carried.

| | |
|---|---|
| Status | proposed |
| Date | 2026-12-23 |
| Authors | Claude (discovery session for the owner) |
| Supersedes | — |

## Context

The loop can propose a change of a step's prompt or lessons, but nothing measures it on the work that follows, so it waits for a person. The owner decided: "our goal is to build self-improved workflows which could be better just by running them" and "Loop may try a proposal on real runs", for prompts and lessons only, with automatic revert. The owner has not chosen what a kept change does, or whether the switch is off by default; the documents carry `offer` and `off`.

## Current state

- A proposal is trialled on kept cases or opened as a draft pull request, and nothing tries it on later runs (PRP-B8 and PRP-B23 in [`improvement-proposals.spec.md`](../specs/improvement-proposals.spec.md)).
- A thread takes and keeps the registered package content ([`thread-package-content.spec.md`](../specs/thread-package-content.spec.md), TPC-B1 and TPC-B2).
- A cause is counted over the real runs of one version ([`cause-rates-by-version.spec.md`](../specs/cause-rates-by-version.spec.md), CRV-B3 and CRV-B4).
- Over 30 days on one machine the main workflow's loop made 5 proposals, none of its own, and 0 trials, with 2 whole-run cases and no runnable step case (`docs/tasks/cl1.triage.md`).

## Forces

- C1 (constraint): only prompt text or lessons is tried, and a change that harms is reverted without a person. Source: the owner's decision, `docs/tasks/cl1.triage.md`
- C2 (constraint): the loop merges nothing. Source: PRP-B8 and the task
- C3 (constraint): both groups are graded by the same graders, and comparing calls no model. Source: criteria 7 and 8 of `docs/tasks/cl1.triage.md`
- C4 (constraint): the engine names no workflow, and trying writes nothing into a package's source. Source: [`engine-workflow-boundary.spec.md`](../specs/engine-workflow-boundary.spec.md) and criterion 5 of the same note
- F1: a workflow gets better by being run, with nobody starting or ending anything
- F2: a kept change rests on evidence that is hard to fool, a prompt that satisfies a weak judge above all
- F3: a bad change costs as few runs as possible
- F4: an unmerged change spreads no further than its evidence
- F5: whoever starts a run knows and can refuse
- F6: the loop spends no more than its daily limit

## Options considered

### A. Trials on kept cases only, as today

How it works: a trial on kept cases decides, and a draft pull request follows.
For: C1 to C4, F2, F4, F6. Against: F1, because with no runnable step case nothing was measured in 30 days.

### B. Try on the runs that follow, and revert automatically

How it works: a share of the runs a person, agent or orchestrator starts reads the change; the two groups are compared from records; guards revert at once; two looks can keep it.
For: C1 to C4, F1, F3, F5, F6. Against: F2, because runs are not paired by case, and most tryouts end with no difference shown.

### C. A kept change is only offered (`offer`)

How it works: later runs read the package without the change, which is offered as a draft pull request.
For: C2, F4. Against: F1, because a change shown to help helps no run until a person merges it.

### D. A kept change stays in use and is offered (`use`)

How it works: every later run on this machine reads the change until the source takes it, a person declines or drops it, or its ground changes.
For: F1. Against: F4, because an unmerged change runs on scheduled runs too, and counts by source version (promotion window, cause rates, the comparison after a release) get no runs.

### E. Off until switched on (`off`)

How it works: only a package that declares `improvement.tryout` `on` tries.
For: F4, F5. Against: F1, because no workflow tries anything until someone says so.

### F. On where the loop may propose (`where_proposing`)

How it works: a package that declares nothing tries wherever the loop may propose its own.
For: F1. Against: F4 and F5, because runs carry untested changes by default.

## Decision

We will take option B, as [`real-run-tryouts.spec.md`](../specs/real-run-tryouts.spec.md) and [`tryout-ends.spec.md`](../specs/tryout-ends.spec.md) state it. C against D and E against F stay the owner's: each is one parameter, set to C and E until the owner picks.

## Decision rationale

- C1 is met: eligibility takes only prompt text and lessons, and guards revert without a person.
- C2 is met: a kept change is at most a draft pull request.
- C3 is met: runs of two grounds are never added, and no model decides.
- C4 is met: a package declares the switch, and its source is never written.
- F1 is met: the loop takes, runs and ends tryouts alone. Under C the gain waits for a merge.
- F2 is met in part: a hash assigns the groups, the test is exact and counts runs rather than correlated judgements, and a judged cause needs confirmed passes, which are only as good as the later checks.
- F3 is met in part: half the runs are exposed until a guard breaks, which takes 8 runs a group.
- F4 is met under C and E.
- F5 is met: a run is told and may refuse. Nobody reads a pipeline's or a schedule's run and its output is used unattended, so it is never drawn.
- F6 is met where a daily limit exists: a tryout's extra cost counts against it.
- A grader or engine change restarts the counts, not the tryout: the change may still help, and only runs of one ground compare. It stops where the change cannot run.
- One tryout per workflow at a time, because cost, pauses and outcomes are figures of a whole run.

No default has data behind it:

| Parameter | Default | Why |
|---|---|---|
| `tryout.default` | `off` | a switch that exposes runs waits to be asked |
| `tryout.share` | 0.5 | equal groups need the fewest runs |
| `tryout.after_keep` | `offer` | keeps an unmerged change off the runs meanwhile |
| `tryout.first_look` | 20 | smallest group that shows a large effect |
| `tryout.max_runs` | 40 | about 16 days at the measured run rate |
| `tryout.alpha` | 0.05 | the trial's bar, halved over the two looks |
| `tryout.max_days` | 45 | frees the slot when runs stop arriving |
| `tryout.guard_min_runs` | 8 | the trial's own minimum of pairs |
| `tryout.guard_alpha` | 0.01 | read after every run, so stricter |
| `tryout.guard_cost` | 0.15 | the margin of the trial's cost guard |
| `tryout.guard_pauses` | 0.25 | one more pause in four runs is felt |
| `tryout.guard_touches` | 0.25 | one more rescue or steer in four runs is felt |
| `tryout.guard_first_try` | 0.10 | twice the release comparison's margin, for small groups |
| `tryout.guard_met` | 0.10 | the same margin for outcomes |
| `tryout.guard_defect` | 0.05 | a defect after a pass is rare and costly |
| `tryout.guard_contradiction` | 0.05 | a contradicted pass is rare and costly |
| `tryout.min_confirmed` | 10 | half of the first look's group has evidence past the judge |
| `tryout.guard_confirmed` | 0.10 | the margin of the other pass shares |
| `tryout.max_refused_share` | 0.2 | beyond one in five, the group is not a random draw |

## Consequences

A change that halves a cause found in half the runs is kept about 6 times in 10, and one that moves it from 50 to 35 percent about 1 in 4, so most tryouts end with no difference shown. A tryout holds its workflow's slot for up to about 16 days, and every engine build or package change restarts its counts. A tryout leaves its proposal's state alone, so a cluster whose tryout failed gets no new proposal until a person closes the old one.

## Risks

- A prompt learns to satisfy a weak judge and still passes unrelated later checks. Limited by: confirmed passes, guards and a person merging. Noticed by: escapes and `disagree` labels on kept changes.
- A guard reverts on noise. Limited by: the margins, 8 runs a group and p ≤ 0.01. Noticed by: an equal-groups tryout that ends `reverted`.
- People refuse more when drawn `with`. Limited by: a refused share above 0.2 blocks a keep. Noticed by: `improve tryout list`.
- Changes kept in use stack, and their joint effect is not measured. Limited by: one at a time, both groups reading what is kept. Noticed by: `report` showing cost or gate escapes rising after a keep.
- A machine that updates its engine often never reaches a look. Limited by: `tryout.max_days`. Noticed by: `tryout_restarted` records.

## Assumptions

- A1: the runs of the two groups are independent draws of the same work. Check: equal-groups tryouts end `kept` at most 1 in 20. If wrong: the bound on a false keep is wrong and the test is replaced.
- A2: an agent or orchestrator that starts a run reads the line and can refuse. Check: watch refusals of those callers. If wrong: only a person's run should be drawn.
- A3: enough loop proposals alter only template text and lessons. Check: the share of `other_change` and `grader_side` refusals. If wrong: the loop's proposer is told to keep to them.
- A4: the loop proposes, and its daily limit holds, in stable mode only (PRP-B23, SIL-B20); a defect recorded against a run and a pass right by survival are not yet specified at this base. Check: re-read TRY-B9, TRE-B4, TRE-B10 and TRE-B23 when they are. If wrong: re-point them.

## Revisit when

Ten tryouts have ended
An equal-groups tryout ends `kept` more often than 1 in 20
The engine records which builds change what a gate does
