# Trial targets

## Purpose

Which measure a trial takes as its target: which targets wait for a judge that has been graded and accepted, what the refusal of one tells the person who asked, and the target a trial takes when it is given none. A target that counts a judge's verdicts is only as good as that judge, so a trial on it starts once the judge has earned trust; a target that needs no judge is open whatever any judge's grade. People who start a trial and the loop's own trials depend on it.

## Depends on

- `improvement-proposals.spec.md`: the trial record and its target (PRP-B18), a grader proposal's trial (PRP-B5)
- `feedback-and-judge-reliability.spec.md`: the grade `reliable` (FBK-B12) and the verb that prints it (FBK-B13)
- `judge-calibration.spec.md`: the state `accepted` (JCL-B17) and the verb that shows it (JCL-B18)
- `step-level-trials.spec.md`: the step targets and how a trial on one is graded (STT-B9)
- `trial-case-intake-and-review.spec.md`: the minimum of reviewed step cases (TCR-B5)

## Does not own

- What a step target measures and how a trial on one decides: `step-level-trials.spec.md`
- The trial record, its arms, its guards and its decision: `improvement-proposals.spec.md`
- How a judge is graded `reliable`: `feedback-and-judge-reliability.spec.md`
- When a judge is `accepted`: `judge-calibration.spec.md`

## Behaviours

### TGT-B1 A judge-graded target waits for a reliable and accepted judge

WHEN a trial's target is `gate_pass(unit)`, `criterion_met(unit, id)`, `outcome_met`, `first_pass_yield(unit)` of a unit whose gate has a judge, or `first_pass_yield` naming no unit while any gate has a judge, THE engine SHALL refuse the trial before spend with exit 2, writing no trial record and starting no case, unless the judge of the gate the target measures (the outcome gate for `outcome_met`) is graded `reliable` ([FBK-B12](feedback-and-judge-reliability.spec.md)) and is `accepted` ([JCL-B17](judge-calibration.spec.md)).

- GIVEN a unit whose gate has a judge graded `unmeasured` WHEN a trial on `first_pass_yield(unit)` is asked THEN it exits 2, writes no trial record and starts no case
- GIVEN a gate whose judge is graded `reliable` and is not `accepted` WHEN a trial on `gate_pass(unit)` is asked THEN it exits 2, writes no trial record and starts no case
- GIVEN a workflow with a judged gate whose judge is not `accepted` WHEN a trial on `first_pass_yield` with no unit is asked THEN it exits 2, writes no trial record and starts no case
- GIVEN a unit whose gate has no judge WHEN a trial on `first_pass_yield(unit)` is asked THEN the trial starts

### TGT-B2 The refusal of a judge-graded target names the way on

WHEN the engine refuses a trial under TGT-B1 because the judge is not graded `reliable` or is not `accepted` THE engine SHALL name in its message the gate, a condition that fails, the verb that shows that condition with no model call (`labels grades <workflow>` for the grade, `evals bar <workflow>` for the state, [FBK-B13](feedback-and-judge-reliability.spec.md), [JCL-B18](judge-calibration.spec.md)) and `run_cost` as a target that needs no judge.

- GIVEN a unit whose gate has a judge graded `unmeasured` WHEN a trial on `first_pass_yield(unit)` is refused THEN the message names that gate, the grade `unmeasured`, `labels grades <workflow>` and `run_cost`
- GIVEN a gate whose judge is graded `reliable` and is not `accepted` WHEN a trial on `gate_pass(unit)` is refused THEN the message names that gate, that it is not `accepted`, `evals bar <workflow>` and `run_cost`

### TGT-B3 A target that needs no judge is not held for one

WHEN a trial's target is `run_cost`, `label_agreement(gate)` or a step target ([STT-B9](step-level-trials.spec.md)) THE engine SHALL not refuse the trial on the grade or the state of any judge.

- GIVEN a unit whose gate has a judge graded `unmeasured` WHEN a trial on `run_cost` is asked THEN it is not refused for that judge
- GIVEN a proposal of side `grader` and a judge that is not `accepted` WHEN its trial on `label_agreement(gate)` is asked THEN it is not refused for that judge
- GIVEN a unit whose gate has a judge graded `unmeasured` WHEN a trial on `check_first_try(unit)` is asked THEN it is not refused for that judge

### TGT-B4 A trial with no target takes the target of its proposal

WHEN a trial is started with no target THE engine SHALL take as its `target_metric` ([PRP-B18](improvement-proposals.spec.md)) `label_agreement(gate)` for a proposal of side `grader`, the gate being its cluster's unit, `check_first_try(unit)` for another proposal whose cluster names a unit with the minimum of reviewed step cases ([TCR-B5](trial-case-intake-and-review.spec.md)), `first_pass_yield(unit)` for one whose unit's gate has no judge, and `run_cost` for any other.

- GIVEN a proposal of side `producer` whose cluster names a unit with 12 reviewed step cases WHEN a trial is started with no target THEN its `target_metric` is `check_first_try(unit)`
- GIVEN a proposal of side `producer` whose cluster names a unit with 11 reviewed step cases WHEN a trial is started with no target THEN its `target_metric` is `first_pass_yield(unit)` when the unit's gate has no judge and `run_cost` when it has one
- GIVEN a proposal of side `grader` WHEN a trial is started with no target THEN its `target_metric` is `label_agreement(gate)` of its cluster's unit ([PRP-B5](improvement-proposals.spec.md))

## Acceptance criteria

- TGT-AC1 (TGT-B1): Against a fixture package and a scripted stand-in for the runs of the arms that records its calls, `improve trial` on `first_pass_yield(unit)` and on `gate_pass(unit)` for a unit whose gate has a judge graded `unmeasured`, and for one whose judge is graded `reliable` and is not `accepted`, exits 2, writes no trial record and makes no call of the stand-in; the same targets for a judge graded `reliable` and `accepted` call it, and so does `first_pass_yield(unit)` for a unit whose gate has no judge
- TGT-AC2 (TGT-B2): The message of each refusal of TGT-AC1 names the unit's gate, the grade or state that fails, `labels grades <workflow>` for a grade and `evals bar <workflow>` for a state, and `run_cost`
- TGT-AC3 (TGT-B3): Against the fixture of TGT-AC1 with a judge graded `unmeasured`, `improve trial` on `run_cost` calls the stand-in, `improve trial` on `check_first_try(unit)` is not refused for that judge, and the trial of a proposal of side `grader` on `label_agreement(gate)` for a judge that is not `accepted` is not refused for that judge
- TGT-AC4 (TGT-B4): `improve trial` with no target writes `target_metric` `check_first_try(unit)` for a producer proposal whose cluster names a unit with 12 reviewed step cases, otherwise `run_cost` for one whose cluster names a unit whose gate has a judge or names no unit, `first_pass_yield(unit)` for one whose unit's gate has no judge, and `label_agreement(gate)` of the cluster's unit for a proposal of side `grader`
