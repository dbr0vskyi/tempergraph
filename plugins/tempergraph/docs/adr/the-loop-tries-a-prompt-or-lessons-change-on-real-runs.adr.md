# The loop tries a prompt or lessons change on real runs

Stands beside [`improvement-closes-through-measured-proposals`](improvement-closes-through-measured-proposals.adr.md): adds a measure on real runs, merges nothing.

Stands beside [`paired-trial-on-a-fixed-case-set`](paired-trial-on-a-fixed-case-set.adr.md): compares runs that arrive, not kept cases.

Stands beside [`lessons-are-versioned-workflow-content`](lessons-are-versioned-workflow-content.adr.md): a tryout changes no package.

Stands beside [`a-thread-keeps-the-package-content-it-started-on`](a-thread-keeps-the-package-content-it-started-on.adr.md): a tryout thread keeps the registered content with the change over it.

Stands beside [`a-run-carries-scrubbed-thread-state-on-its-own-branch`](a-run-carries-scrubbed-thread-state-on-its-own-branch.adr.md): a thread that uses a tried change is not carried.

Stands beside [`the-loop-has-no-built-in-limit-on-its-work`](the-loop-has-no-built-in-limit-on-its-work.adr.md): the daily limit it assumes in stable mode is a setting with no default; what it decides about trying a change on real runs stands.

| | |
|---|---|
| Status | proposed |
| Date | 2026-12-23 |
| Authors | Claude (discovery session for the owner) |
| Supersedes | — |

## Context

The loop can propose a change of a step's prompt or lessons, but nothing measures it on the work that follows, so it waits for a person. The owner decided: "our goal is to build self-improved workflows which could be better just by running them" and "Loop may try a proposal on real runs", for prompts and lessons only, with automatic revert. The owner has not yet chosen two things: what "kept" gives a following run, and whether trying is off until switched on or on wherever the loop may propose. The documents carry one value of each as a working default (a kept change is only offered; trying is off until switched on), and the section "Choices for the owner" puts both before the owner.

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

### C. A kept change is only offered

How it works (`tryout.kept_use` `offer`, the working default): later runs read the package without the change, which goes into a draft pull request at `propose` or `trial`, and at `file`, the default, only when a person runs `improve open`.
For: C2, F4. Against: F1, because a change shown to help helps no run until a person merges it.

### D. A kept change stays in use and is offered

How it works (`tryout.kept_use` `use`, specified in TRY-B29 and TRE-B34): every later run of the workflow on this machine reads the change, as well as the offer of C, until the source takes it, a person declines or drops it, a guard reverts it, or its ground changes.
For: F1. Against: F4, because an unmerged change runs on scheduled and pipeline runs too, which nobody is told of at their start. Against: F2 and F3, because no run is held out once it is kept, so a harm after the keep is seen only by labels on the runs already counted and by a person. Against: F5, in part, because a run that nobody can tell cannot refuse by an option. The other tryouts of the workflow wait while it is in use, however long the source takes. A run that reads it has a content version that no registration holds, so a promotion window by the current version (PRO-B8) holds no run, and the first 10 runs after its merge are compared with a base version that has had few runs since the keep (PRP-B9).

### E. Off until switched on (`off`)

How it works (`tryout.default` `off`, the working default): only a package that declares `improvement.tryout` `on` tries.
For: F4, F5. Against: F1, because no workflow tries anything until someone says so.

### F. On where the loop may propose (`where_proposing`)

How it works (`tryout.default` `where_proposing`): a package that declares nothing tries wherever the loop may propose its own.
For: F1. Against: F4 and F5, because runs carry untested changes by default.

## Decision

We will take option B, as [`real-run-tryouts.spec.md`](../specs/real-run-tryouts.spec.md) and [`tryout-ends.spec.md`](../specs/tryout-ends.spec.md) state it. The owner decided option B itself (the two sentences in Context) and that a change of prompt text or lessons is tried, with automatic revert. The owner has not chosen between C and D (what "kept" gives) or between E and F (the default of the switch). Each pair is one named parameter, `tryout.kept_use` (`offer` is C, `use` is D) and `tryout.default` (`off` is E, `where_proposing` is F), and both values of each are specified. The working defaults are C and E, so that nothing is exposed until the owner chooses; they are no choice of the owner's.

## Decision rationale

- C1 is met: eligibility takes only prompt text and lessons, and guards revert without a person.
- C2 is met: the loop merges nothing under either value of `tryout.kept_use`; a kept change is at most a draft pull request, and under `use` also in use on this machine.
- C3 is met: runs of two grounds are never added, and no model decides.
- C4 is met: a package declares the switch, and its source is never written.
- F1 is met in part: the loop runs tryouts alone, but at the working defaults no workflow tries until switched on (E) and a kept change helps no run until merged (C). F and D each close that gap and give up what their options say.
- F2 is met in part: a hash assigns the groups, the exact test counts runs, and a judged cause needs confirmed passes, only as good as the later checks.
- F3 is met in part: half the runs are exposed until a guard breaks, which takes 8 runs a group.
- F4 is met at `offer`: only runs drawn `with` read an unmerged change. At `use` it is not met once a change is kept.
- F5 is met: a run is told and may refuse; nobody reads a pipeline's or a schedule's run, so it is never drawn. At `use` a kept change is read by such a run too, which is told nothing and refuses only by the machine setting.
- F6 is met where a daily limit exists: a tryout's extra cost counts against it.
- A grader or engine change restarts the counts, not the tryout: the change may still help, and only runs of one ground compare. It stops where the change cannot run.
- One tryout per workflow at a time, because cost, pauses and outcomes are figures of a whole run.

A reader asks what a harmful change reaches before it is reverted. A guard needs 8 counted runs in each group (`tryout.guard_min_runs`), so at least 8 runs that read the change have ended before any revert, and with the measured 5 to 6 final exits a day and an even draw that is about 3 days for a change that harms every run; a change that harms by less takes longer or is never reverted, and a run that never ends is not counted except in the pause and touch figures. Runs that read it and are in flight at the revert finish on it (TRY-B15), unless a person moves them (TRY-B22).

No default has data behind it:

| Parameter | Default | Why |
|---|---|---|
| `tryout.default` | `off` | a switch that exposes runs waits to be asked; the owner has not chosen |
| `tryout.kept_use` | `offer` | a change that no person has read is not used by every run; the owner has not chosen |
| `tryout.share` | 0.5 | equal groups need the fewest runs |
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

By the cause rule alone, a simulation of the rule as the specs state it (20,000 tryouts a case, 5.5 final exits a day, an even random draw) keeps a change that does nothing about 1 time in 50 (1.3 to 2.3 in 100), a change that halves a cause found in half the runs about 6 times in 10, and one that moves it from 50 to 35 percent about 1 in 4. A cause found in 30 percent of runs, halved, is kept about 1 time in 3, and one found in 10 percent about 1 in 16; a 60 percent cause that falls by half is kept 3 times in 4, a 30 percent one needs to fall by four fifths to be kept 8 times in 10, and a 10 percent one that vanishes is kept only 1 time in 5. Most tryouts end with no difference shown. The guards lower the keep further and can revert a change that does nothing: with per-run noise of the kind a simulation can only assume (cost spread 0.6 in logarithm, 0.6 pauses and 0.4 touches a run, 75 percent of gates on the first try, 80 percent met, 5 percent escapes), 7 margins checked after each run reverted about 1 change in 5 that did nothing and cut the keep of a halved 50 percent cause to about 1 in 4. No data stands behind that noise, which is why `improve tryout aa` measures it on the real runs. A tryout holds its workflow's slot for about 16 days, and every engine or package change restarts its counts. A cluster whose tryout failed gets no new proposal until a person closes the old one. At `trial` a kept change is offered even on a `not_shown` trial, which the loop's own step never does (PRP-B23), but not past a trial that bars a request (TCO-B2, STT-B25).

## Choices for the owner

The owner has decided that the loop may try a proposal on real runs. Two things are still open. Each pair is one named parameter, both values are specified, and the documents are written with the working default of each; the owner has not chosen it.

1. What a following run gets once a change is kept.
   - Offer only (`tryout.kept_use` `offer`, the working default): later runs read the package without the change, which goes to the source as a draft pull request. It gives up that a change shown to help helps no run until a person merges it, so a workflow does not get better by being run alone.
   - Use and offer (`use`): every later run of the workflow on this machine reads the change, scheduled and pipeline runs included, and it is offered to the source until the source takes it or a person declines or drops it. It gives up that an unmerged change runs without being read by anyone, that no run is held out after the keep (a harm is seen only by labels on the runs already counted and by a person), that the workflow's other tryouts wait while it is in use, and that promotion windows by the current version and the comparison after its merge have few or no runs of their own meanwhile.
2. The default of the switch.
   - Off until switched on (`tryout.default` `off`, the working default): only a package that declares `improvement.tryout` `on` tries. It gives up that no workflow improves by being run until someone declares it.
   - On wherever the loop may propose (`where_proposing`): a package that declares nothing tries. It gives up that real runs carry changes nobody asked for, until each owner of a package says `off`.

Merging stays a person's act in every option. Until the owner chooses, the working defaults expose no run.

## Risks

- A prompt learns to satisfy a weak judge and still passes unrelated later checks. Limited by: confirmed passes, guards and a person merging. Noticed by: escapes and `disagree` labels on kept changes.
- A guard reverts on noise. Limited by: the margins, 8 runs a group and p ≤ 0.01. Noticed by: an equal-groups tryout that ends `reverted`.
- People refuse more when drawn `with`, and only a run drawn `with` is told, so refusals fall on one group and not the other. Limited by: a refused share above 0.2 blocks a keep. Noticed by: `improve tryout list`. In a simulation in which 30 percent of the work is hard and a person refuses a `with` draw only on hard work, a refused share of 15 to 20 percent of `with` draws raised the keep of a change that does nothing from about 2 in 100 to about 5 in 100.
- Text from a run or an issue reaches the prompts of later runs through a proposal, and nobody reads it before the first run that uses it. Limited by: only prompt text and lessons are taken, never a tool, limit, script or file; the literals rule (PRP-B3, LSN-B7) refuses URLs, ids and quotes but not an instruction in words; the switch is off until set; a person is told at each `with` run. Noticed by: the guards and a person who reads the change in `improve tryout list`.
- At `use`, a kept change nobody merges or declines keeps its workflow's slot and its read by every run. Limited by: `improve tryout drop` and `loop_tryout: off`. Noticed by: `improve tryout list`.
- Offered changes are never merged. Limited by: the request, or the `improve open` call that `improve tryout list` prints. Noticed by: `kept` tryouts with no merge.
- A machine that updates its engine often never reaches a look. Limited by: `tryout.max_days`. Noticed by: `tryout_restarted` records.

## Assumptions

- A1: the runs of the two groups are independent draws of the same work. Check: equal-groups tryouts end `kept` at most 1 in 20. If wrong: the bound on a false keep is wrong and the test is replaced.
- A2: an agent or orchestrator that starts a run reads the line and can refuse. Check: watch refusals of those callers. If wrong: only a person's run should be drawn.
- A3: enough loop proposals alter only template text and lessons. Check: the share of `other_change` and `grader_side` refusals. If wrong: the loop's proposer is told to keep to them.
- A4: the loop proposes, and its daily limit, where one is in force (a person's `daily_cap_usd` in any mode, stable mode's default), holds on its proposals and trials (PRP-B23, LOP-B1), its limit on its judges in stable mode only (SIL-B20); a defect recorded against a run and a pass right by survival are not yet specified at this base. Check: re-read TRY-B9, TRE-B4, TRE-B10 and TRE-B23 when they are. If wrong: re-point them.

## Revisit when

Ten tryouts have ended
An equal-groups tryout ends `kept` more often than 1 in 20
The engine records which builds change what a gate does
