# discovery

## 1. Overview

Every gap is closed by a spec, a decision record or a research note in the agreed format, committed

Part of the [overview](overview.spec.md). A triage note that lists two or more rows to read (gaps, and open questions routed to the code, the documents or a source) first gets one read-only reading session for each, and the step's one writing session then closes the gaps from their findings and writes the hand-off; the criteria below judge that session's output, and the reading sessions write no document ([parallel reading](parallel-reading.spec.md)). When the run paused for the owner's answers, the step closes each owner decision of the triage note on its answer, or on its default when it has none, and says in its hand-off how each was closed ([owner questions](owner-questions.spec.md)). Each uncertainty row of the triage note that says `Blocks` or `Shapes` gets its end in the hand-off, and what the step notices beyond the task's criteria goes to the plan under `Left to the plan`, never into a behaviour (rule file `task-notes.rule.md`).

## Depends on

- `../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: the check preview and the number of calls an attempt may make (CHK-B17)
- `triage.spec.md`: what a spec states for a need, the limits, defaults and cases of the criterion the need comes from (TRI-B4)
- `../../../tempergraph/docs/specs/prompt-rendering.spec.md`: the rejection reason of a retry and the reason of a visit are sections of the rendered prompt (PRM-B5, PRM-B6)
- `parallel-reading.spec.md`: the findings of the reading sessions are claims to confirm (PRL-B12)
- `capability-list.spec.md`: the entries of the capability list (CAPL-B1)

## Does not own

- What a retry's prompt and a visit's prompt carry as the reason: `../../../tempergraph/docs/specs/prompt-rendering.spec.md`
- That a return to discovery starts no reading session: `parallel-reading.spec.md`

## 2. Behaviours

### DIS-B1 The prompt tells the session to reread what it wrote as someone who never saw the task

WHEN the discovery step is prompted THE workflow SHALL have the prompt tell the session to reread each behaviour the session wrote or edited, together with the behaviour's scenarios, its acceptance criteria and the purpose of its spec, as someone who never saw the task.

- GIVEN the discovery prompt WHEN it is read THEN it tells the session to reread each behaviour the session wrote or edited as someone who never saw the task
- GIVEN the same prompt WHEN it is read THEN it names the behaviour's scenarios, its acceptance criteria and the purpose of its spec as read together with the behaviour

### DIS-B2 The prompt tells the session to rewrite what only makes sense next to the task

WHEN the discovery step is prompted THE workflow SHALL have the prompt tell the session to rewrite what only makes sense next to the task: the old defect, a workflow, a test fixture or a reason.

- GIVEN the discovery prompt WHEN it is read THEN it tells the session to rewrite what only makes sense next to the task
- GIVEN the same prompt WHEN it is read THEN it names the old defect, a workflow, a test fixture and a reason as what only makes sense next to the task

### DIS-B3 The prompt tells the session to replace an example value copied from the task

WHEN the discovery step is prompted THE workflow SHALL have the prompt tell the session to replace each example value that only illustrates a rule and was copied from the task's criteria or from the findings of the reading sessions, in a scenario or an acceptance criterion, with an invented value on the same side of the rule's boundary, saying that the gate's judge reads a copied value as the task's case and not as the capability's rule.

- GIVEN the discovery prompt WHEN it is read THEN it tells the session to replace an example value copied from the task's criteria or from the findings of the reading sessions with an invented value on the same side of the rule's boundary
- GIVEN the same prompt WHEN it is read THEN it names a scenario and an acceptance criterion as the places where the value is replaced
- GIVEN the same prompt WHEN it is read THEN it says that the gate's judge reads a copied value as the task's case and not as the capability's rule

### DIS-B4 The prompt tells the session to keep a value the capability defines

WHEN the discovery step is prompted THE workflow SHALL have the prompt tell the session to keep, as the rule states it, each value that the capability itself defines, even when the task gives the same value: a limit, a default, a name or a fixed wording that is the rule and not an illustration of it.

- GIVEN the discovery prompt WHEN it is read THEN it tells the session that a limit, a default, a name or a fixed wording that is the rule stays as the rule states it
- GIVEN the same prompt WHEN it is read THEN it says that only a value that illustrates a rule is replaced
- GIVEN the limits and defaults of a criterion that a spec states for a need ([TRI-B4](triage.spec.md)) WHEN the discovery prompt is read THEN it tells the session to keep them

### DIS-B5 The check reports each size it measures, within its limit or over it

WHEN the discovery check measures a spec, a behaviour sentence or a decision record that the session wrote or edited THE discovery check SHALL report each measured figure, its unit, its limit and the word `within` when the figure is not above the limit or `over` when it is, in a finding of the criterion that holds the limit.

- GIVEN a spec of 380 lines and 21,004 bytes WHEN the session calls the check preview (CHK-B17) THEN the preview lists a passing `ts-dis-budget` line for the spec that reports 380 lines `within` 400 and 21,004 bytes `within` 30,720
- GIVEN a spec of 412 lines and 21,004 bytes WHEN the discovery check runs THEN its `ts-dis-budget` finding fails and reports 412 lines `over` 400 and 21,004 bytes `within` 30,720
- GIVEN a behaviour sentence of 501 characters WHEN the discovery check runs THEN its `ts-dis-wording` finding is a lead for the judge and no failure, and reports 501 characters `over` 500

### DIS-B6 The prompt tells the session to spend a call only where it adds a fact

WHEN the discovery step is prompted THE workflow SHALL have the prompt tell the session to spend a call only where it adds a fact, saying that every call replays the whole context, so a call that adds no fact costs as much as one that does.

- GIVEN the discovery prompt WHEN it is read THEN it tells the session to read a file by the one range it needs and not in adjacent slices
- GIVEN the same prompt WHEN it is read THEN it tells the session to make the changes it knows for a file in one edit and not in a run of one-line edits
- GIVEN the same prompt WHEN it is read THEN it tells the session to leave measuring a limit to the check, which reports every size (DIS-B5)

### DIS-B7 The prompt tells the session to write a gap's documents once that gap is read

WHEN the discovery step is prompted THE workflow SHALL have the prompt tell the session to write the documents that close a gap as soon as that gap and each gap it depends on (DIS-B8) have been read, and before it reads any other gap.

- GIVEN the discovery prompt WHEN it is read THEN it tells the session to write the documents that close a gap as soon as that gap has been read
- GIVEN the same prompt WHEN it is read THEN it tells the session to read no other gap before it writes those documents, apart from the gaps the written gap depends on

### DIS-B8 The prompt tells the session to read a gap together with the gaps it depends on

WHEN the discovery step is prompted THE workflow SHALL have the prompt tell the session that a gap depends on another when the documents that close it need a behaviour, a term or a limit that the other's documents define or change, and to read such a gap together with each gap it depends on before it writes the documents of any of them.

- GIVEN the discovery prompt WHEN it is read THEN it says that a gap depends on another when the documents that close it need a behaviour, a term or a limit that the other gap's documents define or change
- GIVEN the same prompt WHEN it is read THEN it tells the session to read a gap together with each gap it depends on before it writes the documents of any of them

### DIS-B9 The prompt tells the session to confirm a finding at the place it cites

WHEN the discovery step is prompted with the findings of the reading sessions (PRL-B12) THE workflow SHALL have the prompt tell the session to confirm each finding by reading the place it cites, and to read further in that gap's documents and code only where the place leaves the gap unanswered.

- GIVEN the discovery prompt WHEN it is read THEN it tells the session to confirm a finding by reading the file, with the line range or the id, that the finding cites
- GIVEN the same prompt WHEN it is read THEN it tells the session to read further in the gap's documents and code only where the cited place leaves the gap unanswered

### DIS-B10 The prompt tells a later attempt to start from the reason and the documents already written

WHEN a discovery step is prompted, in its full visit or in its short visit, THE workflow SHALL have the prompt tell the session that, when the prompt carries the rejection reason of a retry or the reason of the visit (PRM-B5, PRM-B6), it starts from that reason, the hand-off and the documents the hand-off lists, and mends in place each place the reason names.

- GIVEN a discovery prompt WHEN it is read THEN it tells the session that, when the prompt carries the rejection reason of a retry or the reason of the visit, it starts from that reason, the hand-off and the documents the hand-off lists
- GIVEN the same prompt WHEN it is read THEN it tells the session to mend each place the reason names in the document that holds it
- GIVEN the same prompt WHEN it is read THEN it tells the session that a prompt carrying neither reason starts from the triage note

### DIS-B11 The prompt tells a later attempt to read only what a failing finding needs

WHEN a discovery step is prompted, in its full visit or in its short visit, THE workflow SHALL have the prompt tell the session that, when the prompt carries the rejection reason of a retry or the reason of the visit, it reads beyond the places the reason names only what a failing finding needs, and reads no gap that no failing finding names by its id or by a document that closes it.

- GIVEN a discovery prompt WHEN it is read THEN it tells the session that, when the prompt carries such a reason, it opens a document or code beyond the named places only for what a failing finding needs, and only by the line ranges needed
- GIVEN the same prompt WHEN it is read THEN it tells the session to read the documents and the code of no gap that no failing finding names by its id or by a document that closes it
- GIVEN the same prompt WHEN it is read THEN the reads it limits include no rule file: the session opens the rule files as on any visit

### DIS-B12 The prompt tells the session how to find a capability in the capability list

WHEN the discovery step is prompted THE workflow SHALL have the prompt tell the session to find a capability by searching the capability list for a word of its name or for the path of its spec, and to read only the lines of the entries found.

- GIVEN the discovery prompt WHEN it is read THEN it tells the session to search the capability list for a word of the capability's name or for the path of its spec, both of which an entry holds (CAPL-B1)
- GIVEN the same prompt WHEN it is read THEN it tells the session to read only the lines of the entries found and not to open the whole list

### DIS-B13 The prompt tells the session where the hand-off's form is

WHEN a discovery step is prompted, in its full visit or in its short visit, THE workflow SHALL have the prompt tell the session to take the hand-off's form from the hand-off part of the task-notes rule, or from the hand-off template when the repository holds one, and to open no other task's hand-off for it.

- GIVEN a discovery prompt WHEN it is read THEN it names the hand-off part of the task-notes rule, and the hand-off template when the repository holds one, as where the form of the hand-off is
- GIVEN the same prompt WHEN it is read THEN it tells the session to open no other task's hand-off to learn the form

### DIS-B14 The prompt or its rule files state each limit and literal form the gate's check applies

WHEN a discovery prompt is rendered THE workflow SHALL state, in the prompt or in a rule file it names, each size, count, fixed word and literal line form that the check of its visit's gate applies to the documents and the hand-off, with the value or the words that check uses.

- GIVEN the full visit's prompt and the rule files it names WHEN they are read THEN they state the lines and the bytes of a spec, the characters of a behaviour sentence and the bytes of a decision record, each with the limit the check measures it against
- GIVEN the same texts WHEN they are read THEN they state each word the check flags in a line of a spec and each word it refuses at the start of a new spec's file name
- GIVEN a discovery prompt and the rule files it names WHEN they are read THEN they state the headings of the hand-off in their order, the words that say how an uncertainty ended and the form of a reading-list item, and the short visit's prompt also the number of items its reading list may hold

## 3. Acceptance criteria of the behaviours

- DIS-AC1 (DIS-B1): The discovery prompt tells the session to reread each behaviour the session wrote or edited, together with the behaviour's scenarios, its acceptance criteria and the purpose of its spec, as someone who never saw the task
- DIS-AC2 (DIS-B2): The discovery prompt tells the session to rewrite what only makes sense next to the task, and names the old defect, a workflow, a test fixture and a reason as what only makes sense next to the task
- DIS-AC3 (DIS-B3): The discovery prompt tells the session to replace, in a scenario or an acceptance criterion, each example value copied from the task's criteria or from the findings of the reading sessions with an invented value on the same side of the rule's boundary, and says that the gate's judge reads a copied value as the task's case and not as the capability's rule
- DIS-AC4 (DIS-B4): The discovery prompt tells the session to keep each value the capability itself defines (a limit, a default, a name or a fixed wording that is the rule and not an illustration of it) as the rule states it, says that only a value that illustrates a rule is replaced, and keeps the limits and defaults that a spec states for a need ([TRI-B4](triage.spec.md))
- DIS-AC5 (DIS-B5): The discovery check run on a fixture spec of exactly 400 lines and 30,720 bytes gives one passing `ts-dis-budget` finding that names the spec and reports its lines and its bytes, each with its unit, its limit and the word `within`, and run on a fixture spec of 401 lines and 30,000 bytes gives one failing `ts-dis-budget` finding that reports 401 lines `over` 400 and 30,000 bytes `within` 30,720
- DIS-AC6 (DIS-B5): The discovery check run on a fixture spec whose added behaviour sentences have 500 and 501 characters gives a passing `ts-dis-wording` finding for the first that reports 500 characters `within` 500 and a lead for the second that reports 501 characters `over` 500, and neither finding fails the check
- DIS-AC7 (DIS-B5): The discovery check run on a fixture decision record of 10,240 bytes and on one of 10,241 bytes, each created by the run, gives a passing `ts-dis-adrlead` finding for the first that reports 10,240 bytes `within` its limit of 10,240 bytes (about 10 KB) and a lead for the second that reports 10,241 bytes `over` that limit, and neither finding fails the check
- DIS-AC8 (DIS-B6): The discovery prompt tells the session to spend a call only where it adds a fact, to read a file by the one range it needs and not in adjacent slices, to make the changes it knows for a file in one edit and not in a run of one-line edits, and to leave measuring a limit to the check, which reports every size
- DIS-AC9 (DIS-B6): The discovery prompt says that every call replays the whole context, so a call that adds no fact costs as much as one that does
- DIS-AC10 (DIS-B7): The discovery prompt tells the session to write the documents that close a gap as soon as that gap has been read, and to read no other gap before it writes them, apart from the gaps the written gap depends on
- DIS-AC11 (DIS-B8): The discovery prompt says that a gap depends on another when the documents that close it need a behaviour, a term or a limit that the other gap's documents define or change, and tells the session to read a gap together with each gap it depends on before it writes the documents of any of them
- DIS-AC12 (DIS-B9): The discovery prompt tells the session to confirm a finding of a reading session by reading the file, with the line range or the id, that the finding cites, and to read further in the gap's documents and code only where the cited place leaves the gap unanswered
- DIS-AC13 (DIS-B10): Each discovery prompt tells the session that, when the prompt carries the rejection reason of a retry or the reason of the visit, it starts from that reason, the hand-off and the documents the hand-off lists and mends each place the reason names in the document that holds it, and that a prompt carrying neither reason starts from the triage note
- DIS-AC14 (DIS-B11): Each discovery prompt tells the session that, when the prompt carries the rejection reason of a retry or the reason of the visit, it opens a document or code beyond the named places only for what a failing finding needs and only by the line ranges needed, reads the documents and the code of no gap that no failing finding names by its id or by a document that closes it, and opens the rule files as on any visit
- DIS-AC15 (DIS-B12): The discovery prompt tells the session to search the capability list for a word of the capability's name or for the path of its spec, and to read only the lines of the entries found and not the whole list
- DIS-AC16 (DIS-B13): Each discovery prompt names the hand-off part of the task-notes rule, and the hand-off template when the repository holds one, as where the form of the hand-off is, and tells the session to open no other task's hand-off to learn it
- DIS-AC17 (DIS-B14): The discovery prompt and the rule files it names state the lines and the bytes of a spec, the characters of a behaviour sentence and the bytes of a decision record with the limit of each, each word the check flags in a line of a spec or refuses at the start of a new spec's file name, the headings of the hand-off in their order, the words that say how an uncertainty ended and the form of a reading-list item, and the prompt of the short visit also states the number of items its reading list may hold
- DIS-AC18 (DIS-B14): Each number that a discovery prompt states as a size or count of its gate's check equals the value the check applies, so that changing either the number in the prompt or the value in the check makes a comparison of the two fail

## 6. Acceptance criteria

- [ ] ts-dis-form Every spec the discovery step wrote passes the spec rule's structure check
- [ ] ts-dis-budget Every spec the discovery step wrote is within the repository's spec budget: at most 400 lines and at most 30 KB (30,720 bytes)
- [ ] ts-dis-names Every document the discovery step created carries its type suffix in its file name
- [ ] ts-dis-links Every id that a document of the discovery step links to resolves to exactly one definition
- [ ] ts-dis-ruleread Each rule file the discovery prompt names (spec.rule.md, extraction.rule.md, decision.rule.md, research.rule.md, task-notes.rule.md, documents.rule.md) that the repository holds under .claude/rules/temperspec/ is opened with the read tool in the session
- [ ] ts-dis-commit Every file the discovery step changed is committed
- [ ] ts-dis-gaps Every gap in the triage note is closed by a document the hand-off names
- [ ] ts-dis-behaviour Every behaviour the discovery step wrote states an observable result with no internal name
- [ ] ts-dis-named No line the discovery step added to a spec outside a workflow package names that package or its workflow
- [ ] ts-dis-literal Every line the discovery step added to a spec in words that tie it to the task is reported to the judge as a lead
- [ ] ts-dis-wording A behaviour sentence over 500 characters, a word two readers could measure differently or a placeholder that discovery put into a spec reaches the judge as a lead
- [ ] ts-dis-specname A spec created in discovery is named for its capability: no task id, issue number or leading work verb in its file name, no task id or issue number in its title
- [ ] ts-dis-depends A spec that discovery edited and lists under `Depends on` a spec that none of its behaviours or criteria links reaches the judge as a lead
- [ ] ts-dis-adrform Every decision record the discovery step created, or changed when the base branch does not hold it as accepted (ABH-B9), has every section of the decision rule, filled: a `Current state` whose every sentence cites a path, a link or an id, constraints that name their source, at least two options each with how it works, a rationale that answers every force by its id, risks with what limits them and how they are noticed, and assumptions with what they cost if wrong
- [ ] ts-dis-adrbody The discovery check fails a change to a decision record that the base branch holds as accepted (ABH-B9) other than the decision rule's pointer line, a rewrite to the form of the decision rule included, with a finding that names the record and says its body is not edited
- [ ] ts-dis-adrlead A decision record the discovery step created, or changed when the base branch does not hold it as accepted (ABH-B9), that is over about 10 KB, or whose `Revisit when` names nothing observable, reaches the judge as a lead
- [ ] ts-dis-adrspecs The discovery check fails a run that wrote a decision record replacing another record (ABH-B19) when a spec of the workspace names the replaced record by its path in a link or a code span, or when a spec that named it on the base branch does not name the replacing record, with a finding that names the spec, the replaced record and the replacing record (ABH-B21)
- [ ] ts-dis-adrpair Each pair of decision records of the workspace, neither of which another record replaces, in which one names the other by its path in a link, a code span or a pointer line without the two standing beside each other (ABH-B18), reaches the judge as a lead that names both paths and the harm, two records that may disagree, each read without the other, when one of the two is a record that the run added or changed, or one that a spec added or changed in the run names, while a pair among records the run left alone is not reported in that run, and the lead fails no gate, spends no retry and pauses no run
- [ ] ts-dis-adrunread A decision record of the workspace that the discovery check cannot read reaches the judge as a lead that names the record as not read, and the check puts that record in no pair (ts-dis-adrpair)
- [ ] ts-dis-general Every behaviour written or edited in discovery states a general rule of its capability that reads true to someone who never saw the task and can be read only one way
- [ ] ts-dis-scope No document the discovery step wrote covers a concept outside the task's gaps
- [ ] ts-dis-reading The hand-off of a task that goes on to a plan has a reading list with one item for each file the plan will need, naming an existing file, the line ranges or ids that matter and one line on why
- [ ] ts-dis-uncertain Every open question of the triage note that blocks or shapes the change has one line under the hand-off's Uncertainties closed that says how it ended: answered with where it was read, the owner's answer, or, for a question the owner did not answer, an assumption with what it costs if wrong
- [ ] ts-dis-answered A line under `Decisions` or `Uncertainties closed` of the hand-off that says `Assumed:` or `default taken` for a question the owner answered, or says `answered` or `Owner:` with an option other than the owner's, fails the discovery check with a finding that names the question, and the same lines for a question the owner did not answer do not fail it (OWQ-B12, OWQ-B13)
- [ ] ts-dis-architectural The hand-off of a task whose triage note lists architectural behaviours has a section `Architectural behaviours` with the state of each listed id, and the discovery check fails a hand-off with no line for a listed id (ABH-B13, ABH-B14)
- [ ] ts-dis-conflict Each owner decision about a conflict is closed in the hand-off as the architectural behaviours spec states (ABH-B11, ABH-B12)

## 7. Package facts

- [ ] ts-dis-over A spec over the budget in lines or in bytes fails the discovery check with a finding, carried to the next discovery attempt, that names the spec with its figure over the budget and says to split the spec by capability
- [ ] ts-dis-adrpointer The discovery check passes a decision record that the base branch holds as accepted (ABH-B9) when the step changed it only by the decision rule's pointer line, one line that names a spec or a decision record by its path, directly under its title or directly under a pointer line that the record already holds, whatever form its body has
- [ ] ts-dis-narrow Every discovery prompt tells the session to search for ids and names, to read the line ranges it needs instead of whole files, and to stop reading once each gap has its answer
- [ ] ts-dis-preview The engine's check preview is declared on the discovery step, and the discovery prompt tells the session to call it after its last document and the hand-off are written, and to end when the preview lists no failing finding or says that its limit for the attempt is reached (CHK-B17)
- [ ] ts-dis-calls The discovery prompt tells the session that the engine allows the preview only a few calls in an attempt (CHK-B17); that a call made before the hand-off exists lists only the missing hand-off and still counts as a call, so the first call follows the last document and the hand-off (ts-dis-preview); that every failing finding of a call is mended before the next call; and that no call checks an edit made after the last call, so after it the session edits only to mend a finding that call listed, a mend including what it makes stale in the hand-off
- [ ] ts-dis-previewed A preview of the discovery gate's check lists each failing finding with the criterion, place and fix that the gate's check gives for the same files: the hand-off `<task id>.handoff.md` beside the triage note plus the run's changed documents, committed or not (CHK-B17)
- [ ] ts-dis-pending A preview of the discovery gate's check lists no failure for what only the end of the session settles: the commit that follows the session, the path of the hand-off that the session has not handed over yet, and a criterion that needs the record of the finished session, so that a workspace which the gate's check passes gets no failing finding from the preview (CHK-B25, SRC-B8)
- [ ] ts-dis-gate The discovery gate's check grades each criterion of the gate with the severity and the verifier the package declares for it, whether or not the session called the preview (CHK-B17)
- [ ] ts-dis-mended A discovery attempt whose session mended each failing finding its preview listed passes the discovery gate's check, so that no retry session follows the check, and an attempt whose session left a failing finding in place fails the check with that finding
