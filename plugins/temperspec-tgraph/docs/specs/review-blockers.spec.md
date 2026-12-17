# Review verdict on blocking findings

## Purpose

Who decides, once the review's reader has written its findings, whether a blocking finding remains. The review is two units. The *review unit* is the step whose reader writes the findings document: its gate checks the document's form and the reader's session, and its judge grades one criterion about what the document records of the reader's examination ([review findings](review-findings.spec.md), [judge reading](judge-reading.spec.md)). The *verdict unit* is a script unit that runs directly after it and holds a gate with no judge. Its check, the *verdict check*, decides from the findings document alone: it fails the criterion `ts-rev-blockers` and names each blocking finding when the reader marked one, passes it when the reader marked none, fails it for a document that cannot be read or is ill-formed, names the step the run goes back to and states the fact of a finding marked `cannot be met`. No judge session decides whether a blocking finding remains. The cases of the review unit's calibration folder hold the label a person confirmed for each, the verdict check agrees with each label, and the judge of the review unit's own judged criterion has no label of a person and is unscored until a person labels cases and scores it, outside a run. Where the run goes after the review, a trip back once, a pause or the outcome gate, is [independent review](independent-review.spec.md). The owner who reads a run's pull request and the maintainers of the workflow depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `independent-review.spec.md`: where the run goes after the review (IRV-B9 to IRV-B14, IRV-B27, IRV-B28)
- `review-findings.spec.md`: the findings document, its marks, its form check and its section `Findings` (RVF-B2 to RVF-B5, RVF-B8)
- `../../../tempergraph/docs/specs/check-chosen-back-target.spec.md`: a gate with no judge goes back to the step its check names (CBT-B1)
- `../../../tempergraph/docs/specs/criterion-cannot-be-met.spec.md`: a check's statement pauses the run and starts no judge session of its own (CNM-B9, CNM-B10)
- `../../../tempergraph/docs/specs/gate-and-human.spec.md`: a line back is declared on a gate with no judge (HUM-B18)
- `../../../tempergraph/docs/specs/judge-calibration.spec.md`: the gold case set of a gate, a label that names a criterion the gate does not declare, and the state of a judge with no score (JCL-B9, JCL-B17)
- `../../../tempergraph/docs/specs/eval-suites.spec.md`: check cases and the result each expects (EVS-B9)

## Does not own

- Where the run goes after the review, the reason the step it goes back to is given and the pause for a block that repeats: `independent-review.spec.md`
- The findings document, its marks and the check that refuses an incomplete finding: `review-findings.spec.md`
- What the review unit's judge is told and how it grades `ts-rev-examined`: `judge-reading.spec.md`
- That a statement pauses the run and what the pause shows: `../../../tempergraph/docs/specs/criterion-cannot-be-met.spec.md`

## Behaviours

### RBV-B1 A blocking finding fails the criterion

WHEN the findings document passes the form check ([RVF-B3 to RVF-B5](review-findings.spec.md)) and lists a finding marked blocking THE verdict unit SHALL fail the criterion `ts-rev-blockers` with one failing finding of the verdict check for each blocking finding of the document, holding its number, file, line and text, in the order of the document, and with none for a finding that is not blocking.

- GIVEN a document whose findings 1 and 3 are marked blocking and whose finding 2 is not WHEN the verdict check runs THEN `ts-rev-blockers` fails with two failing findings, the first holding number 1 and the second number 3, each with its file, line and text, and none holds number 2
- GIVEN a document of four findings of which only the last is marked blocking WHEN the verdict check runs THEN `ts-rev-blockers` fails with one failing finding, which holds number 4

### RBV-B2 No blocking finding passes the criterion

WHEN the findings document passes the form check and lists no finding marked blocking, a section `Findings` that holds the single word `None` included, THE verdict unit SHALL pass the criterion `ts-rev-blockers`, whatever the document lists as not blocking or as `cannot be met`.

- GIVEN a document whose section `Findings` holds the single word `None` WHEN the verdict check runs THEN `ts-rev-blockers` passes
- GIVEN a document whose findings are all marked not blocking WHEN the verdict check runs THEN `ts-rev-blockers` passes
- GIVEN a document whose one finding is marked `cannot be met` WHEN the verdict check runs THEN `ts-rev-blockers` passes

### RBV-B3 A document that cannot be read fails the criterion

WHEN the findings document cannot be read, or does not pass the form check ([RVF-B3 and RVF-B4](review-findings.spec.md)), THE verdict unit SHALL fail the criterion `ts-rev-blockers`.

- GIVEN no findings document at its path WHEN the verdict check runs THEN `ts-rev-blockers` fails
- GIVEN an empty findings document, or one whose section `Findings` is empty WHEN the verdict check runs THEN `ts-rev-blockers` fails
- GIVEN a section `Findings` that holds a sentence and neither a numbered finding nor the single word `None` WHEN the verdict check runs THEN `ts-rev-blockers` fails

### RBV-B4 No judge session decides whether a blocking finding remains

WHEN a review ends THE verdict unit SHALL decide, with no judge session, whether a blocking finding remains, whatever grades a judge gives the criteria of the review unit.

- GIVEN a review with a blocking finding and a judge that grades every criterion of the review unit MET WHEN the review ends THEN the run goes back as [IRV-B9, IRV-B10 and IRV-B27](independent-review.spec.md) say
- GIVEN a review whose section `Findings` says `None` and a judge that grades every criterion of the review unit MET WHEN the review ends THEN the outcome gate runs next
- GIVEN a review that ends WHEN the verdict unit runs THEN no judge session starts for it

### RBV-B5 The check names the step the run goes back to

WHEN the verdict check fails `ts-rev-blockers` for blocking findings THE verdict unit SHALL name in its result the step the run goes back to, the code step or the plan step, as [IRV-B9, IRV-B10, IRV-B12 and IRV-B27](independent-review.spec.md) give it ([CBT-B1](../../../tempergraph/docs/specs/check-chosen-back-target.spec.md)).

- GIVEN a run outside the quick lane and a blocking finding on a file the change does not touch WHEN the verdict check runs THEN its result names the plan step
- GIVEN blocking findings that each name a file the change touches WHEN the verdict check runs THEN its result names the code step
- GIVEN a review that follows a trip back to the code step and a blocking finding on a file the change does not touch WHEN the verdict check runs THEN its result names the code step

### JRD-B15 The check states the reader's fact

WHEN the findings document lists a finding marked `cannot be met` THE verdict unit SHALL state in its result, under the criterion `ts-rev-blockers`, the fact of each such finding as the reader wrote it, whatever else the document lists ([CNM-B9 and CNM-B10](../../../tempergraph/docs/specs/criterion-cannot-be-met.spec.md)).

- GIVEN a document whose only finding is marked `cannot be met` WHEN the verdict check runs THEN its result states that finding's fact under `ts-rev-blockers` and `ts-rev-blockers` passes
- GIVEN a document with a finding marked `cannot be met` and a finding marked blocking WHEN the verdict check runs THEN its result states the first finding's fact, `ts-rev-blockers` fails with a finding for the blocking finding and the result names the step that RBV-B5 gives
- GIVEN a document that lists no finding marked `cannot be met` WHEN the verdict check runs THEN its result states nothing

### RBV-B6 The verdict unit holds a gate with no judge

WHEN the workflow is loaded THE verdict unit SHALL run directly after the review unit and hold a gate with no judge that lists the plan step and the code step as its back targets ([HUM-B18](../../../tempergraph/docs/specs/gate-and-human.spec.md)).

- GIVEN the loaded workflow WHEN the unit that follows the review unit is read THEN it is the verdict unit, a script unit that starts no model session, and its gate holds no judge and lists the plan step and the code step as its back targets
- GIVEN the loaded workflow WHEN the criteria of the verdict unit's gate are read THEN its one criterion is `ts-rev-blockers` and the verdict check verifies it

### RBV-B7 The calibration cases are held with the labels a person confirmed

WHEN the review unit's calibration folder holds a case THE package SHALL hold the case with each label a person confirmed for it, as the person gave it, and no label that a person did not confirm ([JCL-B9](../../../tempergraph/docs/specs/judge-calibration.spec.md)).

- GIVEN the review unit's calibration folder WHEN it is listed THEN each case holds its fixture and its labels, each label with the `expected` result, the `reason` and the `reviewer` that the person gave
- GIVEN a case that holds a label for `ts-rev-blockers`, a criterion that the verdict unit's gate declares and the review unit's gate does not WHEN the review unit's judge is scored THEN the engine lists the case as invalid for that gate and scores none of its labels, as JCL-B9 says
- GIVEN the review unit's judged criterion `ts-rev-examined` and no case that holds a label of a person for it WHEN the engine reads the judge's state THEN the judge is unscored ([JCL-B17](../../../tempergraph/docs/specs/judge-calibration.spec.md)) and the folder holds no label for the criterion

### RBV-B8 The check agrees with each confirmed label

WHEN a check case of the verdict unit is built from the findings document of a case in the review unit's calibration folder ([EVS-B9](../../../tempergraph/docs/specs/eval-suites.spec.md)) THE verdict check SHALL give `ts-rev-blockers` the result that the case's confirmed label states for it: a pass for `MET` and a failure for `UNMET`.

- GIVEN a case labelled `MET` whose section `Findings` says `None` WHEN the verdict check runs THEN `ts-rev-blockers` passes
- GIVEN a case labelled `MET` whose document quotes a finding marked blocking under `Earlier review` and lists none under `Findings` WHEN the verdict check runs THEN `ts-rev-blockers` passes
- GIVEN a case labelled `UNMET` whose section `Findings` lists a finding marked blocking WHEN the verdict check runs THEN `ts-rev-blockers` fails with a finding for it

### RBV-B9 A document that cannot be read is refused before the verdict unit runs

WHEN the findings document cannot be read, or does not pass the form check ([RVF-B3 and RVF-B4](review-findings.spec.md)), THE workflow SHALL retry the reader and not run the verdict unit for that attempt.

- GIVEN a reader whose attempt leaves no findings document WHEN the attempt ends THEN the reader is retried, no judge session starts for the review unit and the verdict unit does not run
- GIVEN a reader whose document has no section `Findings` WHEN the attempt ends THEN the reader is retried and the verdict unit does not run
- GIVEN a reader whose document passes the form check and a judge that grades `ts-rev-examined` MET WHEN the attempt ends THEN the verdict unit runs next

### RBV-B10 The review unit's gate holds nothing about blocking findings

WHEN the workflow is loaded THE review unit's gate SHALL declare nothing that decides whether a blocking finding remains or where the run goes back to.

- GIVEN the loaded workflow WHEN the criteria of the review unit's gate are read THEN `ts-rev-form`, `ts-rev-session` and `ts-rev-commit` are verified by its check, `ts-rev-examined` is the one a judge verifies and none is `ts-rev-blockers`
- GIVEN the loaded workflow WHEN the review unit's gate is read THEN it lists no back target

## Acceptance criteria

- RBV-AC1 (RBV-B1, RBV-B2): A fixture check of the verdict unit over a findings document whose findings 1 and 3 are marked blocking and whose finding 2 is not fails `ts-rev-blockers` with findings that hold numbers 1 and 3 with their files, lines and texts, in that order, and none for 2, and passes it for a document whose findings are all marked not blocking, for one whose section `Findings` says `None` and for one whose only finding is marked `cannot be met`
- RBV-AC2 (RBV-B3): A fixture check of the verdict unit over a missing findings document, an empty one, one with no section `Findings`, one whose section is empty and one whose section holds a sentence and no numbered finding fails `ts-rev-blockers` in each case
- RBV-AC3 (RBV-B4): A fixture run with a stand-in judge that grades every criterion of the review unit MET goes back when the findings document lists a blocking finding and goes on to the outcome gate when it lists none, and no judge session starts for the verdict unit in either
- RBV-AC4 (RBV-B5): The result of the verdict check in a fixture names the plan step for a blocking finding on a file the change does not touch, the code step for blocking findings that each name a changed file, the code step for a blocking finding of a quick-lane run whichever file it names, and the step of the first trip for the blocking finding of a second review
- RBV-AC5 (RBV-B4, RBV-B5): The fixture runs of IRV-AC9, IRV-AC10, IRV-AC11, IRV-AC12, IRV-AC13, IRV-AC14 and IRV-AC27 end as those criteria say with a stand-in judge that grades every criterion of the review unit MET, and no judge session starts for the verdict unit
- JRD-AC17 (JRD-B15): A fixture check of the verdict unit over a document whose only finding is marked `cannot be met` states its fact under `ts-rev-blockers`, one over a document that also lists a blocking finding states the fact, fails `ts-rev-blockers` for the blocking finding and names the step that RBV-B5 gives, and one over a document with no such finding states nothing; the fixture runs of IRV-AC29 end as that criterion says with a stand-in judge that grades every criterion of the review unit MET, and no judge session starts for the verdict unit
- RBV-AC6 (RBV-B6): The loaded workflow's verdict unit runs directly after the review unit and holds a gate with no judge that lists the plan step and the code step as its back targets and whose one criterion `ts-rev-blockers` the verdict check verifies
- RBV-AC7 (RBV-B7): Each label of each case of the review unit's calibration folder is one that a person confirmed, with the `expected` result, the `reason` and the `reviewer` that the person gave, and no case holds a label for `ts-rev-examined`
- RBV-AC8 (RBV-B8): A check case built from the findings document of each case of the review unit's calibration folder gives `ts-rev-blockers` a pass when the case's label is `MET`, each case whose document quotes blocking marks only under `Earlier review` included, and a failure with a finding for a blocking finding when the label is `UNMET`
- RBV-AC9 (RBV-B9): A fixture run whose reader leaves no findings document, and one whose reader leaves a document with no section `Findings`, retries the reader, starts no judge session for the review unit and neither runs the verdict unit nor reaches the outcome gate, and a fixture run whose document passes the form check and whose judge grades `ts-rev-examined` MET runs the verdict unit next
- RBV-AC10 (RBV-B10): The loaded workflow's review unit gate lists no back target, declares no criterion about blocking findings, and has `ts-rev-examined` as the one criterion that a judge verifies
- [ ] ts-rev-blockers No finding the reader marked blocking remains
