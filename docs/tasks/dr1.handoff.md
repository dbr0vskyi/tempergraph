# Hand-off: dr1

## Problem

A discovery session reads every gap's documents and code and re-confirms each supplied finding before its first write, a retry or a send-back replays the whole procedure, and the session opens whole files (the capability list, other tasks' hand-offs, the checks' source) to learn what it needs. Discovery closes the task's four spec gaps in `discovery.spec.md`: DIS-B7 to DIS-B9 state the writing order and the confirmation of a finding at the place it cites, DIS-B10 and DIS-B11 state that a later attempt starts from its reason and the documents already written and reads only what a failing finding needs, and DIS-B12 to DIS-B14 state how the session finds a capability and the hand-off's form and where the check's limits and forms are stated. The plan turns them into the prompt edits and their tests.

## Gaps closed

- G1: `plugins/temperspec-tgraph/docs/specs/discovery.spec.md` (DIS-B7, DIS-B8, DIS-B9; criteria DIS-AC10, DIS-AC11, DIS-AC12)
- G2: `plugins/temperspec-tgraph/docs/specs/discovery.spec.md` (DIS-B10, DIS-B11; criteria DIS-AC13, DIS-AC14)
- G3: `plugins/temperspec-tgraph/docs/specs/discovery.spec.md` (DIS-B14; criteria DIS-AC17, DIS-AC18)
- G4: `plugins/temperspec-tgraph/docs/specs/discovery.spec.md` (DIS-B12, DIS-B13; criteria DIS-AC15, DIS-AC16)

## Uncertainties closed

- U1: Answered: the limits and forms the discovery check applies are the constants and parsers `discovery_check` reads: spec lines and bytes (`plugins/temperspec-tgraph/workflow/temperspec/specfmt.py` lines 13-15), decision-record bytes and headings (lines 62-64), hand-off headings (line 26), the behaviour-sentence limit, the vague words and the placeholders (`plugins/temperspec-tgraph/workflow/temperspec/checks.py` lines 1994-1997), the change words and issue references (lines 1837-1839), the words that close an uncertainty or a decision line (lines 1701-1703, 1736-1738), the words refused at the start of a new spec's file name (lines 2019-2021) and the short visit's reading-list limit (lines 2061, 2108-2114); DIS-B14 asks that the prompt or a rule file it names state each size, count, fixed word and literal form the check applies to the documents and the hand-off, and DIS-AC18 ties each number the prompt states to the check's value
- U2: Answered: `plugins/temperspec-tgraph/workflow/temperspec/specfmt.py` lines 1131-1159 write each entry of the capability list under a `## ` heading that holds the spec's path and title, then the first sentence of its Purpose and one `- ` line for each behaviour heading, so a search for a word or a path finds an entry and the next `## ` heading ends it (DIS-B12, CAPL-B1); the form of the hand-off is the hand-off part of `.claude/rules/temperspec/task-notes.rule.md` (lines 132-189), which the prompt already has the session open, and `docs/templates/hand-off.template.md`, generated from that rule (line 11 of the rule) (DIS-B13)

## Changed documents

- `plugins/temperspec-tgraph/docs/specs/discovery.spec.md`: edited: behaviours DIS-B7 to DIS-B14, criteria DIS-AC10 to DIS-AC18, three `Depends on` rows (`prompt-rendering.spec.md`, `parallel-reading.spec.md`, `capability-list.spec.md`) and a `Does not own` section with two rows (what a retry's prompt and a visit's prompt carry as the reason, owned by `prompt-rendering.spec.md`; that a return to discovery starts no reading session, owned by `parallel-reading.spec.md`); no other line changed

## Decisions

- The triage note lists no owner decision, so none is answered and none rests on a default; the conversation value and the owner's answers reached this step as unfilled placeholders, and no line of this hand-off depends on either.
- A1 holds: the rules are behaviours of `discovery.spec.md` (prefix DIS), which owns the discovery prompt's rules; no spec is created or split, and the ids run on from DIS-B6 and DIS-AC9.
- A2 holds (`plugins/temperspec-tgraph/docs/specs/parallel-reading.spec.md` lines 36-41 and 92-99): a return to discovery starts no reading session and its writing session is briefed with the same findings, so DIS-B10 and DIS-B11 govern that session through the reason of the visit and `parallel-reading.spec.md` is not edited.
- A3 holds: the three candidate changes of the task's analysis are not followed; the behaviours come from the four gaps and the task's criteria.
- DIS-B14 reads criterion 3 with the accepted record `plugins/temperspec-tgraph/docs/adr/a-step-check-counts-a-rule-file-opened-by-any-session-of-the-visit.adr.md` (line 65, no prompt carries rule text): the prompt or a rule file it names states each limit and form, so the formats stay in the rule files and the prompt adds only what they lack. No criterion conflicts with a record, so no owner decision arises.

## Architectural behaviours

- PNT-B1: met. The spec edit names only the package's own documents, and DIS-B13 has the prompt name the hand-off template with no folder path.
- EWB-B7: met. Only the package's spec is edited; no engine file or engine spec changes.

## Inferred behaviours

- DIS-B11, third scenario (the rule files are opened as on any visit): `PLN-B8` in `plugins/temperspec-tgraph/docs/specs/plan.spec.md` (lines 70-75) and the record named under Decisions (line 65); the task asks only for a limit on reading.
- DIS-B10 and DIS-B11 govern the short visit's prompt too: criterion 5 (the short prompt changes where the same rule applies) read with `plugins/temperspec-tgraph/docs/specs/discovery-short.spec.md` line 7 (a return from a later gate goes to the full discovery, so only a retry's rejection reason reaches the short prompt).
- DIS-B13, the hand-off template "when the repository holds one": `.claude/rules/temperspec/task-notes.rule.md` line 11 and `docs/templates/hand-off.template.md`.
- DIS-B14, "or in a rule file it names": the record named under Decisions (line 65).

## Open questions

- None

## Left to the plan

- U3 (Detail): how the session tells that a gap depends on another is the prompt's wording; DIS-B8 gives the meaning, and the signs a session has are a gap row that cites another gap and the documents it reads.
- U4 (Detail): the next free id in the package's changes file at the run's base; the files are `plugins/temperspec-tgraph/changes/<version>.json` (0.2.0 to 0.11.0 exist; `plugins/temperspec-tgraph/tests/test_delivery_level.py` lines 423-424 read them), the note is at most 25 words.
- Step numbers: pin tests find steps 5, 6, 7 and 11 of `prompts/discovery.md` by number and demand that no sentence repeats across them (`tests/test_discovery_reread.py` lines 14, 39-49, 79, 154-181; `tests/test_package_facts.py` line 141), so the new text goes inside a step whose pins it cannot move or in a section that is no numbered step.
- Which prompt holds which rule: DIS-B7 to DIS-B9 and DIS-B12 govern the full visit's prompt (the short visit writes only the hand-off and is given no findings); DIS-B10, DIS-B11, DIS-B13 and DIS-B14 govern both, and `discovery_short.md` keeps `read at most 10 files`, `search for ids and names`, `line ranges you need instead of whole files` and `stop reading once each gap has its answer`.
- A retry after a timeout, an infrastructure failure or a cut-off carries no failing finding, only the changed paths (`plugins/tempergraph/docs/specs/prompt-rendering.spec.md` lines 74-79): what the prompt tells such a session to start from is the prompt's wording.
- A retry or a return whose hand-off an earlier attempt never wrote has no written documents to start from: the plan words the prompt for it.
- Numbers the prompt gives as its own advice and the check does not apply (about 12 KB for one write, at most 10 files read by the short visit) stay out of DIS-AC18; the prompt writes a spec's bytes as `30,720`, so a comparing test reads numbers written with a thousands separator.
- DIS-AC18 needs a table of each number the prompt states and the constant the check holds; today `tests/test_spec_budget_and_moved_ids.py` lines 376-387 match literal strings and `tests/test_temperspec.py` line 1530 asserts `SHORT_READING_MAX == 10` on a line of its own, so no test parses the prompt's number.
- The check flags more words than `spec.rule.md` lists (the change words at `checks.py` lines 1837-1838, the vague words at lines 1995-1996), and refuses more leading verbs of a new spec's file name (line 2019); the plan states the difference in the prompt, because changing a rule file also means refreshing this repository's copy with `install_rules.py --update`.
- The check's cap of 8 findings of one kind (`checks.py` lines 1840, 1966-1987) limits what the check lists, not a document or the hand-off, so DIS-B14 leaves it out; the plan may state it where it helps.
- The hand-off template is named by its file name and no folder path: PNT-B1 keeps a package prompt from naming a repository's folders (`plugins/temperspec-tgraph/docs/specs/package-neutrality.spec.md` line 13), so the plan reads the neutrality test before it writes the name.
- DIS-B12's search: this workspace's `.tempergraph/capabilities.md` holds 302 lines that start with `## `, one for each entry, so the prompt can say to search those lines for a word or a path and read the entry up to the next one.
- No `ts-dis-*` criterion is added: the new rules are proved by prompt-content tests like DIS-AC1 to DIS-AC9, and sections 6 and 7 of `discovery.spec.md` keep the gate's and the package's criteria as they are.

## Reach

- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 1293-1324, 1701-1703, 1736-1738, 1837-1840, 1976-1985, 1994-1997, 2019-2021, 2061, 2065-2118, 2121-2143): `discovery_check`, `discovery_short_check` and the constants whose values DIS-AC18 compares and whose words DIS-AC17 lists
- `plugins/temperspec-tgraph/workflow/temperspec/specfmt.py` (lines 13-15, 26, 62-64, 112, 127, 651-665, 1131-1159, 1183-1185): the caps, the hand-off and decision headings, the reading-list parser, the capability list's entry form and the one size line every check prints
- `plugins/temperspec-tgraph/workflow/temperspec/routing.py` (lines 260, 269): where `.tempergraph/capabilities.md` is written
- Tests that read a discovery prompt and pin sentences of it (search hits, not opened): `plugins/temperspec-tgraph/tests/test_answers_in_briefs.py` (line 56), `plugins/temperspec-tgraph/tests/test_architectural_discovery.py` (line 173), `plugins/temperspec-tgraph/tests/test_architectural_triage.py` (line 320), `plugins/temperspec-tgraph/tests/test_decision_format.py` (line 109), `plugins/temperspec-tgraph/tests/test_general_rules.py` (line 125), `plugins/temperspec-tgraph/tests/test_intent_and_uncertainties.py` (line 230), `plugins/temperspec-tgraph/tests/test_spec_craft.py` (line 171), `plugins/temperspec-tgraph/tests/test_discovery_preview_declared.py` (line 21)

## Reading list

- `plugins/temperspec-tgraph/docs/specs/discovery.spec.md` (DIS-B7 to DIS-B14, DIS-AC10 to DIS-AC18): the behaviours and criteria the prompt edits and the tests implement
- `plugins/temperspec-tgraph/prompts/discovery.md` (lines 36-76): the prompt to edit; steps 5, 6, 7 and 11 are pinned by number
- `plugins/temperspec-tgraph/prompts/discovery_short.md` (lines 12-22): the short prompt that DIS-B10, DIS-B11, DIS-B13 and DIS-B14 reach
- `plugins/temperspec-tgraph/tests/test_discovery_reread.py` (lines 14-76, 79-105, 154-181): the pin pattern to copy for each new criterion and the no-repeated-sentence test over steps 5, 6, 7 and 11
- `plugins/temperspec-tgraph/tests/test_package_facts.py` (lines 17-32, 93, 119-135, 138-160): the `ts-dis-narrow`, `ts-dis-calls` and `ts-dsh-limit` pins and the spec's budget and `Depends on` test
- `plugins/temperspec-tgraph/tests/test_spec_budget_and_moved_ids.py` (lines 376-387): the existing comparison of prompt text with the check's caps
- `plugins/temperspec-tgraph/tests/test_temperspec.py` (lines 1527-1532): the short prompt's limit pin
- `plugins/temperspec-tgraph/tests/test_conversation.py` (lines 296-310): the owner-decision and budget sentences pinned in the discovery prompt
- `plugins/temperspec-tgraph/tests/test_delivery_level.py` (lines 423-424): where a test reads the package's `changes/<version>.json`
- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 1837-1840, 1994-1997, 2019-2021, 2061): the values DIS-AC18 compares and the words DIS-AC17 lists
- `plugins/temperspec-tgraph/workflow/temperspec/specfmt.py` (lines 13-15, 26, 62-64, 1131-1159): the caps, the headings and the capability list's entry form
- `plugins/temperspec-tgraph/docs/specs/plan.spec.md` (PLN-B6 to PLN-B8, PLN-AC9 to PLN-AC11): the trip-back rules of the plan prompt, a model for DIS-B10, DIS-B11 and their tests
- `plugins/temperspec-tgraph/docs/specs/parallel-reading.spec.md` (PRL-B3, PRL-B11, PRL-B12): how findings reach a return visit
- `plugins/tempergraph/docs/specs/prompt-rendering.spec.md` (PRM-B5, PRM-B6): what a retry's rejection reason and a visit's reason hold and where the prompt carries them
- `plugins/tempergraph/docs/specs/gate-and-human.spec.md` (HUM-B16): the reason of a visit holds numbered findings with criterion, place, message and fix
- `plugins/temperspec-tgraph/docs/specs/capability-list.spec.md` (CAPL-B1): what an entry of the capability list holds
- `plugins/temperspec-tgraph/docs/specs/discovery-short.spec.md` (lines 7, 22): the short visit's place and its file limit
- `plugins/temperspec-tgraph/docs/specs/package-neutrality.spec.md` (PNT-B1): what a package prompt may name
- `plugins/temperspec-tgraph/docs/adr/a-step-check-counts-a-rule-file-opened-by-any-session-of-the-visit.adr.md` (lines 57-65): the accepted record that keeps rule text out of prompts
- `.claude/rules/temperspec/task-notes.rule.md` (lines 132-189): the hand-off form that DIS-B13 points to
- `docs/templates/hand-off.template.md` (whole file): the hand-off template that DIS-B13 names
