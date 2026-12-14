# A pause leaves out `proceed` where a map has no list to read

## Context

A map reads its list from a value that an earlier unit publishes ([MAP-B7](../specs/map-unit.spec.md)). When the gate of that unit pauses and the value is not published, `proceed` goes on to the map, which cannot read a list and stops the run with reason `map` ([MAP-B8](../specs/map-unit.spec.md)). A person who took `proceed` there ended the run with a word that says "accept and go on". The task that raised this asks that such a pause either does not offer the decision, or, where the engine cannot know that the decision ends the run, says in its payload and in the stop document what the decision leads to, and that the spec says which of the two is built and why. This record gives the why. It replaces no record.

## Current state

- A map names the source of its list as `items_from`, a unit and a key. Validation requires the unit to precede the map and to declare the key among the values it produces (`plugins/tempergraph/engine/src/tempergraph/model/validate.py`, lines 555-562; [MAP-B7](../specs/map-unit.spec.md), [MAP-B11](../specs/map-unit.spec.md)).
- At the start of a visit the map reads the pointer that the source unit published under the key and stops the run with the code `map_list_missing` when there is none, with an extractor and without one (`plugins/tempergraph/engine/src/tempergraph/run/mapping.py`, lines 57-64).
- A list that cannot be used stops the run with exit 4 and reason `map` ([MAP-B8](../specs/map-unit.spec.md); `plugins/tempergraph/engine/src/tempergraph/run/gate.py`, lines 437-439).
- The decisions of a pause are `proceed`, `retry`, one `back:<unit>` for each back target and `stop`, or `proceed`, `retry` and `stop` for an approval. They are built from the gate and the pause kind alone, with the unit's published values in reach of the same function (`plugins/tempergraph/engine/src/tempergraph/run/gate.py`, lines 265-283).
- A resume is refused by the pause kind and by the names it uses, and no check looks at whether a value is published (`plugins/tempergraph/engine/src/tempergraph/run/gate.py`, lines 548-592; [HUM-B13](../specs/gate-and-human.spec.md)).
- The stop document copies the decision words of the pause ([STD-B8](../specs/stop-document.spec.md)).
- An operator's breakpoint pauses before a unit has run and offers `proceed` and `stop` (`plugins/tempergraph/engine/src/tempergraph/run/runner.py`, lines 787-801; [HUM-B10](../specs/gate-and-human.spec.md)).
- The run skill's page on pauses tells an agent to show the decisions the payload lists and no others (`plugins/tempergraph/skills/run/references/pauses.md`, lines 41-46).

## Forces

- C1 (constraint): the rule is stated for any workflow and names none. Source: [EWB](../specs/engine-workflow-boundary.spec.md)
- C2 (constraint): every other map behaviour, and every pause of a unit that no map reads, keep their records, verdicts and budget use. Source: acceptance criterion 4 of the task
- C3 (constraint): a pause still offers the decisions that can continue the run and the one that ends it by its own word. Source: [HUM-B12](../specs/gate-and-human.spec.md)
- C4 (constraint): a pause at a unit whose published value a later map reads does not offer a decision that can only end the run with that value missing, or says what the decision leads to. Source: acceptance criterion 3 of the task
- F1: a decision that the engine knows can only end the run is not offered under a word that says "go on"
- F2: the pause is built from state it already holds, with no model and no code of a workflow run at the pause
- F3: few new fields in the payload and in the stop document, each of which has to stay true and fit the bound of the text form ([STD-B22](../specs/stop-document-bound.spec.md))
- F4: a decision that can continue the run stays offered where the engine cannot know that it will not

## Options considered

### A. Leave `proceed` out where the unit has published no value the map reads

How it works: when a gate pauses a unit that a map names as the source of its list, the engine looks at the values the unit has published, and when the one the map reads is absent the decisions lack `proceed`. The resume command and the stop document's `pause` follow, because they copy the decisions. Nothing is added to either document.
For: F1, because the known case is not offered; F2, because the lookup is the declaration and the published keys; F3, because no field is added; F4, because a published value keeps `proceed`; meets C1 to C4. Against: a person who wants to go on with no list has `stop` only, which ends the run under its own word.

### B. Keep `proceed` and state what it leads to

How it works: the payload and the stop document's `pause` gain a field that says, for each unit that a map reads, what `proceed` leads to, whether the value is published or not.
For: F4, because nothing is hidden; meets C3 and C4. Against: F1, because the pause still offers a decision that the engine knows ends the run; F3, because every pause at a source unit carries a new field that the bounded text form has to hold.

### C. Read the list at the pause and leave `proceed` out when it cannot be used

How it works: the engine runs the map's reading of the list when the pause is built and leaves `proceed` out of any pause whose list fails it.
Against: F2, because the extractor is a workflow's code and the map reads the list at the start of its own visit from the workspace as it is then, which a unit between can change, so the pause could not know what the visit will read; F4, because a list that is usable then is offered no `proceed`.

### D. Offer the decisions as the gate and the kind give them

How it works: nothing changes.
Against: breaks C4.

## Decision

We will leave `proceed` out of the decisions of a gate pause of kind `escalation`, `budget` or `approval` at a unit that a map names as the source of its list, when that unit has published no value of the name the map reads. Where the value is published, the pause offers `proceed` as before, and the stop that follows an unusable list names the value, the unit and the problem instead ([MAP-B19](../specs/map-unit.spec.md)). No statement of consequence is added to the pause.

## Decision rationale

- C1: met. The rule reads `items_from` and the unit's published keys, and names no workflow.
- C2: met. A pause where the value is published, a pause of a unit no map reads, and the visit of a map are unchanged.
- C3: met. `retry`, the back targets and `stop` stay offered.
- C4: met by its first form, for the case the engine can know; the case it cannot know is the published value whose file the map may find unusable later, where `proceed` is not a decision that can only end the run.
- F1: met for the known case.
- F2: met. The check is a lookup in the declaration and in the state the pause already reads.
- F3: met. No field is added.
- F4: met. A published value keeps `proceed`. Given up: a statement of consequence for a published value that turns out unusable. The stop that follows says it after the fact, and a later reading of a usable list runs the items ([MAP-B18](../specs/map-unit.spec.md)).

## Consequences

- A pause at a map's source unit with the value unpublished lists `retry`, the back targets and `stop`.
- The run skill's page on pauses and the guide that lists the decisions say that `proceed` can be absent there.
- A resume that names `proceed` at such a pause is not refused by this decision.

## Risks

- A route can reach a unit after the source unit and skip the map, so that `proceed` would have been valid. Limited by: the unit precedes the map on every path and its key is produced on every path into the map ([MAP-B11](../specs/map-unit.spec.md)), and `retry`, `back:<unit>` and `rewind:<unit>` still continue the run. Noticed by: a person's report of a pause at which `proceed` was needed and left out.
- A value kept from an earlier attempt counts as published, so `proceed` stays offered at a pause whose newest attempt published none. Limited by: a trip back clears the unit's values (`plugins/tempergraph/engine/src/tempergraph/run/gate.py`, lines 35-50). Noticed by: a stop with the problem `missing` after a `proceed`.

## Assumptions

- A1: nothing but the source unit publishes the value under its name, so a `proceed` that leaves it unpublished leaves it unpublished at the map. Check: `plugins/tempergraph/engine/src/tempergraph/run/mapping.py`, line 62, reads the value from the source unit's own record. If wrong: `proceed` is left out where a later unit could have made it unnecessary, and a person uses `retry`.
- A2: the three pause kinds follow an attempt of the unit, and a breakpoint pauses before it. Check: `plugins/tempergraph/engine/src/tempergraph/run/runner.py`, lines 787-801, and [HUM-B7](../specs/gate-and-human.spec.md) to [HUM-B10](../specs/gate-and-human.spec.md). If wrong: a pause before the unit lacks `proceed`, which the unit's run would have needed.

## Revisit when

Two reports of a pause at a map's source unit at which a person needed `proceed` with the value unpublished.
