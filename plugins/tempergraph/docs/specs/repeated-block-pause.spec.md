# Repeated block pause

## Purpose

A gate that would send the run back for a criterion that an earlier visit of the same unit already ended blocked on sends it back no further: the run pauses once, says that the block repeats, and names the criterion, the visits that blocked on it and what they cost. The memory is per criterion of one unit over the visits of a thread. A block on another criterion, a visit's own retries and a visit that paused for another reason take no part in it, a criterion graded MET is forgotten, and a person's answer takes nothing away. The pause is for a person to look at a criterion that keeps blocking; it changes no criterion and no grade ([ADR `a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it`](../adr/a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it.adr.md)).

## Depends on

- `budgets-and-failures.spec.md`: the retry budget (BUD-B8)
- `check-contract-and-command-runs.spec.md`: the criteria a check fails (CHK-B26)
- `contracts.spec.md`: a fact that is missing is not recorded, never zero (CON-B1)
- `criterion-selection.spec.md`: the status the check gives a criterion it decided (CSL-B5)
- `gate-and-human.spec.md`: decisions (HUM-B12); the loop budget that bounds the trips back (HUM-B17); the blockers of a pause and their bound (HUM-B22)
- `judge-and-verdict.spec.md`: the verdict BACK (JDG-B13)
- `run-detail-document.spec.md`: a unit's visits and cost (RDD-B9); the pause block (RDD-B13, RDD-B22)
- `stop-document.spec.md`: text is scrubbed and clipped (STD-B20)
- `stop-document-bound.spec.md`: what is left out is counted (STD-B21)

## Does not own

- The same check failure twice in one visit and the pause it ends in: `budgets-and-failures.spec.md`
- The loop budget, the pause or stop at which it ends and the trip back itself: `gate-and-human.spec.md`
- Which blockers a judge gives and when a verdict is BACK: `judge-and-verdict.spec.md`
- The repeat classes that the improvement loop gives a finding after a run: `repeat-classes.spec.md`
- The rest of the stop document: `stop-document.spec.md`
- The rest of the run detail document: `run-detail-document.spec.md`

## Behaviours

### RBP-B1 A repeated block pauses the run instead of sending it back

WHEN a gate decides the verdict BACK ([JDG-B13](judge-and-verdict.spec.md)) and a failing blocker names a criterion of the gate that an earlier visit of the same unit in the thread ended blocked on (RBP-B2) THE gate SHALL pause the run with kind `escalation` and reason `block_repeat` instead of sending it back.

- GIVEN a gate with the back target `a` and `loop_budget: 3` whose first visit ended BACK on the blocker `c1` WHEN its second visit is decided BACK on `c1` THEN the run pauses with kind `escalation` and reason `block_repeat`, goes back to no unit and the gate's loop count for `a` stays 1
- GIVEN the same first visit WHEN its second visit is decided BACK on the blocker `c2` alone THEN the run goes back to `a` as [HUM-B17](gate-and-human.spec.md) says
- GIVEN `on_budget_spent: stop` and the same two visits on `c1` WHEN the second is decided THEN the process exits 3 with the pause and does not exit 5

### RBP-B2 A visit ends blocked on the criteria its BACK names

WHEN a gate decides the verdict BACK THE engine SHALL count the visit of its unit as ended blocked on each criterion of the gate that a failing blocker of the decision names, whether a judge's blocker or a failing finding of the gate's check ([CHK-B26](check-contract-and-command-runs.spec.md)), and count no visit whose gate decided another verdict.

- GIVEN a first visit whose gate escalated for a refused tool with the blocker `c1` listed, and a second visit WHEN the second is decided BACK on `c1` THEN the run goes back, because the first visit ended in another verdict
- GIVEN a first visit that ended BACK on `c1` and a second visit whose gate retries the step on `c1` within its retry budget WHEN each attempt is decided THEN the step is retried as [BUD-B8](budgets-and-failures.spec.md) says, and the run pauses with `block_repeat` only if the visit ends BACK on `c1`
- GIVEN a gate with no judge and `on_fail: back` whose check fails with a finding of the criterion `c1` in two visits WHEN the second is decided THEN the run pauses with the reason `block_repeat`

### RBP-B3 A criterion graded MET is forgotten

WHEN a gate decides on an attempt in which a criterion is graded MET, by its judge or by its check ([CSL-B5](criterion-selection.spec.md)), THE engine SHALL read the next BACK on that criterion as a first block, whatever visits before that attempt ended blocked on it.

- GIVEN a first visit BACK on `c1`, a second visit that grades `c1` MET and ends BACK on `c2`, and a third visit BACK on `c1` WHEN the third is decided THEN the run goes back
- GIVEN a first visit BACK on `c1`, a second visit in which the declared conditions of `c1` do not hold, so that it is not graded, and a third visit BACK on `c1` WHEN the third is decided THEN the run pauses with the reason `block_repeat`
- GIVEN a first visit BACK on `c1`, a second visit that grades `c1` N/A and a third visit BACK on `c1` WHEN the third is decided THEN the run pauses with the reason `block_repeat`

### RBP-B4 A person's answer takes no block away

WHEN a person answers a pause ([HUM-B12](gate-and-human.spec.md)) THE engine SHALL keep the blocks that earlier visits ended on as they were, so that the next BACK on a criterion blocked before pauses the run as RBP-B1 says.

- GIVEN a thread paused with the reason `block_repeat` on `c1` and answered `back:a` WHEN the gate's next visit is decided BACK on `c1` THEN the run pauses with the reason `block_repeat`
- GIVEN the same pause answered `retry` WHEN the retried attempt is decided BACK on `c1` THEN the run pauses with the reason `block_repeat`
- GIVEN the same pause answered `rewind:a` WHEN the gate's next visit is decided BACK on `c1` THEN the run pauses with the reason `block_repeat`

### RBP-B5 The pause names the criterion, the visits and their cost

WHEN a gate pauses with the reason `block_repeat` THE gate SHALL give the payload `block_repeat`, one entry for each criterion that repeats, holding its `criterion`, its `visits` (each visit of the unit that ended blocked on it, the present one included, as `visit` and `cost`) and the total `cost` of those visits, the cost of a visit being that of the sessions of its attempts as [RDD-B9](run-detail-document.spec.md) gives a unit's cost.

- GIVEN visits 1 and 2 of a gate that both ended BACK on `c1`, the sessions of visit 1 costing 1.20 USD and those of visit 2 costing 0.80 USD WHEN the second is decided THEN `block_repeat` holds one entry for `c1` whose `visits` give 1 at 1.20 USD and 2 at 0.80 USD and whose `cost` is 2.00 USD
- GIVEN a decision whose blockers are `c1`, blocked on in an earlier visit, and `c2`, not WHEN the gate pauses THEN `block_repeat` names `c1` alone and `blockers` lists both ([HUM-B22](gate-and-human.spec.md))
- GIVEN a visit one of whose sessions reported no cost WHEN the gate pauses THEN that visit's cost does not read as 0: its completeness says that the figure is not complete ([CON-B1](contracts.spec.md))

### RBP-B6 The stop document gives the repeat

WHEN `why` names a thread paused with the reason `block_repeat` THE engine CLI SHALL give in `pause`, in the text form and in the JSON form, `block_repeat`, one entry for each criterion that repeats with its `criterion`, the numbers of its `visits` and its total `cost`, scrubbed and clipped as [STD-B20](stop-document.spec.md) says and counted as [STD-B21](stop-document-bound.spec.md) says when not all are shown.

- GIVEN a thread a real run paused with the reason `block_repeat` on `c1` after the visits 1 and 2 WHEN `why <thread> --json` runs THEN `pause.block_repeat` holds an entry for `c1` with the visits 1 and 2 and their total cost
- GIVEN that thread WHEN `why <thread>` runs THEN the text has one line that names `c1`, the visits and the cost and holds no fact that the JSON form lacks
- GIVEN a thread paused at an approval WHEN `why <thread> --json` runs THEN `pause` has no `block_repeat` key

### RBP-B7 The detail document gives the repeat

WHEN the detail is built for a thread paused with the reason `block_repeat` THE engine SHALL give the `pause` block `block_repeat`, the entries of the payload with the cost of each visit, and in `lines` one line for each entry, beside the fields that [RDD-B13 and RDD-B22](run-detail-document.spec.md) give.

- GIVEN the thread of RBP-B6 WHEN `status --detail <thread> --json` runs THEN `pause.block_repeat` holds the entry for `c1` with the visits 1 and 2, the cost of each and the total, and `pause.lines` holds a line that names `c1` and its visits
- GIVEN a thread paused at the approval of a step WHEN the detail is built THEN `pause` has no `block_repeat` key

## Acceptance criteria

- RBP-AC1 (RBP-B1): An engine fixture run through `run` with a scripted judge, whose gate lists a back target and declares `loop_budget` 3 and whose judge blocks on `c1` with a `defect_in` that names the target's output in two visits in a row, pauses at the second decision with kind `escalation` and the reason `block_repeat` after one trip back, leaves the loop count of the target at 1 and exits 3 under `on_budget_spent: stop`; the same fixture whose second visit blocks on another criterion goes back to the target
- RBP-AC2 (RBP-B2): A fixture whose first visit escalated for a refused tool with `c1` listed goes back when its second visit is decided BACK on `c1`, one whose second visit retries the step on `c1` within its retry budget retries it, and a fixture script unit under `on_fail: back` whose check fails the criterion `c1` in two visits pauses at the second with the reason `block_repeat`
- RBP-AC3 (RBP-B3): A fixture whose second visit grades `c1` MET goes back when its third visit is decided BACK on `c1`, and a fixture whose second visit does not grade `c1`, because its declared conditions do not hold, and one whose second visit grades it N/A pause at the third with the reason `block_repeat`
- RBP-AC4 (RBP-B4): A fixture thread paused with the reason `block_repeat` and resumed with `back:`, with `retry` and with `rewind:` pauses with the reason `block_repeat` at the next BACK on `c1`, each run through `run` and `resume`
- RBP-AC5 (RBP-B5): The payload of the pause of a fixture run whose stand-in executor reports a cost for each session holds one `block_repeat` entry for `c1` with each blocked visit and its cost and their total, names `c1` alone when `c2` blocks for the first time, and shows a visit with a session that reported no cost with a completeness that says the figure is not complete and not as 0
- RBP-AC6 (RBP-B6, RBP-B7): `why <thread>` and `status --detail <thread> --json` of a thread a real run paused with the reason `block_repeat` give the criterion, its visits and their cost in `pause.block_repeat`, the detail with the cost of each visit and a line in `pause.lines`, and a thread paused at an approval has no `block_repeat` key in either
