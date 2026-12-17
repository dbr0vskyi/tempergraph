# Review blocker cases

## Purpose

The cases of the review unit's calibration folder, each with the label a person confirmed, the verdict check that agrees with each label, and the judge of the review unit's judged criterion `ts-rev-examined`, which has no label of a person and is unscored until a person labels cases and scores it, outside a run. The verdict check and the verdict unit's gate are [review verdict](review-verdict.spec.md). Part of the [overview](overview.spec.md).

## Depends on

- `review-verdict.spec.md`: the verdict check and the verdict unit's gate
- `../../../tempergraph/docs/specs/judge-calibration.spec.md`: the gold case set of a gate, a label that names a criterion the gate does not declare, and the state of a judge with no score (JCL-B9, JCL-B17)
- `../../../tempergraph/docs/specs/eval-suites.spec.md`: check cases and the result each expects (EVS-B9)

## Does not own

- The verdict check's decision, the step it names and the statement it makes: `review-verdict.spec.md`
- The findings document, its marks and the check that refuses an incomplete finding: `review-findings.spec.md`
- What the review unit's judge is told and how it grades `ts-rev-examined`: `judge-reading.spec.md`

## Behaviours

### RBV-B7 The calibration cases are held with the labels a person confirmed

WHEN the review unit's calibration folder holds a case THE package SHALL hold the case with each label a person confirmed for it, as the person gave it, and no label that a person did not confirm ([JCL-B9](../../../tempergraph/docs/specs/judge-calibration.spec.md)).

- GIVEN the review unit's calibration folder WHEN it is listed THEN each case holds its fixture and its labels, each label with the `expected` result, the `reason` and the `reviewer` that the person gave
- GIVEN a case that holds a label for `ts-rev-blockers`, a criterion that the verdict unit's gate declares and the review unit's gate does not WHEN the review unit's judge is scored THEN the engine lists the case as invalid for that gate and scores none of its labels, as JCL-B9 says
- GIVEN the review unit's judged criterion `ts-rev-examined` and no case that holds a label of a person for it WHEN the engine reads the judge's state THEN the judge is unscored ([JCL-B17](../../../tempergraph/docs/specs/judge-calibration.spec.md)) and the folder holds no label for the criterion

### RBV-B8 The check agrees with each confirmed label

WHEN a check case of the verdict unit is built from the findings document of a case in the review unit's calibration folder ([EVS-B9](../../../tempergraph/docs/specs/eval-suites.spec.md)) THE verdict check ([RBV-B1 and RBV-B2](review-verdict.spec.md)) SHALL give `ts-rev-blockers` the result that the case's confirmed label states for it: a pass for `MET` and a failure for `UNMET`.

- GIVEN a case labelled `MET` whose section `Findings` says `None` WHEN the verdict check runs THEN `ts-rev-blockers` passes
- GIVEN a case labelled `MET` whose document quotes a finding marked blocking under `Earlier review` and lists none under `Findings` WHEN the verdict check runs THEN `ts-rev-blockers` passes
- GIVEN a case labelled `UNMET` whose section `Findings` lists a finding marked blocking WHEN the verdict check runs THEN `ts-rev-blockers` fails with a finding for it

## Acceptance criteria

- RBV-AC7 (RBV-B7): Each label of each case of the review unit's calibration folder is one that a person confirmed, with the `expected` result, the `reason` and the `reviewer` that the person gave, and no case holds a label for `ts-rev-examined`
- RBV-AC8 (RBV-B8): A check case built from the findings document of each case of the review unit's calibration folder gives `ts-rev-blockers` a pass when the case's label is `MET`, each case whose document quotes blocking marks only under `Earlier review` included, and a failure with a finding for a blocking finding when the label is `UNMET`
