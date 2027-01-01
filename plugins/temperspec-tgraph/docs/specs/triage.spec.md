# triage

## 1. Overview

The triage note states the task's acceptance criteria, its intent, the questions it leaves open, the gaps in the specs, and a route that follows the gaps, the open questions and the size of the task

Part of the [overview](overview.spec.md). With any value of the conversation setting the note also sorts each gap and takes a default for each owner decision ([conversation](conversation.spec.md)); a run on `blocking` or `always` that has a question for the owner pauses once, after the reading sessions of discovery and before its writing session ([owner questions](owner-questions.spec.md)). The note's `Intent` and `Uncertainties` sections are defined in the rule file `task-notes.rule.md`; an uncertainty row that says `Blocks` or `Shapes` is read by a reading session when it is routed to the code, the documents or a source ([parallel reading](parallel-reading.spec.md)). How many rows the note lists for the reading step is part of its form, counted from the note and mended by rewriting it, as its sections and rows are, so the form criterion `ts-tri-form` holds that number and no criterion of its own does.

## Depends on

- `parallel-reading.spec.md`: the rows to read, how many the reading step takes, and how the triage check and the brief of the step hold a note to that number (PRL-B16 to PRL-B20)
- `capability-list.spec.md`: the list the triage session searches for the spec that owns a rule (CAPL-B1)
- `rule-files.spec.md`: the kinds of value that the limits category asks about (RLF-B1 to RLF-B5)

## Does not own

- What opening a file means, and how a check counts a rule file as opened: `session-record-checks.spec.md`

## 2. Behaviours

### TRI-B1 The prompt tells the session to name what each criterion needs

WHEN the triage step is prompted THE workflow SHALL have the prompt tell the session to name, for each acceptance criterion in turn, what the criterion needs of the system: a rule, a limit, a default, a name or a case that it states or implies.

- GIVEN the triage prompt WHEN it is read THEN it tells the session to take the acceptance criteria one at a time and to name what each needs of the system
- GIVEN the same prompt WHEN it is read THEN it names a rule, a limit, a default, a name and a case, each stated or implied by the criterion, as the kinds of need

### TRI-B2 The prompt tells the session to search for each need

WHEN the triage step is prompted THE workflow SHALL have the prompt tell the session to search the capability list ([CAPL-B1](capability-list.spec.md)) and the folders of specs, decision records, research notes and plans for each need, and not only for the words of the task.

- GIVEN the triage prompt WHEN it is read THEN it tells the session to search the capability list and the folders of specs, decision records, research notes and plans for each need
- GIVEN the same prompt WHEN it is read THEN it says that the search is for each need and not only for the words of the task

### TRI-B3 The prompt tells the session to open each document it lists

WHEN the triage step is prompted THE workflow SHALL have the prompt tell the session to open with the read tool each document it lists under `Existing documents`, giving as the reason that a line a search printed shows a heading and not what the document states.

- GIVEN the triage prompt WHEN it is read THEN it tells the session to open with the read tool each document it lists under `Existing documents`
- GIVEN the same prompt WHEN it is read THEN it says that a line a search printed shows a heading and not what the document states

### TRI-B4 The prompt tells the session to decide coverage from the specs it opened

WHEN the triage step is prompted THE workflow SHALL have the prompt tell the session to decide, for each need, whether a spec it opened covers the need with the limits, defaults and cases of the criterion the need comes from, a limit or a default counting as stated when the spec states the value or names the setting or the owner that holds it.

- GIVEN the triage prompt WHEN it is read THEN it tells the session to decide for each need whether a spec the session opened covers it
- GIVEN the same prompt WHEN it is read THEN it says that a need is covered only when a behaviour and an acceptance criterion of the spec state it
- GIVEN the same prompt WHEN it is read THEN it names the criterion's own limits, defaults and cases as what the spec must state for the need, and says that a limit or a default that the spec names by its setting or its owner is stated

### TRI-B5 The prompt tells the session that a gap row names only searches it ran

WHEN the triage step is prompted THE workflow SHALL have the prompt tell the session that a gap row names only a search the session ran.

- GIVEN the triage prompt WHEN it is read THEN it says that a gap row names only a search the session ran

### TRI-B6 The prompt tells the session to ask the kind of each number in the limits category

WHEN the triage step is prompted THE workflow SHALL have the prompt, or the task-notes rule it names, tell the session to ask, in the `limits` category, for each number that an acceptance criterion states, which kind of value the number is ([RLF-B1](rule-files.spec.md) to [RLF-B5](rule-files.spec.md)).

- GIVEN a criterion whose number may be a rule, a setting or an example and whose wording does not say which WHEN the session scans the `limits` category THEN the session lists an uncertainty row that asks which kind it is
- GIVEN a criterion whose wording says that a person may change its number WHEN the session scans the `limits` category THEN the session lists no uncertainty row for the kind, because the criterion answers it
- GIVEN a criterion whose number the session asks about WHEN the session writes the note THEN the criterion stands in the note word for word as the task states it

## 3. Acceptance criteria of the behaviours

- TRI-AC1 (TRI-B1): The triage prompt tells the session to take the acceptance criteria one at a time and to name what each needs of the system, and names a rule, a limit, a default, a name and a case, each stated or implied by the criterion, as the kinds of need
- TRI-AC2 (TRI-B2): The triage prompt tells the session to search the capability list and the folders of specs, decision records, research notes and plans for each need, and says that the search is for each need and not only for the words of the task
- TRI-AC3 (TRI-B3): The triage prompt tells the session to open with the read tool each document it lists under `Existing documents`, and says that a line a search printed shows a heading and not what the document states
- TRI-AC4 (TRI-B4): The triage prompt tells the session to decide for each need whether a spec the session opened covers it, says that a need is covered only when a behaviour and an acceptance criterion of the spec state it, names the criterion's own limits, defaults and cases as what the spec must state for the need, and says that a limit or a default the spec names by its setting or its owner is stated
- TRI-AC5 (TRI-B5): The triage prompt says that a gap row names only a search the session ran
- TRI-AC6 (TRI-B6): The triage prompt, or the task-notes rule it names, tells the session to ask, in the `limits` category, for each number a criterion states, which kind of value it is, and the prompt tells the session to copy each criterion as the task states it

## 6. Acceptance criteria

- [ ] ts-tri-form The triage note has each section the triage rule requires, states the task's intent (goal, in scope, out of scope, assumptions each with what it costs if wrong) and lists each open question in a row with one of the fixed categories, an impact (Blocks, Shapes or Detail) and a route (code, docs, source, owner or plan), a Detail row and no other going to plan, and holds no more rows to read than the reading step takes, whatever route the note takes (PRL-B16, PRL-B17)
- [ ] ts-tri-route The route follows the gap list and the open questions: discovery with a gap or with a question that blocks or shapes the change, plan or quick with neither, and quick also with gap rows when each is a findable `spec update` or `existing behaviour` row that names an existing spec, quick only within at most 3 acceptance criteria and the limits of `ts-code-lane` that the note's Change section shows, its `Specs:` line naming the owner spec of each gap row and no id to remove, and never on a return to triage, where a note over a limit fails naming the limit
- [ ] ts-tri-ruleread Each rule file the triage prompt names (task-notes.rule.md, documents.rule.md) that the repository holds under .claude/rules/temperspec/ is opened with the read tool in the session
- [ ] ts-tri-commit Every file the triage step changed is committed
- [ ] ts-tri-criteria Every acceptance criterion in the triage note is stated by the task
- [ ] ts-tri-gaps Every concept the task needs that no ready spec covers is listed as a gap
- [ ] ts-tri-uncertain Every question the task leaves open about its own intent that would change which behaviours are written is an uncertainty row, and no row's impact is lower than what rests on its answer
- [ ] ts-tri-covered Every gap row that says `Covered by` names a behaviour id and the id of a criterion that names that behaviour, both of one spec and each defined exactly once
- [ ] ts-tri-owner With the conversation setting `never`, `blocking` or `always`, the triage note says for every gap row whether the gap is findable or an owner decision, and its `Owner decisions` section gives each owner decision a question, two to four options, a default that is one of them and what a wrong default costs, or says `None`
- [ ] ts-tri-architectural On a repository with an architectural spec the triage note lists the architectural behaviours the task touches in a section `Architectural behaviours`, and the triage check fails a note with no such section, a list item of the section that is not in the row form and a row whose id no architectural spec defines (ABH-B1, ABH-B2, ABH-B3, ABH-B16)
- [ ] ts-tri-conflict A row that says `conflicts` names its criterion, leaves that criterion as the task states it and has an owner decision with the two options and the default that keep what exists, a criterion that conflicts with an accepted decision record has one too, and the triage check fails a `conflicts` row with no owner decision (ABH-B4 to ABH-B10)

## 7. Package facts

- [ ] ts-tri-preview The engine's check preview is declared on the triage step, and the triage prompt tells the session to call it after the note is written, to end when the preview lists no failing finding or says that its limit for the attempt is reached, and that the preview changes no verdict because the gate's check grades the note after the session (CHK-B17)
- [ ] ts-tri-previewed A preview of the triage gate's check reads the note the session wrote at `<task id>.triage.md` before it is handed over, lists each failing finding of `ts-tri-route` and of `ts-tri-form` that the gate's check gives on the same note, and lists no failure for the commit that follows the session (PRL-B18)
- [ ] ts-tri-example The triage prompt holds one worked `## Change` section whose `Specs:` line names each spec file by its path and whose `Verify:` command starts with a command the repository declares, and that section passes the quick lane's limits
- [ ] ts-tri-told The triage prompt says in one sentence how many rows to read the reading step takes and how to stay within that number without dropping an open question (PRL-B20)
