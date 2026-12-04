# A sequential map may send the run back from an item

## Context

A workflow builds the items of a map from a list that an earlier unit wrote. While an item is built, its gate can find that the item cannot be built as written, because the defect is in the list or in what the list rests on. The engine refuses back targets on every map's gate ([MAP-B11](../specs/map-unit.spec.md)), so such a finding costs the item's retries and ends in a pause for a person. A workflow that wants the finding corrected where it was written needs a line back from an item as a general capability.

No decision record decides MAP-B11. The record `a-gate-with-no-judge-may-send-the-run-back-with-its-findings` takes it as its constraint C2 and is not replaced: its decision, `on_fail: back` on a gate with no judge, stays as it is, and stays refused on a map's gate.

## Current state

- Sequential items run one after another in the run's worktree, and concurrent items run at once ([MAP-B7](../specs/map-unit.spec.md), [MAP-B9](../specs/map-unit.spec.md)).
- MAP-B11 refuses `back_targets` on a map's gate and an upstream line offered to an item, whatever the mode, because a trip back from one item would reset its siblings (`plugins/tempergraph/docs/specs/map-unit.spec.md`, line 85).
- Validation refuses `on_fail: back` and any back target on a map's gate with the codes `back-on-map` and `map-back-target` (`plugins/tempergraph/engine/src/tempergraph/model/validate.py`, lines 544-548).
- A join gate's trip back reads the list again and runs every item as a new visit ([MAP-B3](../specs/map-unit.spec.md)), because the map reads its list when the unit's visit differs from the one its record holds (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 1063-1078).
- A BACK is applied for a target in the gate's `back_targets` within its loop budget, counted for each target on the unit's counters, with no retry spent, and a spent loop budget applies `on_budget_spent` ([BUD-B8](../specs/budgets-and-failures.spec.md), `plugins/tempergraph/engine/src/tempergraph/run/gate.py`, lines 399-409 and 471-488).
- A BACK gives each later unit that ran a new visit (`gate.py`, lines 31-46), and counters merge by key, so a loop count survives the start of the next item (`plugins/tempergraph/engine/src/tempergraph/compiler/state.py`, lines 15-31).
- The pause of a gate offers `proceed`, `retry`, `back:<unit>` for each listed back target and `stop` (`gate.py`, line 265, [HUM-B12](../specs/gate-and-human.spec.md)).
- A sequential map's gate node has the edges of any unit's gate, BACK edges included, while the item gate of a concurrent map has two fixed destinations, the item step and the map step (`plugins/tempergraph/engine/src/tempergraph/compiler/graph.py`, lines 82-98).
- A judge's `defect_in` that names a key a back target produces, or a step's `UPSTREAM` line that a judge confirms, derives BACK, while a `no_change` blocker derives ESCALATE and pauses the item ([JDG-B13](../specs/judge-and-verdict.spec.md), [JDG-B9](../specs/judge-and-verdict.spec.md), [JDG-B8](../specs/judge-and-verdict.spec.md)).

## Forces

- C1 (constraint): the capability is stated and tested without naming a workflow. Source: decision record `the-engine-names-no-workflow` and [EWB](../specs/engine-workflow-boundary.spec.md)
- C2 (constraint): `on_fail: back` stays refused on a map's gate. Source: [HUM-B18](../specs/gate-and-human.spec.md) and the decision of the record `a-gate-with-no-judge-may-send-the-run-back-with-its-findings`
- C3 (constraint): a trip back from one item never resets a sibling that runs at the same time. Source: the reason [MAP-B11](../specs/map-unit.spec.md) gives for its refusal
- C4 (constraint): no accepted record is edited. Source: `plugins/temperspec-tgraph/rules/decision.rule.md`
- C5 (constraint): the change reaches only a map whose items run one after another. Source: the owner's answer to the run's question on an engine route
- F1: a defect that an item finds in its input ends at the unit that wrote it, with no retry of the item spent and no person asked
- F2: few new paths through the engine: the line back, the loop budget and the pause that every other gate has are reused
- F3: the work already built is not thrown away: an item entered again after a trip passes by its own check
- F4: the trips back are bounded, and a spent bound reaches a person who can still send the run back

## Options considered

### A. A sequential map's gate may list back targets, and an item's trip back is the map's own trip

How it works: validation accepts `back_targets` on the gate of a map of `mode: sequential` and still refuses them on a concurrent map, and `on_fail: back` on every map. An item's BACK takes the path of any gate, counted for its target on the map unit's loop budget, shared by the items, with no retry spent; the map then reads its list again and enters every item as a new visit ([MAP-B3](../specs/map-unit.spec.md)).
For: F1; F2, because the compiler already draws the edges; F4, because the loop budget and `on_budget_spent` bound the trips and the pause offers `back:<unit>`; meets C1 to C3 and C5. Against: F3 in part, because each earlier item starts a session when it enters again.

### B. Keep MAP-B11, grade the defect `no_change` and let a person send the run back

How it works: nothing is built. An item whose blockers all carry `no_change` pauses with the retry budget unchanged ([JDG-B8](../specs/judge-and-verdict.spec.md)), and a person answers `rewind:<unit>`.
For: F2, because the engine does not change. Against: F1 and F4, because every such defect ends in a pause for a person, which is the cost the line back exists to remove.

### C. An item hands its defect to the unit the list comes from, and the map resumes at the first changed item

How it works: a new decision of an item's gate stops the map with its record kept; the unit runs and the map resumes at the first item whose text differs.
For: F3, because kept items start no session. Against: F2, because it needs a stop and resume path, a rule that compares two lists and new state on the map, beside a line back that exists.

### D. Back targets on every map, a concurrent map included

How it works: validation accepts them for both modes and a trip from one item cancels the siblings that run.
Against: breaks C3, and the item gate of a concurrent map has no edge to a back target.

## Decision

We will let a map of `mode: sequential` list back targets on its gate and offer its items the upstream line (option A). A trip back from an item is the map's own trip: it is counted for its target on the map unit's loop budget, spends no retry of the item, and makes the map read its list again and enter every item as a new visit. A concurrent map's gate stays refused, and so does `on_fail: back` on every map's gate.

## Decision rationale

- C1: met. The capability is a field of any map's gate, stated in [MAP-B11](../specs/map-unit.spec.md) and [MAP-B17](../specs/map-unit.spec.md) with placeholders and proved by an engine fixture that names no workflow.
- C2: met. `on_fail: back` stays refused on every map's gate, so the decision of the record that takes MAP-B11 as its constraint holds as it was accepted.
- C3: met. A concurrent map keeps its refusal, and the siblings of a sequential item are not running at the trip.
- C4: met. This record is the one new document and the accepted record is not edited.
- C5: met. Only the gate of a map of `mode: sequential` changes.
- F1: met by the judge's `defect_in` and the step's upstream line, which now reach an item's gate.
- F2: met. The only new rule is the validation's; the edges, counters, visit and pause are those of every gate.
- F3: given up in part. An earlier item starts a session when it enters again, which a workflow keeps cheap by making its item step change nothing when its check passes.
- F4: met. The loop budget, one trip for each target by default, ends at `on_budget_spent`, and the pause offers `back:<unit>`.

## Consequences

A workflow can declare back targets on the gate of a sequential map. The judge's `defect_in` and a confirmed upstream claim then send the run back from an item, with the finding as the reason of the target's visit, and every trip makes the map read its list again and run each item as a new visit. A concurrent map's gate and `on_fail: back` on a map's gate are refused as before, and `map-back-target` now names a concurrent map.

## Risks

- A trip back re-enters every earlier item, and each starts a session that may change nothing. Limited by: the loop budget, one trip for each target by default ([BUD-B8](../specs/budgets-and-failures.spec.md)), and the item's own check. Noticed by: the attempt count of each earlier item in the run's records after a trip.
- The list read again differs from the one read before, so a passed item no longer exists or a new one appears. Limited by: the list is read once for each visit and its ids are checked ([MAP-B8](../specs/map-unit.spec.md)). Noticed by: the `map_items` record of the new visit.

## Assumptions

- A1: a BACK from the gate of a sequential map's item takes the path of a BACK from any unit's gate, so the engine change is one validation rule. Check: the engine fixture of this change runs a trip from an item. If wrong: the map needs a write of its own for a trip and the change reaches the map's state.
- A2: the loop count of a map unit survives the start of the next item. Check: `plugins/tempergraph/engine/src/tempergraph/compiler/state.py`, lines 15-31, and a fixture in which two items meet one budget. If wrong: the budget counts for each item and a defect repeats once for each item.
- A3: no workflow needs `on_fail: back` on a sequential map's gate. Check: read the gates that the workflow packages declare. If wrong: a later record lifts that refusal.

## Revisit when

A workflow asks for a trip back from an item of a concurrent map, or for a trip back that skips the items already built.
