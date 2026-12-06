# Can a unit that follows a map read how each of its items ended?

## Problem statement

Whether a script unit or a check of a workflow package can tell, for an item of an earlier map, that an answer let the item through at its pause, which leaves its last attempt not accepted by its gate, and who gave the answer. Three rules rest on it: [PRL-B17](../specs/parallel-reading.spec.md) briefs the writing session on each subject let through, [PRL-B19](../specs/parallel-reading.spec.md) marks the findings line of such a subject as not accepted, and [PRD-B11](../specs/pull-request-description.spec.md) says in the result that an answer let a subject through. A guess here would put a rejected line before the writing session as an ordinary finding, or call a subject unread that its gate accepted. It blocks gap G3 of the task's triage note (`docs/tasks/q7b.triage.md`) and shapes its questions U2 and U4.

## Sources consulted

| Source | Type | Where |
|---|---|---|
| The call of a script's callable | code | `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 1338-1346 |
| The context a script and a check read | code | `plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 83-128 |
| The channels of a run's state, and how a write merges | code | `plugins/tempergraph/engine/src/tempergraph/compiler/state.py` lines 15-31 and 208-229 |
| What an item's step writes, and when | code | `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 811-820 |
| What a person's `proceed` writes for an item of a concurrent map | code | `plugins/tempergraph/engine/src/tempergraph/run/gate.py` lines 696-699 and `plugins/tempergraph/engine/src/tempergraph/run/mapping.py` lines 147-181 |
| How a later brief renders a map's key | code | `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 1273-1295 |
| What the package reads today | code | `plugins/temperspec-tgraph/workflow/temperspec/routing.py` lines 244-296 |
| What the engine states a script is given | docs | `plugins/tempergraph/docs/specs/script-units-and-hybrid-steps.spec.md` (SCR-B5, SCR-B10) |
| The pause, the answers and the join of a map item | docs | `plugins/tempergraph/docs/specs/map-unit.spec.md` (MAP-B6, MAP-B9, MAP-B10) |
| The caller and the decider of an answer | docs | `plugins/tempergraph/docs/specs/caller-provenance.spec.md` (PRV-B1, PRV-B2, PRV-B4) |
| What an observer reads of a pause | docs | `plugins/tempergraph/docs/specs/run-detail-document.spec.md` (RDD-B22) |
| How a need the engine does not meet is stated | docs | `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md` (EWB-B6, EWB-B7) |

## Key findings

### F1 A script's callable and a check are given the request, the artifacts, the values, the settings and the git facts, and no verdict of an item `confirmed`

`_run_script` builds the context from the run's request, artifacts and values, its settings and the git facts, and nothing else (`nodes.py` lines 1338-1346). The context class has a field for the facts, the item, the visit and the attempt (`checks.py` lines 83-128), but none for the judgements, the attempts, the map's record or the pause, which the state holds in channels of their own (`state.py` lines 213-223). The engine's spec of a script is narrower still: the callable gets `workdir`, `inputs`, `artifacts` and `request` (SCR-B5).

### F2 An item's findings are written when its step ends, before its check and its judge, and a later attempt that writes none leaves the earlier line in place `confirmed`

An item's keys are written as `<key>[<item id>]` by the step's own write (`nodes.py` lines 811-818), and a write adds or replaces the keys it names and keeps the others (`state.py` lines 15-31). So a line the judge rejected stays in the state, and so does the line of an earlier attempt when the last attempt wrote none.

### F3 A person's `proceed` on an item of a concurrent map marks the item passed and writes nothing else, and a pass at the gate leaves the same mark `confirmed`

`gate.py` lines 696-699 and `mapping.py` lines 180-181 write the item's standing as `passed`, and `mapping.py` lines 160-165 reads `passed` the same way for either route. MAP-B6 says that an answered pause lets the map go on and MAP-B10 that the join reads the items' artifacts by key and item id, with no word on how the item ended.

### F4 The engine renders a map's key for every item that holds it `confirmed`

`nodes.py` lines 1273-1295 and VAL-B9 ([step values](../../../tempergraph/docs/specs/step-values-and-template-keys.spec.md)) render one line `<item id>: <value>` for each item that holds the key, so a line the judge rejected is rendered like an accepted one.

### F5 The engine records who answered, and no unit reads it `supported`

PRV-B1, PRV-B2 and PRV-B4 record the caller and the decider of each deciding call, and RDD-B22 gives the pause of an item to observers; no field of F1 carries either to a unit.

### F6 A package can tell only a subject that holds no findings line `confirmed`

`_unread` counts a key with any text as a finding (`routing.py` lines 258-268), and the package's tests of the brief drive only a session none of whose attempts left a line (`plugins/temperspec-tgraph/tests/test_parallel_reading.py` lines 852-923).

## Conclusions

1. With the engine as it is, no script unit and no check of a package can tell that an answer let an item through, that its last attempt was therefore not accepted, or who answered (F1, F3, F5).
2. A package can tell only an item that holds no findings line of any attempt (F2, F6). A line the gate rejected, which is every line an item let through holds, cannot be told from an accepted one in the state a unit reads.
3. The need, stated for any workflow: a unit that follows a map reads which items of the map were let through by an answer at their pauses, and for each the caller and the decider that the engine recorded for the answer. A second workflow with a map and a pause meets the same need (EWB-B6), and nothing in it names one workflow's items (EWB-B7).
4. Until the engine meets it, a package cannot mark a line a gate did not accept when the session left one, and a sentence it writes about an answer can say only that an answer let the subject through, with no answerer named.

## Open questions

- Whether the engine gives it as a field of the context of scripts and checks, or as a key that a later brief takes. A person decides, in an engine task of its own.
- Whether `on_budget_spent: fallback` on the gate of a map ([FLX-B9](../../../tempergraph/docs/specs/flow-extensions.spec.md)) keeps a failed item's artifacts marked failed for a later unit: the sources were not read for maps, and it would replace the pause that [PRL-B16](../specs/parallel-reading.spec.md) keeps.
