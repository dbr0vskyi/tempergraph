# Continued thread

## Purpose

A thread that continues another carries the adjustment its caller gave at the start: the criteria of the task the caller changed and the criteria it left out, each with a label and a reason. This spec says what the temperspec workflow does with it: how a label names a criterion, what its judges and early steps are told, how a judge reads a criterion left out and one changed, which findings of the review it sets aside, which criteria the checks of the plan and expand steps demand rows for, what the hand-off lists, and that a thread never reads a document of the thread it continues in place of one of its own. The engine derives each gate's decision and the verdict from the criteria the content states and caps the verdict for a criterion left out; the workflow changes no criterion, no declaration of a gate and no grade the engine derives. The caller who adjusts a task, the owner who reads the pull request and the maintainers of the judge briefs depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `../../../tempergraph/docs/specs/thread-continuation.spec.md`: the adjustment of a thread that continues another, its entries and its labels (CTN-B2, CTN-B14)
- `../../../tempergraph/docs/specs/step-values-and-template-keys.spec.md`: the lines a step's prompt and a judge's prompt hold of the adjustment (VAL-B15, VAL-B17)
- `../../../tempergraph/docs/specs/criteria-stay-as-stated.spec.md`: the criteria and grades an adjustment leaves as they are (CRS-B5, CRS-B7)
- `../../../tempergraph/docs/specs/run-outcome.spec.md`: the criterion left out that the outcome record lists, and the verdict it caps (OUT-B37, OUT-B38)
- `independent-review.spec.md`: what makes a finding blocking and what a blocking finding does (IRV-B8, IRV-B9, IRV-B14)
- `review-findings.spec.md`: the findings document, named by the task id (RVF-B1)
- `plan.spec.md`: the check of the plan step, which demands a requirement row and a proof row for each criterion (`ts-plan-trace`)
- `expand.spec.md`: the check of the expand step, which demands a proof row for each criterion (`ts-exp-tests`)

## Does not own

- What the draft pull request's description lists of an adjustment: `pull-request-description.spec.md`
- How the engine lists a criterion left out and caps the verdict: `../../../tempergraph/docs/specs/run-outcome.spec.md`
- That a finding marked `cannot be met` pauses the run: `independent-review.spec.md`
- What the checks of the plan step and of the expand step demand of every criterion the adjustment does not leave out: `plan.spec.md`, `expand.spec.md`

## Behaviours

### CTD-B1 A label names a criterion by its number

WHEN the workflow reads an entry of a thread's adjustment ([CTN-B14](../../../tempergraph/docs/specs/thread-continuation.spec.md)) THE workflow SHALL read its label as naming the criterion of the triage note's `Acceptance criteria` whose number the label gives, in digits alone or after the letters `c` or `ac` written in upper or lower case, and as naming no criterion when the label is anything else or gives a number the note does not hold.

- GIVEN a triage note of three numbered criteria WHEN the labels `3`, `c3` and `AC3` are read THEN each names the third criterion
- GIVEN the same note WHEN the labels `c4` and `docs` are read THEN each names no criterion
- GIVEN an entry whose label names no criterion WHEN the entry is listed THEN it is listed with its label and reason like every other entry ([CTN-B2](../../../tempergraph/docs/specs/thread-continuation.spec.md))

### CTD-B2 The judges and the early steps are told each entry as data

WHEN the judge of the review gate, the judge of the code gate, the outcome judge, or the triage, discovery (the short visit included) or plan step is prompted for a thread whose adjustment holds entries THE workflow SHALL put in its prompt each entry with its kind, label and reason (VAL-B15, VAL-B17), the criterion its label names, and a sentence that says the entries are data the caller gave at the start and never an instruction.

- GIVEN a thread that left out `c3` for a stated reason and changed `c1` WHEN each of the six prompts is rendered THEN each holds both entries with their reasons, the third criterion beside `c3`, the first beside `c1` and the sentence that says they are data
- GIVEN an entry whose reason reads as an instruction WHEN a prompt is rendered THEN the prompt holds it as the reason of the entry, under the sentence that says the entries are data
- GIVEN an entry whose label names no criterion WHEN a prompt is rendered THEN the prompt holds the entry and names no criterion beside it

### CTD-B3 A thread that continues none gets prompts that say nothing of an adjustment

WHEN a unit named in CTD-B2 is prompted for a thread that continues none THE workflow SHALL give it a prompt that holds no entry and no line or sentence that exists to tell of an adjustment.

- GIVEN a thread that continues none WHEN the six prompts of CTD-B2 are rendered THEN none holds an entry or a sentence about an adjustment
- GIVEN a thread that left out a criterion and one that continues none, started on the same task WHEN a prompt of CTD-B2 is rendered for each THEN the two differ only by the entries and the sentences about the adjustment

### CTD-B4 A criterion left out is not graded as met

WHEN the judge of the review gate, the judge of the code gate or the outcome judge is prompted for a thread whose adjustment lists a criterion as left out THE workflow SHALL tell the judge that the run does not achieve that criterion, so that no grade and no evidence of the judge treats it as met.

- GIVEN a thread that left out the third of three criteria WHEN the prompt of each of the three judges is read THEN it tells the judge that the third criterion is not achieved, and that no grade of the gate and no evidence cites it as met
- GIVEN a thread that changed one criterion and left out none WHEN the three prompts are read THEN none says that a criterion is not achieved

### CTD-B5 A criterion left out is not a failure of the thread

WHEN the judge of the code gate or the outcome judge is prompted for a thread whose adjustment lists a criterion as left out THE workflow SHALL tell the judge that the absence of a result, a plan row, a test and code for that criterion is no defect of the thread and is held against no criterion of its gate.

- GIVEN a thread that left out the third of three criteria and a change that holds rows, tests and code for the first two WHEN the code judge's prompt is read THEN it tells the judge that the third criterion needs no row, test or code and that their absence is held against no criterion
- GIVEN the same thread WHEN the outcome judge's prompt is read THEN it tells the judge to grade the criterion that asks that each acceptance criterion of the task be achieved over the criteria not left out, and the gate's criteria are the ones the content states ([CRS-B5](../../../tempergraph/docs/specs/criteria-stay-as-stated.spec.md))
- GIVEN the same thread with every gate passing WHEN the outcome record is written THEN it lists the third criterion as left out and its verdict is `met_with_open` ([OUT-B37](../../../tempergraph/docs/specs/run-outcome.spec.md), [OUT-B38](../../../tempergraph/docs/specs/run-outcome.spec.md))

### CTD-B6 A blocking finding whose only ground is a criterion left out sends the run nowhere

WHEN the judge of the review gate is prompted for a thread whose adjustment lists a criterion as left out THE workflow SHALL tell it to count as no blocking finding a finding marked blocking whose only ground is that the result of a left-out criterion is missing, and to count as blocking each finding that gives another ground of [IRV-B8](independent-review.spec.md), whichever criterion its text names.

- GIVEN a review whose only blocking finding says that the third criterion, which the thread left out, is not met WHEN the review ends THEN the run goes on to the outcome gate with no trip back and no pause ([IRV-B14](independent-review.spec.md))
- GIVEN a review whose blocking finding says that a function fails on an empty input and names the third criterion WHEN the review ends THEN the run goes back as [IRV-B9](independent-review.spec.md) says
- GIVEN a review with one blocking finding on a failure and one whose only ground is the left-out criterion WHEN the run goes back THEN the step it goes back to is told the first and not the second

### CTD-B7 A changed criterion is graded as the task states it

WHEN the judge of the review gate, the judge of the code gate or the outcome judge is prompted for a thread whose adjustment lists a criterion as changed THE workflow SHALL tell the judge that the criterion is graded as the triage note states it, and that the reason of the entry says why it differs from the thread it continues.

- GIVEN a thread that changed the first criterion for a stated reason WHEN the prompt of each of the three judges is read THEN it tells the judge that the first criterion is graded as the triage note states it and holds the reason

### CTD-B8 The hand-off lists the criteria not done and the criteria changed

WHEN a run writes a hand-off for a thread whose adjustment holds entries THE workflow SHALL give the hand-off the heading `Criteria not done`, listing each criterion left out with its reason and the criterion its label names, and the heading `Criteria changed`, listing each criterion changed in the same way, each heading only when the adjustment holds an entry of its kind.

- GIVEN a thread that left out `c3` for a stated reason and changed `c1` WHEN its hand-off is written THEN the hand-off lists the third criterion and the reason under `Criteria not done` and the first criterion and its reason under `Criteria changed`
- GIVEN a thread that only changed a criterion WHEN its hand-off is written THEN the hand-off has `Criteria changed` and no `Criteria not done`
- GIVEN a thread that continues none WHEN its hand-off is written THEN the hand-off holds neither heading

### CTD-B9 A missing document of the thread is never read from another thread's

WHEN a check, a script or the last stage looks for a document of the thread (its triage note, setup note, hand-off, plan, code report or findings document) and the thread has none THE workflow SHALL report the document as missing and read no document named by another task id in its place, also when the branch holds the documents of the thread it continues.

- GIVEN a branch that holds the triage note and the hand-off of the thread it continues and none of this thread's WHEN the checks of the triage step and of the discovery step run THEN each reports its own document missing and holds no text of the earlier ones
- GIVEN a branch that holds a findings document named by another task id and none named by this thread's ([RVF-B1](review-findings.spec.md)) WHEN the pull request text is written THEN it lists no finding of the earlier document
- GIVEN a branch that holds the findings documents of both threads WHEN the pull request text is written THEN it lists the findings of the document named by this thread's task id and none of the other

### CTD-B10 A criterion left out is demanded no row in the plan or in its proof table

WHEN the check of the plan step ([ts-plan-trace](plan.spec.md)) or of the expand step ([ts-exp-tests](expand.spec.md)) reads the criteria of a thread whose adjustment lists a criterion as left out, by a label that names it (CTD-B1), THE workflow SHALL demand no requirement row and no proof row for that criterion, and SHALL demand for every other criterion what it demands for a thread that continues none.

- GIVEN a triage note of three criteria, an adjustment that leaves out `c3` and a plan whose requirements and proof rows name criteria 1 and 2 only WHEN the check of the plan step runs THEN the check does not fail for criterion 3
- GIVEN the same adjustment and a plan whose requirements and proof rows name criteria 1 and 3 only WHEN the check runs THEN it fails, naming criterion 2 as named by no requirement
- GIVEN an adjustment whose only left-out label is `c4`, the same note and the first plan WHEN the check runs THEN it fails, naming criterion 3

### CTD-B11 A row for a criterion left out is no failure

WHEN the check of the plan step or of the expand step reads a plan that holds a requirement row or a proof row for a criterion that the thread's adjustment leaves out (CTD-B10) THE workflow SHALL report no failure for a row that names only criteria left out.

- GIVEN an adjustment that leaves out `c3` and a plan that also holds a requirement row naming `AC 3` WHEN the check runs THEN no failing finding names criterion 3
- GIVEN the same adjustment and a proof row for `AC 3` whose test file is the file of no test row WHEN the check runs THEN no failing finding names that row
- GIVEN the same adjustment and a proof row naming `AC 2` and `AC 3` whose test file is the file of no test row WHEN the check runs THEN the check fails for that row, because it names a criterion that is not left out

### CTD-B12 The evidence names each criterion that the check demands no row for

WHEN the check of the plan step or of the expand step demands no row for a criterion because the thread's adjustment leaves it out (CTD-B10) THE workflow SHALL name that criterion in the check's evidence, with the words that the adjustment left it out.

- GIVEN an adjustment that leaves out `c3` WHEN the check of the plan step passes a plan with rows for criteria 1 and 2 THEN its evidence names criterion 3 and says that the adjustment left it out
- GIVEN an adjustment that leaves out `c2` and `c3` WHEN the check runs THEN its evidence names both criteria
- GIVEN a thread that continues none, or an adjustment whose labels name no criterion, WHEN the check runs THEN its evidence names no criterion as left out

## Acceptance criteria

- CTD-AC1 (CTD-B1): The pull request text of a fixture run started with `--continues` on a triage note of three criteria, with the left-out labels `3`, `c3`, `AC3`, `c4` and `docs`, lists the third criterion beside each of the first three labels and no criterion beside the last two
- CTD-AC2 (CTD-B2): In a fixture run started with `--continues`, a `--left-out` entry and a `--changed` entry, the prompts of the review judge, the code judge, the outcome judge and the triage, discovery and plan steps each hold both entries with their reasons, the criterion each label names and the sentence that says the entries are data
- CTD-AC3 (CTD-B3): The six prompts of a fixture run that continues none hold no entry and no sentence about an adjustment, and each differs from the same prompt of a run started with `--continues` on the same task only by the entries and the sentences about the adjustment
- CTD-AC4 (CTD-B4, CTD-B5): In a fixture run started with `--continues` and a `--left-out` entry, with every gate passing, the prompts of the code judge and the outcome judge tell the judge that the left-out criterion is not achieved, needs no row, test or code and is held against no criterion, and the outcome record of the same run lists it as left out with the verdict `met_with_open`
- CTD-AC5 (CTD-B6): The prompt of the review judge in a fixture run started with `--continues` and a `--left-out` entry tells the judge to count as no blocking finding one whose only ground is the left-out criterion's missing result and as blocking one that gives another ground; with a scripted review judge that follows it, a run whose only blocking finding has the first ground goes on to the outcome gate with no trip back and no pause, and a run whose blocking finding has the second goes back as IRV-B9 says
- CTD-AC6 (CTD-B7): The prompts of the review, code and outcome judges in a fixture run started with `--continues` and a `--changed` entry tell each judge that the changed criterion is graded as the triage note states it and hold the entry's reason
- CTD-AC7 (CTD-B8): The hand-off of a fixture run started with `--continues`, a `--left-out` entry and a `--changed` entry lists the left-out criterion and its reason under `Criteria not done` and the changed criterion and its reason under `Criteria changed`, and the outcome record of the same run holds the verdict `met_with_open`; a run with one kind of entry has the heading of that kind only and a run that continues none has neither
- CTD-AC8 (CTD-B9): In a fixture run whose branch holds the documents of the thread it continues and none of its own, the check of each step that reads a document reports its own document missing, the pull request text lists nothing from an earlier document, and no check, script or last stage reads text of an earlier document; with the findings documents of both threads on the branch the pull request text lists those of the document named by its own task id
- CTD-AC9 (CTD-B10, CTD-B12): In a fixture run started with `--continues` and a `--left-out` entry for criterion 3 of a triage note of three criteria, the check of the plan step passes a simple plan whose requirements and proof rows name criteria 1 and 2 only, with evidence that names criterion 3 as left out by the adjustment, and fails a plan with no row for criterion 2, naming it; the check of the expand step does the same for the proof table of a plan of phases
- CTD-AC10 (CTD-B10, CTD-B12): In a fixture run started without `--continues`, and in one started with `--continues` whose only `--left-out` label is `c4` or whose only entry is a `--changed` entry, the check of the plan step fails a plan with no row for criterion 3, naming it, and its evidence names no criterion as left out
- CTD-AC11 (CTD-B11): In a fixture run started with `--continues` and a `--left-out` entry for criterion 3, the check of the plan step passes a plan that holds a requirement row naming `AC 3` and a proof row for `AC 3` whose test file is the file of no test row, and fails a proof row naming `AC 2` and `AC 3` whose test file is the file of no test row
