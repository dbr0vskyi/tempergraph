# Can a unit that follows a map read how each of its items ended?

## Problem statement

Whether a script unit or a check of a workflow package can tell, for an item of an earlier map, that an answer let the item through at its pause, which leaves its last attempt not accepted by its gate, and who gave the answer. What rests on it: [PRL-B17](../specs/parallel-reading.spec.md) briefs the writing session on a subject let through only when none of its attempts left a findings line, the one subject a package can name, and [PRD-B11](../specs/pull-request-description.spec.md) says in the result that an answer let such a subject through. For a subject let through whose session left a findings line, nothing a package can read tells it from a subject whose gate accepted the line, and the open questions of [parallel reading](../specs/parallel-reading.spec.md) hold what the brief does for it. A guess here would put a rejected line before the writing session as an ordinary finding, or call a subject unread that its gate accepted. It blocks gap G3 of the task's triage note (`docs/tasks/q7b.triage.md`) and shapes its questions U2 and U4.

## Sources consulted

| Source | Type | Where |
|---|---|---|
| The call of a script's callable | code | `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 1338-1346 |
| The context a script and a check read | code | `plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 83-128 |
| The facts a check is given, and what writes them | code | `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 1622-1633, 1687 and 1857-1891 |
| The channels of a run's state, and how a write merges | code | `plugins/tempergraph/engine/src/tempergraph/compiler/state.py` lines 15-31 and 208-229 |
| What an item's step writes, and when | code | `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 811-820 |
| What a person's `proceed` writes for an item of a concurrent map | code | `plugins/tempergraph/engine/src/tempergraph/run/gate.py` lines 696-699 and `plugins/tempergraph/engine/src/tempergraph/run/mapping.py` lines 147-181 |
| How a later brief renders a map's key | code | `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 1273-1295 |
| What the package reads today | code | `plugins/temperspec-tgraph/workflow/temperspec/routing.py` lines 244-310 |
| Where the engine keeps a run's records | code | `plugins/tempergraph/engine/src/tempergraph/store/layout.py` lines 37-59 and `plugins/tempergraph/engine/src/tempergraph/run/log.py` lines 116-125 |
| What the engine states a script is given | docs | `plugins/tempergraph/docs/specs/script-units-and-hybrid-steps.spec.md` (SCR-B5, SCR-B10) |
| The pause, the answers and the join of a map item | docs | `plugins/tempergraph/docs/specs/map-unit.spec.md` (MAP-B6, MAP-B9, MAP-B10) |
| The caller and the decider of an answer | docs | `plugins/tempergraph/docs/specs/caller-provenance.spec.md` (PRV-B1, PRV-B2, PRV-B4) |
| What an observer reads of a pause | docs | `plugins/tempergraph/docs/specs/run-detail-document.spec.md` (RDD-B22) |
| How a need the engine does not meet is stated | docs | `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md` (EWB-B6, EWB-B7) |
| What a fallback does when a gate's budget is spent | docs | `plugins/tempergraph/docs/specs/flow-extensions.spec.md` (FLX-B4, FLX-B9) |

## Key findings

### F1 A script's callable and a check are given the request, the artifacts, the values, the settings and the git facts, and no verdict of an item `confirmed`

`_run_script` builds the context from the run's request, artifacts and values, its settings and the git facts, and nothing else (`nodes.py` lines 1338-1346). The context class has a field for the facts, the item, the visit and the attempt (`checks.py` lines 83-128), but none for the judgements, the attempts, the map's record or the pause, which the state holds in channels of their own (`state.py` lines 213-223). The engine's spec of a script is narrower still: the callable gets `workdir`, `inputs`, `artifacts` and `request` (SCR-B5). A check is also given the facts of the other units (`nodes.py` lines 1868-1878), and a script is given none (`nodes.py` lines 1338-1346); what the facts hold is what a unit's own check returned, one key for each item as `<key>[<item id>]`, and the step's foreign-worktree fact (`nodes.py` lines 1627-1633), all of it known before the judge session starts (`nodes.py` lines 1622-1633 and 1687), so no fact tells how the judge ruled or that an answer settled a pause.

### F2 An item's findings are written when its step ends, before its check and its judge, and a later attempt that writes none leaves the earlier line in place `confirmed`

An item's keys are written as `<key>[<item id>]` by the step's own write (`nodes.py` lines 811-818), and a write adds or replaces the keys it names and keeps the others (`state.py` lines 15-31). So a line the judge rejected stays in the state, and so does the line of an earlier attempt when the last attempt wrote none.

### F3 A person's `proceed` on an item of a concurrent map marks the item passed and writes nothing else, and a pass at the gate leaves the same mark `confirmed`

`gate.py` lines 696-699 and `mapping.py` lines 180-181 write the item's standing as `passed`, and `mapping.py` lines 160-165 reads `passed` the same way for either route. MAP-B6 says that an answered pause lets the map go on and MAP-B10 that the join reads the items' artifacts by key and item id, with no word on how the item ended.

### F4 The engine renders a map's key for every item that holds it `confirmed`

`nodes.py` lines 1273-1295 and VAL-B9 ([step values](../../../tempergraph/docs/specs/step-values-and-template-keys.spec.md)) render one line `<item id>: <value>` for each item that holds the key, so a line the judge rejected is rendered like an accepted one.

### F5 The engine records who answered, and no unit reads it `supported`

PRV-B1, PRV-B2 and PRV-B4 record the caller and the decider of each deciding call, and RDD-B22 gives the pause of an item to observers; no field of F1 carries either to a unit.

### F6 A package can tell only a subject that holds no findings line `confirmed`

`_unread` counts a key with any text as a finding (`routing.py` lines 260-279), and the package's tests of the brief drive a session none of whose attempts left a line and a session whose second attempt its gate accepted, and none drives a line its gate rejected followed by `proceed` (`plugins/temperspec-tgraph/tests/test_parallel_reading.py` lines 892-1012).

### F7 The run's records are in the main checkout's state root, and no unit is told where `supported`

The engine appends a run's records to `runs/<workflow>/<task id>/run.jsonl` under the state root, which is `<main checkout>/.tempergraph/` found from git's common directory (`plugins/tempergraph/engine/src/tempergraph/store/layout.py` lines 37-59; `plugins/tempergraph/engine/src/tempergraph/run/log.py` lines 116-125). The callable of a script is given neither the state root nor the main checkout (`nodes.py` lines 1338-1346). A package could reach the records only by finding the main checkout itself, outside the workspace the run gives it, and by reading the run log directly.

### F8 A fallback takes the place of the pause and marks the unit and the run, and no answer is given `supported`

[FLX-B9](../../../tempergraph/docs/specs/flow-extensions.spec.md) says that a gate with `on_budget_spent: fallback` goes to its fallback "instead of stopping or asking", keeps the failed unit's artifacts marked `failed` and carries `degraded: true`, and FLX-B4 in the same spec says that the run finishes degraded. No person answers at a fallback, so there is no answer to tell from an acceptance, and the pause that [PRL-B16](../specs/parallel-reading.spec.md) states is not held.

## Conclusions

1. With the engine as it is, no script unit and no check of a package can tell that an answer let an item through, that its last attempt was therefore not accepted, or who answered (F1, F3, F5).
2. A package can tell only an item that holds no findings line of any attempt (F2, F6). A line the gate rejected, which is every line an item let through holds, cannot be told from an accepted one in the state a unit reads.
3. The need, stated for any workflow: a unit that follows a map reads which items of the map were let through by an answer at their pauses, and for each the caller and the decider that the engine recorded for the answer. A second workflow with a map and a pause meets the same need (EWB-B6), and nothing in it names one workflow's items (EWB-B7).
4. Until the engine meets it, a package can neither withhold nor mark a line a gate did not accept when the session left one, and a sentence it writes about an answer can say only that an answer let the subject through, with no answerer named.
5. No unit is told where the run's own records are (F7), so a package that took the need from them would read outside its workspace and depend on a file the engine does not hand to a unit; no conclusion above rests on that route.
6. A fallback on the gate of a map is no route to the need while the pause of PRL-B16 stays: it takes the place of the pause with a degraded run and records no answer (F8).

## Open questions

- Whether the engine gives it as a field of the context of scripts and checks, or as a key that a later brief takes. A person decides, in an engine task of its own.
- Whether a package may read the run log itself to learn how an item ended, and whether that log holds the verdict of an item's last attempt and the answer that let it through: the records of an item's check were read (`nodes.py` lines 1637-1642), those of its judge and of an answer were not. [EWB-B6](../../../tempergraph/docs/specs/engine-workflow-boundary.spec.md) says a need the engine does not meet becomes a mechanism the engine adds, so this note does not take that route; a person decides.
- Whether a fallback on the gate of a map marks each failed item's artifacts `failed`, and not only the unit's: the code of maps was read for an answer `proceed` and not for a fallback. The answer would change no conclusion above, because a fallback takes the place of the pause (F8).
