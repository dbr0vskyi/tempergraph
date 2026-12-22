# Run step-level trials beside whole-run trials

Replaced by [`step-level-trials-run-beside-whole-run-trials-with-a-stated-strength`](step-level-trials-run-beside-whole-run-trials-with-a-stated-strength.adr.md), which restates this decision with the corrected targets, guards and evidence of a step trial.

Stands beside [`paired-trial-on-a-fixed-case-set`](paired-trial-on-a-fixed-case-set.adr.md), which decides the paired trial and its sign test; this record decides that a proposal that changes one step may also be compared at that step, with that record's pairs, sign test and minimum of pairs unchanged.

Stands beside [`steps-and-their-graders-change-apart`](steps-and-their-graders-change-apart.adr.md), which decides that a trial measures a producer proposal against an unchanged gate; this record decides that its trial runs may be runs of one step, and keeps that rule.

## Context

A proposal needs measured evidence before a person sees it, and the loop's trial is how it gets it. Every arm of a trial today is a whole workflow run, and most findings sit at one step with a deterministic check, so a verdict costs far more than the cases around that step are worth and lands over the cap. The question is whether a trial may also run one step and its check alone. This record does not replace [`paired-trial-on-a-fixed-case-set`](paired-trial-on-a-fixed-case-set.adr.md) or [`steps-and-their-graders-change-apart`](steps-and-their-graders-change-apart.adr.md): it only draws a boundary they did not address, the unit that one run of a trial covers.

## Current state

- Each arm of a trial runs a whole workflow per case, one child run at a time at the case's base ([PRP-B18](../specs/improvement-proposals.spec.md)).
- A trial stops at its cap and is then decided `aborted`, and a month's trials are capped ([PRP-B7](../specs/improvement-proposals.spec.md)).
- A whole run costs 19 to 37 USD and 14 cases on two arms about 520 USD, against the cap of 200 USD, in the owner's measurement (`batch-queue/tasks/tm2-spec-a-trial-can-run-one-step-on-step-cases-and-score-the-first-attempt-of-its-check.md`, section "Measured").
- A runner for one step and its gate exists and no trial uses it ([EVS-B10](../specs/eval-suites.spec.md); `plugins/tempergraph/engine/src/tempergraph/improve/suites.py` lines 255 to 316).
- The targets of a trial are six, and none reads whether a step's check passed at the first attempt ([PRP-B18](../specs/improvement-proposals.spec.md)).
- A trial is decided on out-of-sample non-tied pairs by a sign test, with at least 8 such pairs ([PRP-B19](../specs/improvement-proposals.spec.md)).
- A proposal changes one side only, and a person alone may weaken a gate ([PRP-B1](../specs/improvement-proposals.spec.md), [PRP-B2](../specs/improvement-proposals.spec.md)).
- The first grader that can decide a case is code, then an accepted judge, then a person ([EVS-B16](../specs/eval-suites.spec.md)).
- No code compares what grades the target between the two arms of a trial, and an authored case needs no reviewer ([PRP-B17](../specs/improvement-proposals.spec.md); `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` lines 72 to 73 and 335 to 342).
- A fixture that holds a line of a real thread's text is refused before a case enters a package ([CCI-B7](../specs/calibration-case-comparison.spec.md), [SEC-B9](../specs/security.spec.md)).

## Forces

- C1 (constraint): A proposal changes one side only, and a trial measures the producer against an unchanged gate. Source: [PRP-B1](../specs/improvement-proposals.spec.md); the record `steps-and-their-graders-change-apart` named in the pointer line above
- C2 (constraint): A judge never grades a target that a check grades; code is the first grader. Source: [EVS-B16](../specs/eval-suites.spec.md)
- C3 (constraint): No text of a real thread is in a package, a record, a report or a pull request. Source: [CCI-B7](../specs/calibration-case-comparison.spec.md), [SEC-B9](../specs/security.spec.md)
- C4 (constraint): The engine names no workflow. Source: `CLAUDE.md`, [EWB-B2](../specs/engine-workflow-boundary.spec.md)
- C5 (constraint): The body of an accepted record is not edited; a pointer line is the only edit. Source: `.claude/rules/temperspec/decision.rule.md`
- C6 (constraint): A verdict claims no more than its evidence supports. Source: the owner's request cited in the third item of Current state
- F1: A verdict fits under the trial cap, so the loop can reach one.
- F2: A verdict is evidence about the workflow's outcome, not only about one step.
- F3: What is built reuses the step runner, the pairs and the sign test.
- F4: A step's first-attempt share is measured over several trials, not one.

## Options considered

### A. Step-level trials beside whole-run trials (chosen)

How it works: a trial whose target reads a step's check runs that step and its check on reviewed step cases, `k` times per case and arm, graded by the check alone with no judge session; whole-run trials stay as they are, and the verdict is marked with the scope `step` and an outcome field read from whole-run evidence.
For: F1, F3, F4. Against: F2, since the verdict is about one step; a second arm to build and keep true.

### B. Lower the cost of whole runs

How it works: keep one arm of whole runs and cut its cost by a cheaper model alias, by fewer cases or by stopping each run after the changed step.
For: F2, since the runs stay whole. Against: F1, since fewer than 8 non-tied pairs cannot decide ([PRP-B19](../specs/improvement-proposals.spec.md)) and a cheaper alias or a stopped run measures something other than the workflow.
Set aside: the cost of a whole run is the cost of every step, and the cap holds only by cutting below the minimum pairs or by changing what is measured.

### C. Try a proposal on recorded transcripts

How it works: replay a recorded step session against the proposed prompt and score what the replay produces.
For: F1, since no model session runs for the replayed turns. Against: a transcript is a thread's text and cannot be kept in a package (C3), and the tool results it holds are those of the old prompt, so the replay does not measure the new one.
Set aside: it breaks C3.

### D. Do nothing

How it works: trials stay whole-run only.
For: F2, and nothing is built. Against: F1, since a verdict is far over any cap and a trial ends `aborted` before it can show anything.
Set aside: the loop's trial cannot reach a verdict for the findings it files most.

## Decision

We will run step-level trials beside whole-run trials. A trial whose target is `check_first_try`, `check_attempts` or `step_cost` runs one step and its check on reviewed step cases for both versions, graded by the check alone ([STT-B1, STT-B9](../specs/step-level-trials.spec.md)). A proposal that edits what grades the target is refused before spend ([STT-B17](../specs/step-level-trials.spec.md)). The verdict carries the scope `step` and an outcome field, `held`, `lowered` or `unknown`, and never says the workflow's outcome improved ([STT-B19 to STT-B22](../specs/step-level-trials.spec.md)). Whole-run trials stay as they are.

## Decision rationale

- C1 holds: the arm changes the producer and refuses a patch to the check, the criterion, the tools or the cases.
- C2 holds: no judge session starts and no judge state is read.
- C3 holds: a case enters a package only as a rewrite that the comparison accepts, and a record holds ids and figures.
- C4 holds: the spec and this record name no workflow, unit or criterion of a package.
- C5 holds: each of the two records gains a pointer line and nothing else.
- C6 holds: the scope and the outcome field are recorded, and "better at the step, outcome effect unknown" is what is printed with no whole-run evidence.
- F1 is met in part: a step trial costs less than a whole run, by an amount no one has measured (A1).
- F2 is given up in part: a step verdict is evidence about the step, and the outcome field and the comparison after a merge carry the rest.
- F3 is met: the step runner, the pairs, the sign test and the cap are reused.
- F4 is met: each case runs `k` times per arm.

## Consequences

- A finding at one step with a deterministic check can reach a verdict inside the cap.
- Two trial arms are built and kept true, and a unit needs 12 reviewed step cases before it can be trialled.
- A patch that changes a check, a criterion or the tools of a step cannot be trialled at the step.
- Every case, authored or harvested, needs a person's review before it counts in any trial.

## Risks

- Attempts under the check alone may not predict attempts in a real run, where a judge's remarks reach the step. Limited by: the scope `step`, the outcome field and the comparison of the first 10 real exits after a merge. Noticed by: `regressed_after_release` on a proposal that was `shown_better` at the step.
- A small or biased step case set gives a verdict that is noise. Limited by: the minimum of reviewed cases, `k` trials per arm and the noise floor an A/A run records. Noticed by: `no_noise_floor` and `noisy_case_set` in the trials of the unit.
- A proposal weakens what grades the step. Limited by: the refusal before spend and the digest in each arm. Noticed by: a trial `not_comparable` with `grader_changed`.
- The cost of a step trial and the value of its cap are guesses. Limited by: the estimate before spend and the cap. Noticed by: trials that end `aborted`.

## Assumptions

- A1: A step trial costs a small share of a whole run. Check: run `improve aa` on a step case set and read the cost of each step trial in its record. If wrong: the cap or the case count has to rise, or the arm is not worth its upkeep.
- A2: Five trials per case and arm and 12 reviewed cases are enough for a verdict under the sign test. Check: read the noise floors of ten A/A runs. If wrong: the numbers change and the structure holds.
- A3: The check's findings alone are a fair stand-in for the feedback a retry gets in a real run. Check: compare the attempts of a step trial with those of the same step in real runs. If wrong: the outcome field and the comparison after a merge carry more weight than the step verdict.

## Revisit when

Live check `L-19` has a result
The engine version moves
