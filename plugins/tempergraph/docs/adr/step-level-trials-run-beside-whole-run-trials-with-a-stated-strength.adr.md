# Run step-level trials beside whole-run trials and state how strong their verdict is

Stands beside [`paired-trial-on-a-fixed-case-set`](paired-trial-on-a-fixed-case-set.adr.md), which decides the paired trial and its sign test; this record decides that a proposal that changes one step may also be compared at that step, with that record's pairs, sign test and minimum of pairs unchanged.

Stands beside [`steps-and-their-graders-change-apart`](steps-and-their-graders-change-apart.adr.md), which decides that a trial measures a producer proposal against an unchanged gate; this record decides that its trial runs may be runs of one step, and keeps that rule.

Stands beside [`the-loop-has-no-built-in-limit-on-its-work`](the-loop-has-no-built-in-limit-on-its-work.adr.md): the trial cap it measures a trial against is a setting with no default; what it decides about step trials stands.

## Context

This record replaces [`step-level-trials-run-beside-whole-run-trials`](step-level-trials-run-beside-whole-run-trials.adr.md) whole and restates what still holds. A design review of the first step-level specifications found a guard that fires on noise, a pause, a narrowed step or a lower cost that can win, a trial that spends before it has a noise run, and a verdict whose strength nobody stated; the specifications are corrected in the same change, and the decision changes with them.

## Current state

- Each arm of a trial runs a whole workflow per case at the case's base, and a trial stops at its cap ([PRP-B18](../specs/improvement-proposals.spec.md), [PRP-B7](../specs/improvement-proposals.spec.md)).
- A whole run costs 19 to 37 USD and 14 cases on two arms about 520 USD, against the cap of 200 USD ([PRP-B7](../specs/improvement-proposals.spec.md)), in the owner's measurement in the analysis titled "Spec a trial can run one step on step cases and score the first attempt of its check", section "Measured".
- A runner for one step and its gate exists and no trial uses it ([EVS-B30](../specs/eval-step-cases.spec.md)).
- A trial is decided on out-of-sample non-tied pairs by a sign test, with at least 8 such pairs ([PRP-B19](../specs/improvement-proposals.spec.md)).
- A step trial counts a pause against its arm, grades a first attempt with the case's `expect` assertions and reads cost only as a guard ([STT-B4, STT-B10, STT-B12](../specs/step-level-trials.spec.md)).
- A trial on a step target needs an A/A record of the current version and cases that can differ, and states its chance of showing a true improvement ([STT-B8, STE-B4, STE-B7](../specs/step-trial-evidence.spec.md)).
- A proposal changes one side only, and a fixture that holds a line of a real thread's text is refused before a case enters a package ([PRP-B1](../specs/improvement-proposals.spec.md), [CCI-B7](../specs/calibration-case-comparison.spec.md)).

## Forces

- C1 (constraint): A proposal changes one side only, and a trial measures the producer against an unchanged gate. Source: [PRP-B1](../specs/improvement-proposals.spec.md)
- C2 (constraint): A judge never grades a target that a check grades. Source: [EVS-B16](../specs/eval-suites.spec.md)
- C3 (constraint): No text of a real thread is in a package, a record, a report or a pull request. Source: [CCI-B7](../specs/calibration-case-comparison.spec.md), [SEC-B9](../specs/security.spec.md)
- C4 (constraint): The engine names no workflow. Source: `CLAUDE.md`, [EWB-B2](../specs/engine-workflow-boundary.spec.md)
- C5 (constraint): The body of an accepted record is not edited. Source: `.claude/rules/temperspec/decision.rule.md`
- C6 (constraint): A verdict claims no more than its evidence supports. Source: the design review of the first step-level specifications
- F1: A verdict fits under the trial cap, so the loop can reach one.
- F2: A verdict is evidence about the workflow's outcome, not only about one step.
- F3: What is built reuses the step runner, the pairs and the sign test.
- F4: A step's first-attempt share is measured over several trials, not one.
- F5: A trial cannot be won by pausing, by doing less or by costing less, and no guard fires on noise.
- F6: A person can read how strong a verdict is.

## Options considered

### A. Step-level trials beside whole-run trials, graded by the check and guarded on cost (chosen)

How it works: a trial reads a step's check on reviewed step cases, `k` times per case and arm, graded by the check alone; a pause counts against its arm, cost is a guard, the guards compare rates with a margin, a noise run of the current version precedes any spend, and the verdict carries the scope `step`, an outcome field and its chance of showing a true improvement.
For: F1, F3, F4, F5, F6. Against: F2, since the verdict is about one step; more refusals before spend.

### B. Lower the cost of whole runs

How it works: keep whole runs and cut their cost by a cheaper alias, fewer cases or a stop after the changed step.
For: F2. Against: F1, since fewer than 8 non-tied pairs cannot decide ([PRP-B19](../specs/improvement-proposals.spec.md)) and the cheaper run measures something else.

### C. Replay recorded transcripts

How it works: replay a recorded step session against the proposed prompt and score the replay.
Against: C3, since a transcript is a thread's text. Set aside: it breaks C3.

### D. Build on the first specifications unchanged

How it works: one failure fails a check guard, a pause leaves the share, cost is a target and the noise run is read at the verdict.
For: F1, F3. Against: F5 and F6, since two identical arms fail the check guard in about two of three 12-case sets.

## Decision

We will run step-level trials beside whole-run trials, graded by the check alone ([STT-B1, STT-B9](../specs/step-level-trials.spec.md)). The targets are `check_first_try` and `check_attempts`; a first-attempt pass includes the case's `expect` assertions, a paused or ungraded trial counts against its arm, and an arm whose ungraded share exceeds the other's by a margin is `not_comparable` ([TCO-B5](../specs/trial-comparability.spec.md)). Cost is a guard and never a target, and the check and attempts guards compare rates with a margin ([STT-B13, STT-B27, STT-B28](../specs/step-level-trials.spec.md)). A trial is refused before spend without an A/A record of the current version, under a minimum discriminating share and with too few pairs that could be non-tied, and counts only out-of-sample cases ([STT-B8, STE-B4 to STE-B6](../specs/step-trial-evidence.spec.md)). The verdict states its chance and says `not_shown` means "not shown with these cases" ([STE-B7, STE-B8](../specs/step-trial-evidence.spec.md)); a step win of unknown outcome opens no pull request from the loop ([STT-B29](../specs/step-level-trials.spec.md)). The new parameters are guesses with provenance `default_no_data` ([IMD-B23](../specs/improvement-data.spec.md)):

- `trial.step_guard_check` 0.10: ten points are about two standard errors between two arms of 60 graded trials at a pass share of 0.9.
- `trial.step_guard_min_trials` 11: with margin 0.10, one failure in 11 graded trials (0.09) cannot exceed it, so a single failure never fails the check guard.
- `trial.step_guard_attempts` 0.15: the cost guard's margin, since a retry adds attempts and cost together.
- `trial.step_ungraded_margin` 0.10: six more ungraded trials of 60 change what an arm reaches, which is more than noise.
- `trial.step_min_discriminating` 0.5: under half the cases able to differ, 8 non-tied pairs of 12 cases are out of reach.
- `trial.step_aa_cap_usd`, the value of `trial.step_cap_usd` until the owner sets it: an A/A run costs what a trial costs.
- `trial.step_min_cases` stays 12, its chance beside it in [STE-B7](../specs/step-trial-evidence.spec.md): 63 percent on 12 cases alike and 32 percent on a mixed set at an effect of 0.5 to 0.75, below 70 percent. 14 cases alike (75 percent) or 20 cases of the mix of 3 in 4 (80 percent) reach it; review of each case is the cost, so the default stays and the owner may raise it.

## Decision rationale

- C1, C2, C3 and C4 hold: the arm changes the producer and refuses a patch to what grades it (C1), no judge session starts (C2), a case enters a package only as a rewrite (C3), and the specs and this record name no workflow (C4).
- C5 holds: the replaced record and the two older ones gain a pointer line and nothing else.
- C6 holds: the scope, the outcome field, the table of chances and the words on `not_shown` say what the verdict supports.
- F1 is met in part: a step trial costs less than a whole run by an amount no one has measured (A1), and the A/A run adds a cost.
- F2 is given up in part: the outcome field and the comparison after a merge carry the rest.
- F3 and F4 are met: the step runner, the pairs, the sign test and `k` runs per arm are reused.
- F5 is met: a pause counts against its arm, cost never decides alone and a guard needs a margin.
- F6 is met, the minimum of cases given up in part: 12 cases show a mixed set's effect in 32 trials of 100.

## Consequences

- A finding at one step with a deterministic check can reach a verdict inside the cap.
- Two trial arms are built and kept true, a noise run precedes every trial, and a unit needs 12 reviewed step cases of which 8 out of sample can differ.
- A patch that changes a check, a criterion or the tools of a step cannot be trialled at the step.

## Risks

- Attempts under the check alone may not predict attempts in a real run. Limited by: the scope `step`, the outcome field and the comparison of the first 10 real exits after a merge. Noticed by: `regressed_after_release` on a proposal that was `shown_better` at the step.
- The table rests on independent cases with one pass chance each. Limited by: the stated model. Noticed by: A/A noise floors far from the table's.
- The margins and caps are guesses. Limited by: provenance `default_no_data` printed beside each figure they decide. Noticed by: equal arms that end `regressed` or `not_comparable`, and trials that end `aborted`.

## Assumptions

- A1: A step trial costs a small share of a whole run. Check: read the cost of each step trial in an `improve aa` record. If wrong: the cap or the case count has to rise.
- A2: The table follows from the sign test at 0.05 with 12 cases and `k` 5, as the review's 63, 13 and about 2 percent do. Check: enumerate the multinomial. If wrong: the table is rewritten and the minimum of cases reconsidered.
- A3: The check's findings alone stand in for the feedback a retry gets in a real run. Check: compare the attempts of a step trial with those of the same step in real runs. If wrong: the outcome field carries more weight than the step verdict.

## Revisit when

Live check `L-19` has a result
The engine version moves
