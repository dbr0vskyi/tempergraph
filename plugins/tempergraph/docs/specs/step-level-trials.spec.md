# Step-level trials

## Purpose

A proposal that changes one step whose gate has a deterministic check can be trialled by running that step and its check alone, on step cases, for the current version and the proposal's version, instead of by whole workflow runs ([PRP-B18](improvement-proposals.spec.md)). A **step trial** is one run of the step on one case ([EVS-B30](eval-step-cases.spec.md)); a **trial on a step target** is the comparison whose two arms run step trials. This spec owns that trial: how often each case runs and in what order, what makes a pair, what the check alone grades and the guards around it, the estimate and the cap, the refusal of a proposal that changes what grades it, what a win at one step does and does not show, and what the record and the texts hold. It runs beside the whole-run trial and replaces none of it ([ADR `step-level-trials-run-beside-whole-run-trials-with-a-stated-strength`](../adr/step-level-trials-run-beside-whole-run-trials-with-a-stated-strength.adr.md)). Parameters without data behind them are recorded with that provenance ([IMD](improvement-data.spec.md)). People who start trials and the loop depend on it.

## Depends on

- `eval-step-cases.spec.md`: the step trial and the statuses of one that reaches no verdict (EVS-B30, EVS-B31)
- `filed-finding-recurrence.spec.md`: the fix record and the recurrence reading (FFR-B1, FFR-B11, FFR-B12)
- `improvement-proposals.spec.md`: the trial record and its arms (PRP-B18), the decision rule (PRP-B19), the cap (PRP-B7), the A/A run (PRP-B21), showing a record (PRP-B22), the pull request and the result comment (PRP-B8, PRP-B25), the comparison after a merge (PRP-B9)
- `observability-and-cost.spec.md`: every session is logged and costed
- `trial-case-intake-and-review.spec.md`: a case counts only when reviewed, and the minimum of reviewed cases (TCR-B3, TCR-B5)
- `trial-comparability.spec.md`: a trial whose arms were graded by different graders is not comparable (TCO-B4) and opens no pull request (TCO-B2)

## Does not own

- The step case, its reading and the step trial itself: `eval-step-cases.spec.md`
- How a case is reviewed, drafted from a thread and added to a package: `trial-case-intake-and-review.spec.md`
- The decision rule, the cap, the trial record's other members and the pull request: `improvement-proposals.spec.md`
- Which targets wait for a judge and the target a trial takes when given none: `trial-targets.spec.md`
- The noise run, the cases that count, the refusals before spend that rest on them and the strength of a verdict: `step-trial-evidence.spec.md`

## Behaviours

### STT-B1 A trial on a step target runs step trials

WHEN `improve trial` is given a step target (STT-B10 or STT-B11) THE engine SHALL run each arm as step trials ([EVS-B30](eval-step-cases.spec.md)) of the target's unit on its reviewed step cases ([TCR-B3](trial-case-intake-and-review.spec.md)), arm A on the package as it is and arm B on the package with the proposal's patch applied, and start no child run of a whole workflow.

- GIVEN a unit with 12 reviewed step cases and a proposal that changes its prompt WHEN a trial on `check_first_try(unit)` runs THEN the step trials of arm B use the changed prompt, those of arm A the current one, and no whole workflow run starts
- GIVEN a step trial that changes files in its repository WHEN the next step trial of the same case starts THEN it starts from the case's workspace as the case holds it

### STT-B2 The two arms differ only by the patch

WHEN the two arms of a trial on a step target run THE engine SHALL give both the same executor, model alias, effort and tool grants, except what the proposal's patch changes.

- GIVEN a patch that changes only a step's prompt WHEN both arms run THEN both use the same executor, model alias, effort and tool grants
- GIVEN a patch that changes the step's model alias WHEN both arms run THEN the aliases differ and the executor, effort and tool grants are the same

### STT-B3 Each case runs k step trials of each arm, in turn

WHEN a trial on a step target runs a case THE engine SHALL run `k` step trials of each arm (`trial.step_k`, 5 by default), whatever the case's `trials` field holds, one of arm A and then one of arm B in turn.

- GIVEN `k` 5 WHEN a case runs THEN ten step trials run in the order A, B, A, B, A, B, A, B, A, B
- GIVEN `k` 3 WHEN a case runs THEN six step trials run, three of each arm
- GIVEN a case whose `trials` is 3 and `k` 5 WHEN a trial on a step target runs it THEN ten step trials run

### STT-B4 A step trial with no verdict counts against its arm

WHEN a step trial of a trial on a step target ends `paused`, `invalid` or `infra_failed` ([EVS-B31](eval-step-cases.spec.md)) THE engine SHALL list it in the trial's record as ungraded, count it as no first-attempt pass and as one more than the most attempts the step's retry budget allows, and count it in no criterion's pass share and no cost.

- GIVEN five step trials of an arm on a case, one `paused` and two whose check passes at the first attempt WHEN `check_first_try(unit)` is valued THEN the arm's value for the case is 2 of 5
- GIVEN a step trial that spends the step's retry budget with its check failing WHEN valued THEN it is graded, and its check did not pass at the first attempt

### STT-B5 A case's pair

WHEN a trial on a step target pairs a case THE engine SHALL score the pair from the target's value of each arm over all that arm's step trials of the case, ungraded ones counted as STT-B4 states, a `win` when arm B's value is better, a `loss` when worse and a `tie` when equal.

- GIVEN `check_first_try(unit)` 0.8 for arm B and 0.6 for arm A on a case WHEN it is paired THEN the pair is a `win`
- GIVEN `check_attempts(unit)` 1.4 for arm B and 1.8 for arm A on a case WHEN it is paired THEN the pair is a `win`
- GIVEN a case whose five step trials of arm B are all `paused` and of which three of arm A pass the check at the first attempt WHEN it is paired THEN the pair is a `loss`

### STT-B6 The decision follows the rule of the whole-run trial

WHEN a trial on a step target decides THE engine SHALL count its out-of-sample non-tied pairs and decide as [PRP-B19](improvement-proposals.spec.md) does: `shown_better` or `regressed` by the sign test at `trial.alpha`, `not_shown` with the reason `too_few_pairs` under `trial.min_pairs` (8) such pairs, the guards of STT-B13, STT-B27 and STT-B28, and in-sample pairs ([PRP-B17](improvement-proposals.spec.md)) reported and uncounted.

- GIVEN 9 wins, 1 loss and 4 ties out of sample and every guard held WHEN decided THEN `shown_better`
- GIVEN 7 wins and no loss out of sample WHEN decided THEN `not_shown` with `too_few_pairs`
- GIVEN 5 wins out of sample and 6 wins in-sample WHEN decided THEN the sign test counts the 5 and the 6 are reported apart

### STT-B9 A step target is graded by the check alone

WHEN a trial's target is `check_first_try(unit)` or `check_attempts(unit)` THE engine SHALL grade each step trial by the unit's check alone, start no judge session for it and read the state of no judge.

- GIVEN a unit whose gate has a judge that is not `accepted` WHEN a trial on `check_first_try(unit)` is asked THEN it is not refused for that judge and no judge session starts
- GIVEN a step trial whose check fails WHEN the step retries THEN it is given the check's findings and no judge's remarks

### STT-B10 check_first_try

WHEN a trial's target is `check_first_try(unit)` THE engine SHALL take as an arm's value for a case the share of its step trials, ungraded ones included, in which the unit's check passes at the first attempt and every `expect` assertion of the case holds, higher being better.

- GIVEN five step trials of which three pass the check at attempt 1 with every `expect` assertion holding WHEN valued THEN the value is 0.6
- GIVEN a step trial whose check passes at attempt 1 and in which an `expect` assertion fails WHEN valued THEN it is not a pass at the first attempt
- GIVEN a step trial whose check passes at attempt 2 WHEN valued THEN it is not a pass at the first attempt

### STT-B11 check_attempts

WHEN a trial's target is `check_attempts(unit)` THE engine SHALL take as an arm's value for a case the mean over its step trials, ungraded ones included, of the attempt at which the step trial passes ([EVS-B30](eval-step-cases.spec.md)), a step trial that does not pass counting as one more than the most attempts the step's retry budget allows, lower being better.

- GIVEN a retry budget that allows 3 attempts and step trials whose check passes at attempt 1, at attempt 2 and never WHEN valued THEN the value is (1 + 2 + 4) / 3
- GIVEN a retry budget that allows 3 attempts and a `paused` step trial WHEN valued THEN it counts as 4 attempts
- GIVEN a step trial whose check passes at attempt 1 and in which an `expect` assertion fails WHEN valued THEN it counts as one more than the most attempts the budget allows

### STT-B12 Cost is a guard and never a step target

WHEN `improve trial` is given `step_cost(unit)` as its target THE engine SHALL refuse it before spend with exit 2, writing no trial record and starting no step trial, the cost of a step being read only by the guard of STT-B13.

- GIVEN a trial asked on `step_cost(unit)` WHEN it is started THEN it exits 2, writes no trial record and starts no step trial
- GIVEN a trial on `check_first_try(unit)` whose pairs tie and whose arm B costs 30 % less than arm A WHEN decided THEN it is `not_shown`

### STT-B13 The cost guard decides regressed

WHEN a trial on a step target decides THE engine SHALL fail the cost guard, and decide `regressed`, when the mean cost of a graded step trial of arm B is above that of arm A by more than `trial.guard_cost` (15 %), the cost of a step trial holding the sessions of all its attempts.

- GIVEN arm B's mean step cost 20 % above arm A's WHEN decided THEN the cost guard fails and the decision is `regressed`
- GIVEN arm B's mean step cost 10 % above arm A's WHEN decided THEN the cost guard holds

### STT-B27 The check guard compares pass shares

WHEN a trial on a step target decides THE engine SHALL read the check guard of a criterion of the unit's check only when each arm has at least `trial.step_guard_min_trials` (11) graded step trials for it, one failure being under the margin from 11 trials on, and fail it, and decide `regressed`, when the criterion passes in a share of arm B's graded step trials lower than its share in arm A's by more than `trial.step_guard_check` (0.10); with fewer graded step trials it SHALL not read the guard and list the criterion in the record as `guard_unread`.

- GIVEN a criterion that passes in 57 of 60 graded step trials of arm A (0.95) and in 48 of 60 of arm B (0.80) WHEN decided THEN the check guard fails and the decision is `regressed`
- GIVEN a criterion that passes in 54 of 60 graded step trials of arm A (0.90) and in 48 of 60 of arm B (0.80) WHEN decided THEN the check guard holds
- GIVEN a criterion that passes in all 60 graded step trials of arm A and fails once in arm B WHEN decided THEN the check guard holds
- GIVEN a criterion that passes in all 5 graded step trials of arm A and fails once in the 5 of arm B WHEN decided THEN the guard is not read, the record lists the criterion as `guard_unread` and the decision is not `regressed` on this guard

### STT-B28 The attempts guard has a margin

WHEN a trial on a step target decides THE engine SHALL fail the attempts guard, and decide `regressed`, when the mean attempts of a graded step trial of arm B, valued as STT-B11 values them, are above arm A's by more than `trial.step_guard_attempts` (15 %).

- GIVEN a mean of 1.40 attempts in arm A and 1.70 in arm B over 60 graded step trials each WHEN decided THEN the attempts guard fails, 21 % above, and the decision is `regressed`
- GIVEN a mean of 1.40 attempts in arm A and 1.50 in arm B WHEN decided THEN the attempts guard holds, 7 % above

### STT-B14 The cost is estimated before spend

WHEN `improve trial` is given a step target THE engine SHALL estimate its spend before it spends, as the cost of a step trial in the A/A step record it reads times the cases, `k` and two arms, and refuse it with exit 2, writing no trial record and starting no step trial, when the estimate is above the step trial cap (`trial.step_cap_usd`, or a lower `--cap`).

- GIVEN a cap of 10 and an A/A record of 12 cases, `k` 5 and 0.02 per step trial WHEN a trial is asked THEN the estimate is 2.40 and the trial starts
- GIVEN the same record with 0.10 per step trial WHEN a trial is asked THEN the estimate is 12, the verb exits 2, no trial record is written and no step trial starts

### STT-B15 The cap ends a trial as aborted

WHEN the spend of a trial on a step target reaches its cap THE engine SHALL start no further step trial, let a running one finish and decide `aborted`, keeping and listing its pairs so far and never deciding `shown_better` or `regressed`.

- GIVEN a cap reached after the fourth of 12 cases WHEN the next step trial is due THEN none starts, the decision is `aborted` and the record lists the pairs of the cases that finished
- GIVEN pairs that would decide `shown_better` and a cap reached before the last case WHEN the trial ends THEN its decision is `aborted`

### STT-B16 Spend is logged and joins no run's cost

WHEN a step trial of a trial on a step target runs THE engine SHALL log and cost each of its sessions like any run's ([OBS](observability-and-cost.spec.md)), join its spend to no workflow run's cost line and count it in the trial spend that the monthly cap reads ([PRP-B7](improvement-proposals.spec.md)).

- GIVEN a trial on a step target that spends 3.20 WHEN it ends THEN each session is logged with its cost, no workflow run's cost line holds the 3.20 and the month's trial spend has risen by 3.20
- GIVEN the monthly cap reached WHEN a trial on a step target is asked THEN it exits 2 and spends nothing

### STT-B17 A patch to what grades the target is refused

WHEN `improve trial` is given a step target and the proposal's patch edits the unit's check, the text, severity or verifier of the target's criterion, the step's declared tools or the case set THE engine SHALL refuse it before spend with exit 2, whatever the patch's author, naming each part changed by one word of `check_source`, `check_reference`, `criterion_text`, `criterion_severity`, `criterion_verifier`, `tools` and `case_set`, and printing no text.

- GIVEN a person's patch that edits a check's code and a step's prompt WHEN a trial on a step target is asked THEN it exits 2 naming `check_source`, spends nothing and prints no line of the patch
- GIVEN a patch that edits a file the unit's check compares with and the severity of the target criterion WHEN a trial on a step target is asked THEN it exits 2 naming `check_reference` and `criterion_severity`
- GIVEN a patch that edits only the step's prompt WHEN a trial on a step target is asked THEN it is not refused for these parts

### STT-B18 A digest of what grades the target is recorded in each arm

WHEN a trial on a step target ends THE engine SHALL record in it, for each arm, one digest of what decides the target (the unit's check, the target criterion's text, severity and verifier, the step's declared tools and the case set), whatever the patch's author.

- GIVEN a patch that edits only the step's prompt WHEN the trial ends THEN both arms record the same digest
- GIVEN two arms whose digests differ WHEN the trial ends THEN the record holds both digests and its decision is `not_comparable` with `grader_changed` ([TCO-B4](trial-comparability.spec.md))

### STT-B19 A step-level result carries the scope step

WHEN a trial on a step target is recorded THE engine SHALL write `scope` `step` in its record, a trial on any other target writing no `scope`.

- GIVEN a trial on `check_attempts(unit)` WHEN it is recorded THEN its record holds `scope` `step`
- GIVEN a trial on `run_cost` WHEN it is recorded THEN its record holds no `scope`

### STT-B20 Whole-run evidence sets the outcome

WHEN a trial on a step target is recorded THE engine SHALL write `outcome` as `unknown`, except that a trial that would end `shown_better` takes it from the latest whole-run trial of the same proposal: `held` when that trial ended `shown_better` or `not_shown` with at least `trial.min_pairs` out-of-sample non-tied pairs and its guards held, and `lowered` with the decision `regressed` when it ended `regressed`, by the sign test or by a guard.

- GIVEN a trial that would end `shown_better` and a whole-run trial of its proposal that ended `not_shown` with 9 out-of-sample non-tied pairs and its guards held WHEN it is recorded THEN it is `shown_better` with `outcome` `held`
- GIVEN the same trial and a whole-run trial with 5 out-of-sample non-tied pairs and its guards held WHEN it is recorded THEN `outcome` is `unknown`
- GIVEN the same trial and a whole-run trial that ended `regressed` because a guard failed WHEN it is recorded THEN it is `regressed` with `outcome` `lowered`
- GIVEN the same trial and a whole-run trial that ended `regressed` by the sign test with its guards held WHEN it is recorded THEN it is `regressed` with `outcome` `lowered`

### STT-B21 An unknown outcome is printed in words

WHEN a trial on a step target ends `shown_better` with `outcome` `unknown` THE engine SHALL print its result as "better at the step, outcome effect unknown".

- GIVEN a `shown_better` trial with no whole-run trial of its proposal WHEN `improve trial` ends THEN its output holds the words "better at the step, outcome effect unknown"
- GIVEN a `shown_better` trial with `outcome` `held` WHEN `improve trial` ends THEN its output does not hold those words

### STT-B22 The outcome is never said to have improved

WHEN the engine or the loop words the result of a trial on a step target, in a verb's output, a draft pull request or a comment, THE engine SHALL never say that the workflow's outcome improved, whatever the decision.

- GIVEN a `shown_better` trial with `outcome` `held` WHEN its output, its pull request text and its comment are written THEN none says that the outcome improved
- GIVEN the loop at autonomy `trial` whose proposal ends `shown_better` at a step WHEN the loop records and reports it THEN no record or text says that the workflow's outcome improved

### STT-B23 The record of a trial on a step target

WHEN a trial on a step target ends THE engine SHALL write its record with `scope`, `target_metric`, `k`, `pairs[]`, the ungraded step trials by case and arm, each arm's share of them, `noise_floor`, `spend` and `outcome`, besides the members of [PRP-B18](improvement-proposals.spec.md).

- GIVEN a trial on `check_first_try(unit)` that ended WHEN `improve show <trial>` runs ([PRP-B22](improvement-proposals.spec.md)) THEN it prints `scope` `step`, the target, `k`, the pairs, the ungraded step trials and each arm's share of them, the noise floor, the spend and the outcome, and writes nothing

### STT-B24 The pull request and the comment carry the scope and the outcome

WHEN the draft pull request of a proposal trialled on a step target is written ([PRP-B8](improvement-proposals.spec.md)) and when its result comment is posted ([PRP-B25](improvement-proposals.spec.md)) THE engine SHALL put in each the line `Scope: step. Outcome effect: unknown.` with `held` or `lowered` where the outcome is that, and, where it is `unknown`, the words of STT-B21.

- GIVEN a trial on a step target that ended `shown_better` with `outcome` `unknown` WHEN a person's `improve open` opens its draft pull request THEN the body holds `Scope: step. Outcome effect: unknown.` and the words "better at the step, outcome effect unknown"
- GIVEN a trial on a step target that ended `not_shown` WHEN its result comment is posted THEN it holds `Scope: step. Outcome effect: unknown.`

### STT-B25 A trial that is not comparable or was aborted opens no pull request

WHEN a trial on a step target ends `not_comparable` or `aborted` THE engine SHALL open no draft pull request for its proposal, the loop opening none and `improve open` refusing it with exit 2 ([TCO-B2](trial-comparability.spec.md), [PRP-B8](improvement-proposals.spec.md)).

- GIVEN a trial on a step target that ended `aborted` WHEN the loop at autonomy `trial` ends its step and `improve open` runs for the proposal THEN no pull request is opened and `improve open` exits 2
- GIVEN a trial that ended `not_comparable` with `grader_changed` WHEN `improve open` runs THEN it exits 2

### STT-B29 The loop opens no pull request for a step win of unknown outcome

WHEN the loop at autonomy `trial` ends a trial on a step target `shown_better` with `outcome` `unknown` THE engine SHALL open no draft pull request for its proposal, keep the proposal `shown_better` with the words of STT-B21 and leave `improve open` to a person ([PRP-B8](improvement-proposals.spec.md)).

- GIVEN the loop at autonomy `trial` and a trial that ends `shown_better` with `outcome` `unknown` WHEN the loop ends its step THEN no pull request is opened and the proposal is `shown_better` with the words "better at the step, outcome effect unknown"
- GIVEN that proposal WHEN a person runs `improve open` THEN the draft pull request opens as STT-B24 states
- GIVEN a trial that ends `shown_better` with `outcome` `held` WHEN the loop ends its step THEN the draft pull request opens as PRP-B8 states

### STT-B30 A proposal that waits for a person is listed

WHEN a proposal waits for a person's `improve open` under STT-B29 THE engine SHALL list it in `improve backlog` with its cluster, its decision and the words of STT-B21, and list it no more once its draft pull request is open.

- GIVEN a proposal that the loop left `shown_better` with `outcome` `unknown` WHEN `improve backlog` runs THEN it lists the proposal with its cluster, `shown_better` and "better at the step, outcome effect unknown"
- GIVEN that proposal after a person's `improve open` opened its draft pull request WHEN `improve backlog` runs THEN it does not list it as waiting

### STT-B26 A merge is followed as for any proposal

WHEN a proposal whose trial was on a step target is merged THE engine SHALL leave `improve fix` ([FFR-B1](filed-finding-recurrence.spec.md)), the recurrence reading ([FFR-B11, FFR-B12](filed-finding-recurrence.spec.md)) and the comparison of the first 10 real final exits ([PRP-B9](improvement-proposals.spec.md)) as they are for any proposal, none reading the trial's scope, outcome or decision.

- GIVEN two merged proposals, one trialled on a step target and one on `run_cost`, with the same recorded fix and the same runs WHEN `improve filed` runs THEN it gives the same state and the same runs-since figure for both
- GIVEN a merged proposal trialled on a step target WHEN its 10th real final exit after the merge is recorded THEN `regressed_after_release` or `held_after_release` is recorded as for any proposal

## Acceptance criteria

- STT-AC1 (STT-B1, STT-B2, STT-B3): Against a fixture package whose unit holds 12 reviewed step cases and a stand-in executor that records its calls, `improve trial` on a step target starts step trials of that unit only, `k` of each arm in turn per case whatever the cases' `trials` fields hold, gives both arms the same executor, model alias, effort and tool grants but for the patch, and starts no whole workflow run
- STT-AC2 (STT-B4, STT-B5): Over fixture step trials, a step trial that is `paused`, `invalid` or `infra_failed` is listed as ungraded, counts as no first-attempt pass and as budget-plus-one attempts and is in no criterion's pass share and no cost, one that spends its retry budget is graded, and a case's pair is a win, a loss or a tie by the target's value over all of an arm's step trials of the case, so that an arm whose step trials all pause loses the case
- STT-AC3 (STT-B6): Against fixture pairs, 9 wins and 1 loss out of sample with every guard held are `shown_better`, 7 non-tied pairs are `not_shown` with `too_few_pairs`, and in-sample pairs are reported and counted in no decision
- STT-AC4 (STT-B9, STT-B10, STT-B11, STT-B12): Over fixture step trials each of the two targets takes the value its behaviour states, a failing `expect` assertion makes a first-attempt pass a non-pass, no judge session starts, no judge's state is read, a judge in any state refuses none of them, and a trial asked on `step_cost(unit)` exits 2 before spend
- STT-AC5 (STT-B13, STT-B27, STT-B28): Over fixture step trials, a mean step cost 20 % above arm A's, a criterion that passes in 48 of 60 graded step trials of arm B and in 57 of 60 of arm A, and a mean of 1.70 attempts against 1.40 each decide `regressed`, and a cost 10 % above, a criterion that passes in all 60 of arm A and in 59 of arm B, and a mean of 1.50 attempts against 1.40 decide none, and a criterion with fewer than 11 graded step trials in an arm is not read and is listed `guard_unread`
- STT-AC6 (STT-B14, STT-B15, STT-B16): Against a fixture A/A record and a stand-in executor, an estimate above the cap exits 2 with no trial record and no call of the stand-in, a trial that reaches its cap ends `aborted` with the pairs so far listed, and the spend of each session is logged, in no workflow run's cost line and in the month's trial spend
- STT-AC7 (STT-B17, STT-B18): `improve trial` on a step target for a patch that edits a check, a criterion's text, severity or verifier, the declared tools or the case set exits 2 before spend naming each part by a word of the closed list and printing no text, whoever its author, and the record of a trial holds one digest of what decides the target for each arm
- STT-AC8 (STT-B19, STT-B20, STT-B21, STT-B22): A trial on a step target records `scope` `step` and an `outcome` as STT-B20 states, `held` only after a whole-run trial that ended `shown_better` or `not_shown` with at least 8 out-of-sample non-tied pairs and held guards, `lowered` with `regressed` after one that ended `regressed` by the sign test or a guard, prints "better at the step, outcome effect unknown" for a `shown_better` with `outcome` `unknown`, and no output, pull request text or comment says that the outcome improved
- STT-AC9 (STT-B23, STT-B24, STT-B25): Against a fake code host, `improve show` of a trial on a step target prints the members of STT-B23, the pull request body that `improve open` writes and the result comment hold the scope and outcome line, and a trial that ends `aborted` or `not_comparable` leaves no pull request from the loop and exits 2 from `improve open`
- STT-AC11 (STT-B29, STT-B30): Against a fake code host, the loop at autonomy `trial` ends a fixture trial on a step target `shown_better` with `outcome` `unknown` with no pull request opened and the proposal `shown_better` with the words of STT-B21, `improve backlog` lists it as waiting, `improve open` then opens its draft pull request and the proposal is not listed as waiting, and a trial with `outcome` `held` opens its pull request from the loop
- STT-AC10 (STT-B26): Over two fixture merged proposals, one trialled on a step target and one on `run_cost`, with the same fixes and runs, `improve filed` and the comparison after release give the same figures for both

## Open questions

- Does the number of attempts under the check alone predict the attempts of a real run, in which a judge's remarks reach the step? Until answered: a result of a trial on a step target is evidence about that step only (STT-B19, STT-B22). Owner: owner.
- What does a step trial cost, and what should `trial.step_cap_usd` be? Until answered: the estimate comes from the A/A step record (STT-B14) and the A/A cap `trial.step_aa_cap_usd` takes the value of `trial.step_cap_usd`. Owner: owner.
- How many reviewed cases are enough for a mapped step, whose cases are items? Until answered: the minimum of TCR-B5 holds for a mapped step as for any step, with the chance of STE-B7. Owner: owner.
- Where does whole-run evidence come from while a workflow has no whole-run case? Until answered: `outcome` is `unknown` (STT-B20). Owner: owner.
