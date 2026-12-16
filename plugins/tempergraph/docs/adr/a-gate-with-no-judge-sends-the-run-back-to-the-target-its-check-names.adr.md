# A gate with no judge sends the run back to the target its check names

## Context

A model-free unit whose failure carries findings can send the run back to an earlier unit that can fix them, but only to one: a gate with no judge takes exactly one back target. A workflow whose failure belongs to one of several earlier units has to put a judge on the gate, which costs a model session on every pass, or build one gate for each target. The record that introduced the line back named this case in its assumption A1 and its "Revisit when". The owner decided on 2026-12-15 that the check of the gate makes the choice.

This record replaces [`a-gate-with-no-judge-may-send-the-run-back-with-its-findings`](a-gate-with-no-judge-may-send-the-run-back-with-its-findings.adr.md) whole. It changes one part of that decision, how many targets the gate lists and who chooses, and restates every part that still holds under Decision, so that it reads without the replaced record. The options that record weighed against the line back itself, and its reasons, stay in it.

## Current state

- Validation refuses `on_fail: back` on a gate that lists more than one target (`plugins/tempergraph/engine/src/tempergraph/model/validate.py`, lines 416-426).
- The check branch of the judge node derives BACK only for a gate with no judge, `on_fail: back`, a failing finding and exactly one target, and RETRY for every other failing result (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 1849-1857).
- A BACK verdict is applied only for a listed target, then the repeated-block pause is read, then the loop count kept for the unit and target, and the reason of the visit is one numbered line for each failing finding ([HUM-B16](../specs/gate-and-human.spec.md), [RBP-B1](../specs/repeated-block-pause.spec.md), [BUD-B8](../specs/budgets-and-failures.spec.md); `plugins/tempergraph/engine/src/tempergraph/run/gate.py`, lines 539-562).
- A check's result carries no target, and the check worker drops a key it does not know (`plugins/tempergraph/engine/src/tempergraph/contracts.py`, lines 894-903; `plugins/tempergraph/engine/src/tempergraph/run/check_worker.py`, lines 114-123).
- A check that raises, or returns no result, is a FAIL that spends a retry ([CHK-B15](../specs/check-contract-and-command-runs.spec.md); `plugins/tempergraph/engine/src/tempergraph/run/checks.py`, lines 1174-1181).
- A failure of the environment pauses at once ([BUD-B11](../specs/budgets-and-failures.spec.md)), a map's gate takes no `on_fail: back` ([MAP-B11](../specs/map-unit.spec.md)), and a person's `back:<unit>` is accepted for every listed target ([HUM-B13](../specs/gate-and-human.spec.md)).

## Forces

- C1 (constraint): the capability is stated and tested without naming a workflow. Source: [EWB-B2 and EWB-B6](../specs/engine-workflow-boundary.spec.md)
- C2 (constraint): a map's gate takes no `on_fail: back`. Source: [MAP-B11](../specs/map-unit.spec.md)
- C3 (constraint): a failure of the environment is never sent back and pauses first. Source: [BUD-B11](../specs/budgets-and-failures.spec.md)
- C4 (constraint): a gate that lists one target behaves as it does today. Source: criterion 1 of `batch-queue/tasks/g7-a-gates-check-chooses-the-back-target-and-can-state-a-criterion-cannot-be-met.md`
- C5 (constraint): the engine never chooses a target for a check, and a target the gate does not list is never used. Source: the same criterion
- F1: a model-free gate stays model-free: no model session to decide what the check has decided
- F2: the trips back are counted for each target against the gate's loop budget
- F3: the earlier unit is given the findings, numbered, as the reason of its visit
- F4: a person is not paused for a failure that an earlier unit can fix
- F5: the choice is made where the knowledge is: the check reads the findings and what produced them
- F6: few new declarations for validation and few new paths through the gate

## Options considered

### A. The result of the check names the target (chosen)

How it works: a gate with no judge may list several back targets, and the result of its check names in one field the unit a failed result goes to. The gate sends the run back there and counts the trip for that target; a gate that lists one target sends the run there when the result names none; a result that names a value that is not a listed target, or none among several, is refused as a check that raises is refused and goes to no unit.
For: the check that read the findings chooses (F5) with no model session (F1); the loop count, the findings and the pause words already work for each target (F2, F3, F4); a gate that lists one target is as it was (C4); nothing is guessed (C5). Against: one more field on the result and a refusal that only a run can make (F6).

### B. One gate for each target

How it works: nothing is built; a workflow builds one model-free unit for each target, each with a check that fails only for the findings of its target.
For: no engine change (F6). Against: the same command runs once for each unit, and every check must know which findings the others own, which is the choice written again (F5).

### C. The gate declares the target of each criterion

How it works: the gate declares a table from a criterion's id to a back target, and a failing finding sends the run to the target its criterion maps to.
For: validation refuses a wrong table before a run (F6, C5). Against: a check that finds at run time which earlier unit produced the failing file cannot say it in a fixed table (F5), and findings that map to different targets need a second rule.

### D. A judge on the gate with mechanical criteria

How it works: the model-free gate gets a judge whose criteria are mechanical, and the judge's `defect_in` names the earlier unit.
Against: a model session on every pass for a verdict that the check has decided (F1).

### E. The engine picks a target when the check names none

How it works: the gate sends the run to the first listed target. Against: breaks C5.

## Decision

We will let a gate with no judge that declares `on_fail: back` list several back targets and let the result of its check name the one a failed result goes to, option A. The gate sends the run back with no retry and no model session, gives the target one numbered line for each failing finding as the reason of its visit, and counts the trip against the gate's loop budget for that target. A failure marked environmental pauses before the target is read, and a map's gate still takes no `on_fail: back`. A gate that lists one target sends the run there when the result names none. A result that names a value that is not a listed target, or none while the gate lists several, is refused as a check that raises is, a FAIL that spends a retry, and the run goes to no back target. [CBT-B1 to CBT-B3](../specs/check-chosen-back-target.spec.md) and [HUM-B15 to HUM-B18](../specs/gate-and-human.spec.md) state it. That a check may also state that a criterion cannot be met is not part of this decision: it flags and sends nothing back ([CNM-B8 and after](../specs/criterion-cannot-be-met.spec.md)).

## Decision rationale

C1 is met: the field belongs to the result of any check and its fixture names no workflow. C2 is met: validation keeps refusing the policy on a map's gate. C3 is met: the environmental result pauses before the target is read. C4 is met: a gate that lists one target goes to it whether or not the result names it. C5 is met: no target is chosen for a check and a refused result goes to none. F1 is met: no session is added. F2 is met: the loop count is kept for each unit and target already. F3 is met: the reason is the numbered findings. F4 is met for the first failure of each target; a person is asked when a budget is spent. F5 is met: the check chooses. F6 is given up in part: the result gains one field and the gate one refusal that only a run can make, which costs less than a table beside `back_targets` (option C) or a unit for each target (option B).

## Consequences

A workflow can put one model-free unit after several earlier units and let its failure go back to the one that can fix it, with the findings in its brief. A check that names a target by mistake costs a retry, and the pause of the spent retries ends it; the run never goes to a unit the author did not list.

## Risks

- A check names a listed target that cannot fix the failure. Limited by: the loop budget of each target, default 1, and the pause for a block that repeats ([BUD-B8](../specs/budgets-and-failures.spec.md), [RBP-B1](../specs/repeated-block-pause.spec.md)). Noticed by: a pause of kind `budget` or with the reason `block_repeat`.
- A refused result repeats under the retries of a unit that runs the same script again. Limited by: the retry budget, default 2 ([BUD-B8](../specs/budgets-and-failures.spec.md)). Noticed by: a check record that fails with no finding on each attempt, then the pause of the spent retries.

## Assumptions

- A1: a check can name the unit from what it reads, the findings, the artifacts and the facts of the run. Check: read the check of the first workflow that uses it. If wrong: the choice needs the table of option C and CBT-B1 is rewritten.
- A2: a refused result is better spent as a retry, as a check that raises is, than as an immediate pause. Check: read the first run whose check names an unlisted unit. If wrong: CBT-B2 gives a pause with its own reason and no retry.
- A3: no workflow needs a check that names a target on a gate that does not declare `on_fail: back`. Check: read the gates that declare it in the workflow packages. If wrong: the gate reads the field for every policy and CBT-B1 is widened.

## Revisit when

A run's records show a check refused for the target it named in two runs of one workflow, or a workflow needs a trip back to a unit that is not a listed back target of the gate.
