# Criterion selection

## Purpose

A gate's judge grades the criteria that apply to the run at hand and that the gate's check did not decide. A criterion declares when it applies as data over facts the run has recorded. Before a judge session starts, the engine selects the criteria from those facts by a program, shows the judge and asks it to grade only those, and records each criterion it left out with the condition that left it out. A criterion left out is neither passed, nor failed, nor read as not reported. The selection reads declared conditions and recorded facts alone, so it is the same on every executor and when a run resumes. A condition is declared in the workflow's package, so a setting or an override never changes which conditions a criterion holds.

## Depends on

- `check-contract-and-command-runs.spec.md`: the facts a check records (CHK-B14); the criterion a check decides (CHK-B2)
- `contracts.spec.md`: the field in which a criterion declares its conditions (CON-B18)
- `durability-and-resume.spec.md`: the judge session that a usage limit ended runs on resume (DUR-B12)
- `judge-and-verdict.spec.md`: the criteria a judge's prompt lists (JDG-B12); the re-ask (JDG-B2); the verdict (JDG-B13); the re-read (JDG-B17)
- `not-decided-check-results.spec.md`: the environmental route (NDC-B2); the person route (NDC-B5); the findings a pause lists (NDC-B6)
- `observability-and-cost.spec.md`: the arm a route or switch took (OBS-B8)
- `run-events.spec.md`: the `judgement` record (EVT-B12)
- `step-values-and-template-keys.spec.md`: the value a step stores (VAL-B6)

## Does not own

- The fields of a criterion and what makes a condition refused at validation: `contracts.spec.md`
- What a judge's prompt holds besides the criteria, how a verdict is derived and how a re-read runs: `judge-and-verdict.spec.md`
- How the outcome record counts a criterion that was not selected: `run-outcome.spec.md`
- The share of N/A answers that `report` prints for a criterion: `observability-and-cost.spec.md`
- What the check does with a criterion it decides, and which of its answers decide one: `check-contract-and-command-runs.spec.md`
- The routes a gate takes for a check result that did not decide, and what the pause of the person route lists: `not-decided-check-results.spec.md`

## Behaviours

### CSL-B1 What a condition tests

WHEN a criterion's condition is evaluated THE engine SHALL take the text it tests from what the run recorded: for `route`, the arm that unit's route or switch took ([OBS-B8](observability-and-cost.spec.md)); for `value`, the text a step stored under that key ([VAL-B6](step-values-and-template-keys.spec.md)); for `fact`, the text a check recorded under that unit and key ([CHK-B14](check-contract-and-command-runs.spec.md)).

- GIVEN a condition on the route of unit `a` and a run whose switch `a` took the arm `x` WHEN the condition is evaluated THEN the text it tests is `x`
- GIVEN a condition on the value `k` and a step that stored `docs` under `k` WHEN the condition is evaluated THEN the text it tests is `docs`
- GIVEN a condition on the fact `a.kind` and a check of unit `a` that recorded `kind` as `docs` WHEN the condition is evaluated THEN the text it tests is `docs`

### CSL-B2 A condition holds on an equal text

WHEN the text a condition tests is recorded THE engine SHALL read the condition as holding when that text, trimmed and lower-cased, equals one of the texts the condition lists, trimmed and lower-cased, and as not holding otherwise.

- GIVEN a condition that lists `x` and `y` and a tested text `y` WHEN it is evaluated THEN it holds
- GIVEN a condition that lists `Docs` and a tested text `docs ` WHEN it is evaluated THEN it holds
- GIVEN a condition that lists `x` and a tested text `z` WHEN it is evaluated THEN it does not hold

### CSL-B3 A criterion applies when every condition holds

WHEN the engine selects criteria THE engine SHALL select a criterion exactly when every condition it declares in `applies` ([CON-B18](contracts.spec.md)) holds, so that a criterion that declares none is always selected.

- GIVEN a criterion with two conditions that both hold WHEN the criteria are selected THEN it is selected
- GIVEN a criterion with two conditions of which one does not hold WHEN the criteria are selected THEN it is not selected
- GIVEN a criterion that declares no condition WHEN the criteria are selected THEN it is selected

### CSL-B4 The criteria are selected before the judge starts

WHEN a gate's judge is about to start a session for an attempt THE engine SHALL show the judge, and ask it to grade, only the criteria that apply, selected by a program with no model call from the facts recorded at that moment, those of the attempt's own check included, less the criteria the check decided ([CHK-B2](check-contract-and-command-runs.spec.md)).

- GIVEN a gate whose criteria `c1` and `c2` apply when the route of unit `a` took `x` and `y` respectively, and a criterion `c3` that declares none WHEN a run whose `a` took `x` reaches the judge THEN the prompt lists `c1` and `c3` and not `c2`
- GIVEN the same gate WHEN a run whose `a` took `y` reaches the judge THEN the prompt lists `c2` and `c3` and not `c1`
- GIVEN a `mechanical` criterion that the check passed and a criterion that applies WHEN the prompt is rendered THEN it lists the second and not the first

### CSL-B11 A not-decided finding on a criterion that was not selected goes to a person

WHEN a check result `MAYBE` that takes no environmental route ([NDC-B2](not-decided-check-results.spec.md)) holds a `maybe` finding on a criterion that was not selected for the attempt's judge THE engine SHALL pause on the person route ([NDC-B5](not-decided-check-results.spec.md)), the `problem` of that criterion's entry in `blockers` ([NDC-B6](not-decided-check-results.spec.md)) holding the check's reason and, after it, a fixed sentence that the criterion was not selected.

- GIVEN a criterion `c` that applies when the route of unit `a` took `x`, a run whose `a` took `y` and a check that returns `MAYBE` with a `maybe` finding of `c` and the reason "the suite was not run" WHEN the gate decides THEN no judge session starts, the run pauses with kind `escalation` and reason `not_decided`, and the `problem` of the entry for `c` is that reason followed by the sentence that `c` was not selected
- GIVEN the same gate and check and a run whose `a` took `x` WHEN the gate decides THEN one judge session starts and its prompt shows the finding under `c`
- GIVEN the same gate and run as the first and a check that returns `MAYBE` marked environmental with the same finding WHEN the gate decides THEN the run pauses with reason `environmental`

### CSL-B5 A criterion the check decided keeps the status the check gave it

WHEN the check decided a criterion ([CHK-B2](check-contract-and-command-runs.spec.md)) THE engine SHALL write it in the `statuses` of the `judgement` record ([EVT-B12](run-events.spec.md)) with its id, no number and the status its finding gives: MET for `pass`, N/A for `n_a`.

- GIVEN a `mechanical` criterion with a `pass` finding and a judged criterion that the judge grades MET WHEN the record is written THEN `statuses` holds both ids with MET, the first with no number
- GIVEN a `mechanical` criterion whose finding is `n_a` WHEN the record is written THEN its status is N/A
- GIVEN a `mechanical` criterion whose finding is `maybe` WHEN the record is written THEN its status is the judge's grade and its row has the number the judge saw

### CSL-B6 A criterion that was not selected is neither passed nor failed

WHEN a criterion was not selected THE engine SHALL derive the verdict as for a gate that does not hold it: the criterion is not one the judge failed to report ([JDG-B13](judge-and-verdict.spec.md)), and it adds no blocker, no note, no retry and no pause.

- GIVEN a gate whose blocker `c1` applies only when `a` took `x` and whose blocker `c2` declares none, a run whose `a` took `y` and a judge that grades `c2` MET WHEN the verdict is derived THEN it is PROCEED and `c1` is not UNMET
- GIVEN the same run and a judge that grades `c2` UNMET with evidence WHEN the verdict is derived THEN it is RETRY and the blockers hold `c2` alone
- GIVEN a warning `c3` that applies only when `a` took `x` and the same run WHEN the verdict is derived THEN no note names `c3`

### CSL-B7 The judgement record lists what was not selected

WHEN the engine writes a `judgement` record ([EVT-B12](run-events.spec.md)) THE engine SHALL put in it `not_selected`, an object from the id of each criterion that was not selected to the first of its conditions that did not hold, as the criterion declares it, holding no text of any session, and no `not_selected` when every criterion was selected.

- GIVEN a criterion `c1` whose condition is that the route of `a` is `x` and a run whose `a` took `y` WHEN the record is written THEN `not_selected` holds `c1` with that condition
- GIVEN a criterion whose two conditions both do not hold WHEN the record is written THEN its entry holds the first of them in the order declared
- GIVEN a gate whose criteria were all selected WHEN the record is written THEN the record has no `not_selected`

### CSL-B8 A condition that cannot be evaluated selects the criterion

WHEN the text a condition tests was not recorded by the run (a unit that took no arm, a value no step stored, a fact no check recorded) THE engine SHALL select the criterion whatever its other conditions say, and put in the `judgement` record `unevaluated`, an object from its id to that condition as declared.

- GIVEN a condition on the route of unit `a` and a run in which `a` took no arm WHEN the criteria are selected THEN the criterion is selected and `unevaluated` holds its id with the condition
- GIVEN a criterion with a condition that does not hold and a condition on a value that no step stored WHEN the criteria are selected THEN it is selected, listed in `unevaluated` and not in `not_selected`
- GIVEN a condition on a fact that a check recorded as an empty text WHEN the criteria are selected THEN the text is recorded, the condition is evaluated and the criterion is not listed in `unevaluated`

### CSL-B9 One set of criteria serves a judge session

WHEN a judge session of an attempt starts THE engine SHALL use the same criteria, in the same order and under the same numbers, for the prompt (JDG-B12), any re-ask (JDG-B2) and any re-read (JDG-B17) of that attempt's judge, for matching the answer to criteria, for deriving the verdict and for the digest of the criteria in the record.

- GIVEN an attempt whose first answer has no parsable block WHEN its re-ask prompt is rendered THEN it lists the criteria of the first prompt under the same numbers
- GIVEN a first judgement that marks a criterion WHEN the re-read prompt is rendered THEN it lists the criteria of the first prompt under the same numbers
- GIVEN a gate whose first criterion was not selected WHEN the judge's answer grades number 1 THEN the grade is that of the first criterion the judge was shown

### CSL-B10 The selection is the same on every executor and at a resume

WHEN the engine selects criteria for an attempt THE engine SHALL read only the declared conditions and the facts the run recorded, so that the same conditions and facts select the same criteria whichever executor runs the step and its judge, and a judge that restarts for the attempt after a resume is shown the criteria of its first start when the recorded facts are unchanged.

- GIVEN one gate and one set of recorded facts WHEN a run on one executor and a run on another reach the judge THEN each prompt lists the same criteria
- GIVEN a judge session that the usage limit ended ([DUR-B12](durability-and-resume.spec.md)) WHEN `resume` runs with no decision and the judge restarts THEN its prompt lists the criteria of the session the limit ended
- GIVEN a fact that changed between the pause and the resume WHEN the judge restarts THEN the criteria are selected from the facts recorded at that restart

## Acceptance criteria

- CSL-AC1 (CSL-B1, CSL-B2, CSL-B3): Fixture gates whose criteria declare a condition on a switch's arm, one on a step's value and one on a check's fact are selected from the recorded text, trimmed and lower-cased, against the listed texts; a criterion with two conditions is selected only when both hold; a criterion with none is always selected
- CSL-AC2 (CSL-B4): A fixture gate whose criteria apply on two arms of a switch, with one that declares no condition and a `mechanical` criterion that its check passes, run once on each arm through `start` with a scripted check and judge, shows each run's judge in its prompt the criteria of that arm and the one with no condition, and no criterion of the other arm and not the `mechanical` one
- CSL-AC3 (CSL-B5): A fixture gate with a `mechanical` criterion its check passes, one its check marks `n_a` and a judged criterion leaves a `judgement` record whose `statuses` holds MET and N/A for the first two, each with no number, and the judge's grade for the third
- CSL-AC4 (CSL-B6): A scripted judge that grades every criterion it was shown MET gives PROCEED for a fixture gate with a criterion that was not selected, one that grades a shown blocker UNMET gives RETRY with that blocker alone, and neither a blocker, a note, a retry nor a pause names the criterion left out
- CSL-AC5 (CSL-B7, CSL-B8): The `judgement` record of a fixture run holds `not_selected` with each criterion left out and the first condition that did not hold, `unevaluated` with each criterion selected for a condition whose text no route, step or check recorded, and neither key when every criterion was selected on recorded texts
- CSL-AC6 (CSL-B9): The re-ask prompt and the re-read prompt of a fixture attempt list the criteria of the first prompt under the same numbers, and a scripted answer that grades number 1 is matched to the first criterion the judge was shown when the gate's first criterion was left out
- CSL-AC7 (CSL-B10): The same fixture gate run on two stand-in executors gives judge prompts that list the same criteria, and a fixture run whose judge session the usage limit ended, resumed with no decision, gives a second judge prompt that lists the criteria of the first
- CSL-AC8 (CSL-B11): A fixture gate with a judge, a criterion `c` that applies on one arm of a switch only and a check that returns `MAYBE` with a `maybe` finding of `c`, run through `start` with a scripted check and judge on the other arm, starts no judge session and pauses with kind `escalation` and reason `not_decided`, the `problem` of the entry for `c` in `blockers` holding the check's reason and the sentence that `c` was not selected; the same fixture run on the arm where `c` applies starts one judge session whose prompt holds the finding
