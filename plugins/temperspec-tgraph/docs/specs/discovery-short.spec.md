# discovery_short

## 1. Overview

A task whose every gap a spec already answers gets a hand-off and a reading list from a short, read-only visit, and a gap the citation does not answer goes on to the full discovery

Part of the [overview](overview.spec.md). The route after triage chooses it when the triage check has verified every `Covered by` mark; every return to discovery from a later gate goes to the full [discovery](discovery.spec.md) ([decision 0003](../adr/short-discovery-visit.adr.md)).

## Depends on

- `triage.spec.md`: what counts as a spec covering a need, the same test the short visit applies to a cited behaviour (TRI-B4)

## 2. Behaviours

### DSH-B1 The prompt tells the session that a named setting or owner answers a limit

WHEN the short discovery visit is prompted THE workflow SHALL have the prompt tell the session that a cited behaviour answers a limit that the acceptance criteria name when the behaviour states the limit or names the setting or the owner that holds it, as triage counts coverage ([TRI-B4](triage.spec.md)).

- GIVEN a cited behaviour that names the setting holding a limit the criteria name, with its default WHEN the session decides whether the behaviour answers the gap THEN the limit is answered and the gap is not marked `Not covered` for it
- GIVEN a cited behaviour that neither states a limit the criteria name nor names the setting or the owner that holds it WHEN the session decides whether the behaviour answers the gap THEN the gap is marked `Not covered` and names the limit the behaviour leaves out

## 3. Acceptance criteria of the behaviours

- DSH-AC1 (DSH-B1): The short visit's prompt tells the session that a limit the acceptance criteria name is answered when the cited behaviour states it or names the setting or the owner that holds it

## 6. Acceptance criteria

- [ ] ts-dsh-form The short visit's hand-off has each section the task-notes rule requires
- [ ] ts-dsh-cited The hand-off's `Gaps closed` names every behaviour id a gap row of the triage note cites
- [ ] ts-dsh-only The short visit's hand-off lists no changed document
- [ ] ts-dsh-settled The `settled` value is `no` exactly when a line of `Gaps closed` says `Not covered`
- [ ] ts-dsh-reading The hand-off of a settled short visit has a reading list of at most 10 items, each naming an existing file, the line ranges or ids that matter and one line on why
- [ ] ts-dsh-ruleread Each rule file the short discovery prompt names (task-notes.rule.md, documents.rule.md) that the repository holds under .claude/rules/temperspec/ is opened with the read tool in the session
- [ ] ts-dsh-commit Every file the short discovery step changed is committed
- [ ] ts-dsh-answers Every behaviour a gap row cites answers that gap's question as the task's acceptance criteria need it, or the hand-off says `Not covered` for the gap

## 7. Package facts

- [ ] ts-dsh-limit The short visit's prompt tells the session to read at most 10 files
