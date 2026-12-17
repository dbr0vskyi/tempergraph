# Review verdict on blocking findings

## Purpose

The review's check decides whether a blocking finding remains after the review, from the findings document alone, at a gate with no judge. The check fails the criterion `ts-rev-blockers` and names each blocking finding when the reader marked one, passes it when the reader marked none, never reads a document it cannot read as one that lists no blocking finding, names the step the run goes back to and states the fact of a finding marked `cannot be met`. Where the run goes after the review, a trip back once, a pause or the outcome gate, is [independent review](independent-review.spec.md); the findings document and its marks are [review findings](review-findings.spec.md). The cases of the review gate that a person labelled stay, as the check's cases. The behaviour that states the reader's fact and its criterion keep the ids JRD-B15 and JRD-AC17 that [judge reading](judge-reading.spec.md) gave them. The owner who reads a run's pull request and the maintainers of the workflow depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `independent-review.spec.md`: where the run goes after the review (IRV-B9 to IRV-B14, IRV-B27, IRV-B28)
- `review-findings.spec.md`: the findings document, its marks, its form check and its section `Findings` (RVF-B2 to RVF-B5, RVF-B8)
- `../../../tempergraph/docs/specs/check-chosen-back-target.spec.md`: a gate with no judge goes back to the step its check names (CBT-B1)
- `../../../tempergraph/docs/specs/criterion-cannot-be-met.spec.md`: a check's statement pauses the run and starts no judge session of its own (CNM-B9, CNM-B10)
- `../../../tempergraph/docs/specs/gate-and-human.spec.md`: a line back is declared on a gate with no judge (HUM-B18)
- `../../../tempergraph/docs/specs/judge-calibration.spec.md`: the gold case set of a gate (JCL-B9)
- `../../../tempergraph/docs/specs/eval-suites.spec.md`: check cases and the result each expects (EVS-B9)

## Does not own

- Where the run goes after the review, the reason the step it goes back to is given and the pause for a block that repeats: `independent-review.spec.md`
- The findings document, its marks and the check that refuses an incomplete finding: `review-findings.spec.md`
- That a statement pauses the run and what the pause shows: `../../../tempergraph/docs/specs/criterion-cannot-be-met.spec.md`
- What the judges of the other gates are told: `judge-reading.spec.md`

## Behaviours

### RBV-B1 A blocking finding fails the criterion

WHEN the findings document passes the form check ([RVF-B3 to RVF-B5](review-findings.spec.md)) and lists a finding marked blocking THE review unit SHALL fail the criterion `ts-rev-blockers` with one failing finding of the check for each blocking finding of the document, holding its number, file, line and text, in the order of the document, and with none for a finding that is not blocking.

- GIVEN a document whose findings 1 and 3 are marked blocking and whose finding 2 is not WHEN the check runs THEN `ts-rev-blockers` fails with two failing findings, the first holding number 1 and the second number 3, each with its file, line and text, and none holds number 2
- GIVEN a document of four findings of which only the last is marked blocking WHEN the check runs THEN `ts-rev-blockers` fails with one failing finding, which holds number 4

### RBV-B2 No blocking finding passes the criterion

WHEN the findings document passes the form check and lists no finding marked blocking, a section `Findings` that holds the single word `None` included, THE review unit SHALL pass the criterion `ts-rev-blockers`, whatever the document lists as not blocking or as `cannot be met`.

- GIVEN a document whose section `Findings` holds the single word `None` WHEN the check runs THEN `ts-rev-blockers` passes
- GIVEN a document whose findings are all marked not blocking WHEN the check runs THEN `ts-rev-blockers` passes
- GIVEN a document whose one finding is marked `cannot be met` WHEN the check runs THEN `ts-rev-blockers` passes

### RBV-B3 A document that cannot be read is never read as one without blocking findings

WHEN the findings document cannot be read, or does not pass the form check ([RVF-B3 and RVF-B4](review-findings.spec.md)), THE review unit SHALL fail the criterion `ts-rev-blockers`, so that no such document is read as one that lists no blocking finding.

- GIVEN no findings document at its path WHEN the check runs THEN `ts-rev-blockers` fails
- GIVEN an empty findings document, or one whose section `Findings` is empty WHEN the check runs THEN `ts-rev-blockers` fails
- GIVEN a section `Findings` that holds a sentence and neither a numbered finding nor the single word `None` WHEN the check runs THEN `ts-rev-blockers` fails

### RBV-B4 No judge session reads the findings

WHEN a review ends THE workflow SHALL start no judge session for it, so that no answer of a model changes the verdict on `ts-rev-blockers`, the step the run goes back to or the pause for a statement.

- GIVEN a review with a blocking finding and a stand-in judge that grades every criterion MET WHEN the review ends THEN no judge session starts for the review and the run goes back as [IRV-B9, IRV-B10 and IRV-B27](independent-review.spec.md) say
- GIVEN a review whose section `Findings` says `None` WHEN it ends THEN no judge session starts for the review and the outcome gate runs next
- GIVEN no findings document and the same stand-in judge WHEN the review ends THEN no judge session starts for the review and the run does not go on to the outcome gate

### RBV-B5 The check names the step the run goes back to

WHEN the check fails `ts-rev-blockers` for blocking findings THE review unit SHALL name in the check's result the step the run goes back to, the code step or the plan step, as [IRV-B9, IRV-B10, IRV-B12 and IRV-B27](independent-review.spec.md) give it ([CBT-B1](../../../tempergraph/docs/specs/check-chosen-back-target.spec.md)).

- GIVEN a run outside the quick lane and a blocking finding on a file the change does not touch WHEN the check runs THEN its result names the plan step
- GIVEN blocking findings that each name a file the change touches WHEN the check runs THEN its result names the code step
- GIVEN a review that follows a trip back to the code step and a blocking finding on a file the change does not touch WHEN the check runs THEN its result names the code step

### RBV-B6 The review gate holds no judge

WHEN the workflow is loaded THE review gate SHALL be a gate with no judge that lists the plan step and the code step as its back targets ([HUM-B18](../../../tempergraph/docs/specs/gate-and-human.spec.md)).

- GIVEN the loaded workflow WHEN its review gate is read THEN it holds no judge and lists the plan step and the code step as its back targets
- GIVEN the loaded workflow WHEN the criteria of its review gate are read THEN each is verified by the check and none by a judge

### JRD-B15 The check states the reader's fact

WHEN the findings document lists a finding marked `cannot be met` THE review unit SHALL state in the check's result, under the criterion `ts-rev-blockers`, the fact of each such finding as the reader wrote it, whatever else the document lists ([CNM-B9 and CNM-B10](../../../tempergraph/docs/specs/criterion-cannot-be-met.spec.md)).

- GIVEN a document whose only finding is marked `cannot be met` WHEN the check runs THEN its result states that finding's fact under `ts-rev-blockers` and `ts-rev-blockers` passes
- GIVEN a document with a finding marked `cannot be met` and a finding marked blocking WHEN the check runs THEN its result states the first finding's fact and `ts-rev-blockers` fails with a finding for the blocking finding
- GIVEN a document that lists no finding marked `cannot be met` WHEN the check runs THEN its result states nothing

### RBV-B7 The calibration folder of a gate with no judged criterion is kept

WHEN the review gate holds no criterion verified by a judge THE package SHALL keep the gate's calibration folder ([JCL-B9](../../../tempergraph/docs/specs/judge-calibration.spec.md)) with each of its cases and each label a person confirmed for it, as the person confirmed it.

- GIVEN the review gate and its calibration folder WHEN the folder is listed THEN each case holds its fixture and its labels, each label with its `expected`, `reason`, `reviewer`, `by_person` and `confirmed` fields as the person gave them

### RBV-B8 The check agrees with each confirmed label

WHEN the check reads the findings document of a case in the review gate's calibration folder THE review unit SHALL give `ts-rev-blockers` the result that the case's confirmed label states for it: a pass for `MET` and a failure for `UNMET` ([EVS-B9](../../../tempergraph/docs/specs/eval-suites.spec.md)).

- GIVEN a case labelled `MET` whose section `Findings` says `None` WHEN the check runs THEN `ts-rev-blockers` passes
- GIVEN a case labelled `MET` whose document quotes a finding marked blocking under `Earlier review` and lists none under `Findings` WHEN the check runs THEN `ts-rev-blockers` passes
- GIVEN a case labelled `UNMET` whose section `Findings` lists a finding marked blocking WHEN the check runs THEN `ts-rev-blockers` fails with a finding for it

## Acceptance criteria

- RBV-AC1 (RBV-B1, RBV-B2): A fixture check over a findings document whose findings 1 and 3 are marked blocking and whose finding 2 is not fails `ts-rev-blockers` with findings that hold numbers 1 and 3 with their files, lines and texts, in that order, and none for 2, and passes it for a document whose findings are all marked not blocking, for one whose section `Findings` says `None` and for one whose only finding is marked `cannot be met`
- RBV-AC2 (RBV-B3): A fixture check over a missing findings document, an empty one, one with no section `Findings`, one whose section is empty and one whose section holds a sentence and no numbered finding fails `ts-rev-blockers` in each case
- RBV-AC3 (RBV-B4): A fixture run with no judge session available to the review, and one with a stand-in judge that grades every criterion MET, each go back when the findings document lists a blocking finding, go on to the outcome gate when it lists none and do not go on when the document is missing, and start no judge session for the review
- RBV-AC4 (RBV-B5): The result of the check in a fixture names the plan step for a blocking finding on a file the change does not touch, the code step for blocking findings that each name a changed file, the code step for a blocking finding of a quick-lane run whichever file it names, and the step of the first trip for the blocking finding of a second review
- RBV-AC5 (RBV-B4, RBV-B5): The fixture runs of IRV-AC9, IRV-AC10, IRV-AC11, IRV-AC12, IRV-AC13, IRV-AC14 and IRV-AC27 end as those criteria say with no judge session available to the review and again with a stand-in judge that grades every criterion MET
- RBV-AC6 (RBV-B6): The loaded workflow's review gate holds no judge, lists the plan step and the code step as its back targets, and none of its four criteria is verified by a judge
- JRD-AC17 (JRD-B15): A fixture check over a document whose only finding is marked `cannot be met` states its fact under `ts-rev-blockers`, one over a document that also lists a blocking finding states the fact and fails `ts-rev-blockers` for the blocking finding, and one over a document with no such finding states nothing; the fixture runs of IRV-AC29 end as that criterion says with no judge session available to the review and with a stand-in judge that grades every criterion MET, and no judge session starts for the review
- RBV-AC7 (RBV-B7): The review gate's calibration folder holds, for each of its cases, a label for `ts-rev-blockers` that a person confirmed, with its `expected`, `reason`, `reviewer`, `by_person` and `confirmed` fields as the person gave them
- RBV-AC8 (RBV-B8): A check case built from the findings document of each case of the review gate's calibration folder passes `ts-rev-blockers` when the case's label is `MET`, each case whose document quotes blocking marks only under `Earlier review` included, and fails it with a finding for a blocking finding when the label is `UNMET`
