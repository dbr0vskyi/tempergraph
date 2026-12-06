---
task: q7b
complexity: complex
status: planned
specs: [plugins/temperspec-tgraph/docs/specs/unread-subjects.spec.md, plugins/temperspec-tgraph/docs/specs/parallel-reading.spec.md, plugins/temperspec-tgraph/docs/specs/pull-request-description.spec.md, plugins/temperspec-tgraph/docs/specs/discovery.spec.md, plugins/temperspec-tgraph/docs/specs/setup.spec.md]
---

# Plan: an unread reading subject is named, accounted for and checked

## 0. Hand-off

- Triage note: `docs/tasks/q7b.triage.md`
- Hand-off: `docs/tasks/q7b.handoff.md`
- Specs read: `plugins/temperspec-tgraph/docs/specs/unread-subjects.spec.md` (URS-B1 to URS-B3, URS-AC1 to URS-AC4), `plugins/temperspec-tgraph/docs/specs/parallel-reading.spec.md` (PRL-B11, PRL-B16 to PRL-B19, PRL-AC16 to PRL-AC21), `plugins/temperspec-tgraph/docs/specs/pull-request-description.spec.md` (PRD-B10, PRD-B11, PRD-AC11), `plugins/temperspec-tgraph/docs/specs/discovery.spec.md` (`ts-dis-unread`), `plugins/temperspec-tgraph/docs/specs/setup.spec.md` (`ts-set-unread`)
- Also read, from the hand-off's list: the research note `plugins/temperspec-tgraph/docs/research/how-a-later-unit-reads-how-a-map-item-ended.rsrch.md`, `routing.py` (lines 140-370), `checks.py` (lines 36-50, 704-750, 1020-1060, 1370-1400, 1686-1712), `summary.py` (lines 50-210), `blueprint.json` (lines 1-215), the two prompts' unread paragraphs, `README.md` (lines 10-69), `skills/answer/SKILL.md` and `outcome.json` (line 2289).
- Extra files opened beyond the list: `tempergraph.commands.json` and `tempergraph.regenerations.json` (the declared commands, and which files a regeneration writes: `.claude/rules/temperspec/`, `docs/templates/`, stamps, `authoring.json` and the diagram get no row), `plugins/temperspec-tgraph/tests/conftest.py` and the head of `plugins/tempergraph/engine/tests/test_workflow_packages.py` (how a package's tests are run: from the package folder, against the repository's engine source).
- Why this design: the package builds everything that needs only what a unit can read. A unit reads the run's values, so the list `gap_unread` / `component_unread` is the one source for the brief, the check and the description (U6 of the hand-off). The check follows the neighbouring `_uncertain` and `_reading` checks. The description copies lines as PRD-B3 and PRD-B10 do.
- Open question Q1 of the hand-off, planned under its default (a): the engine gives no unit the verdict of an item (research note F1 to F6, conclusions 1, 2 and 4), so the package cannot tell a findings line the judge rejected from an accepted one. Criterion 4 and PRL-B19 are built as far as the package can tell: the line for a subject with no findings line, and the case of a session whose second attempt the gate accepts, which gets no unread line and no mark (third scenario of PRL-B19). The clause of PRL-B19 and PRL-AC21 for a let-through subject that left a findings line needs the mechanism the research note states for any workflow (a unit reads which items of a map were let through); the task rules out an engine change, so the code report lists that clause under Deviations as a stated need for the owner and names Q1. No row claims to build it; the test that carries PRL-AC21 proves the clauses that hold (the line for a paused subject with no findings line, the return from a code gate, the accepted second attempt) and says in its comment which clause waits for the engine.
- Open question Q2, planned under its default (a): the documents where a person reads the result are the hand-off of discovery or the setup note and the pull request description. The code step gets no unread key and the code report gains no section.
- The hand-off's "Left to the plan" lines:
  - U7 (the id the line leads with): the unread line keeps leading with the item id; for a component folder whose id differs from its folder name (`list_components` writes `my.dir` as `my-dir`) the line also gives the folder's own name, so a reader finds the folder. The check and the description match the id (R3, R2).
  - U8 (`prepare` declares `component_list` and returns it only when setup is due): no change. A run that did not set up has no setup reading session, `unread_components` reads an unreadable or absent list as `none`, and URS-AC4 proves a run with no reading session passes the setup check (R3).
  - U9 (the stale fixture and the unit name in `outcome.json`): R5 removes the fixture `component_list.json` under `evals/checks/list_components/` and rewrites the note of `outcome.json` revision 17 so that it names no unit `list_components`; the revision number and the stamps stay as they are.
  - The `Not answered` line of a rejected finding still raises the owner's question (OWQ-B11): left as it is, because the owner's answer is the better source; no requirement.
  - The new section `Unread subjects` is an optional section of the hand-off and setup note formats (R3); `HANDOFF_HEADINGS` and `SETUP_HEADINGS` keep their required headings.
  - The two checks get entries in `outcome.json` and a place in the docstrings of `discovery_check` and `setup_check` (R3). A judge criterion on whether a stated reason is acceptable is allowed and not written: the task asks only for a deterministic check.
  - The description's `Unread subjects` is not cut (PRD-B11 says each subject; a map takes at most 50 items) and sits after `Open questions` and before `The change` (R2).
  - A thread started before this change holds `gap_unread` lines in the old wording: the check and the description read only the id that leads a line (R2, R3). Two subjects let through get one line each; the list is built once after the map has joined.
  - The tests that pin the keys of `owner_questions` (`tests/test_owner_pause.py`, `tests/test_parallel_reading.py` line 1044) stay unchanged: no key is added, the mark and the instruction ride in `gap_unread`, `component_unread` and the briefs (R1, R3, R4).
- Reach items checked: `owner_questions` (`routing.py`) calls `_findings` and `unread_gaps` and keeps its keys; `test_phase_coding.py` line 628 names a judge field and not the key; `unread-components.spec.md` states no rule and stays true. Nothing there needs a row of its own beyond those in the phases.
- Hand-off for a person: no row names a file under `.claude/`. After the rule file `plugins/temperspec-tgraph/rules/task-notes.rule.md` changes, the regeneration `temperspec-rules-copy` (`python plugins/temperspec-tgraph/skills/setup/install_rules.py --update`) brings `.claude/rules/temperspec/` and `docs/templates/` along; if it does not run in the run, a person runs it.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The reading pause keeps every rule `q7` built: the existing tests pass unchanged, and a fixture run of the setup step drives the component map's `retry` (a new attempt of the paused folder alone with a fresh budget) and `stop` (the run ends with no writing session) as the gap map's runs are driven | PRL-B16, PRL-AC17, PRL-AC18 |
| R2 | AC 2 | A run that went on past a subject with no accepted finding says so where a person reads the result: the pull request description lists each such subject under `Unread subjects` with its id, the statement that an answer let the run go on without an accepted finding for it and the line the hand-off or the setup note gives it (the id and the statement only when the line is missing), and a run with no such subject has no such heading; a docs-only fixture run taken to its end shows the hand-off section and the description, with and without an unread subject | PRD-B11, PRD-AC11, URS-B1, URS-B3 |
| R3 | AC 3 | The writing step of discovery and of setup is told to give each unread subject one line, led by its id, under a section `Unread subjects` of its hand-off or setup note with the place it read it or the reason it stays unread, and no instruction when there is no unread subject; the discovery check (`ts-dis-unread`) and the setup check (`ts-set-unread`) fail naming a subject whose line is missing, names a path of no file or gives `because` and fewer than three more words, pass one whose line gives an existing path in a code span or `because` and three more words, and fail nothing in a run with no unread subject; the format of the section is stated in the task-notes rule and the two criteria have entries in the outcome file | URS-B1, URS-B2, URS-B3, URS-AC1, URS-AC2, URS-AC3, URS-AC4 |
| R4 | AC 4 | What the writing step is told about a subject is true as far as a unit can tell: the unread line of the brief for a subject with no findings line says it has no finding and that the session reads it itself (also when a plan gate or a code gate sends the run back to discovery), a session whose second attempt the gate accepts keeps its finding and gets no unread line and no mark, and the clause of PRL-B19 that needs the verdict of a map item is reported as the stated engine need in the code report (Section 0, Q1) | PRL-B17, PRL-B19, PRL-AC19, PRL-AC21 |
| R5 | AC 5 | The package's README and answering skill say that a reading item can pause, what `proceed`, `retry` and `stop` do and what `proceed` costs (the subject is named unread to the end of the run), the words "the one pause" mean the owner's pause only, the stale `list_components` fixture is removed and `outcome.json` names no unit `list_components` | PRL-B16, PRL-B17, PRL-B18, URS-B1 |

## 2. Phases

### Phase 1: The reading pause and the unread line

Goal: the setup run's `retry` and `stop` at a paused component folder are driven by tests, and the unread line of the brief is worded for a reader (the id and the folder's own name), true for a subject with no findings line and absent for a session whose second attempt the gate accepts.
Weight: light

### Phase 2: The account and its check

Goal: the discovery and the setup brief tell the writing step to account for each unread subject under `Unread subjects`, the section's format is stated in the task-notes rule, and the two checks fail a subject left out and pass one accounted for, with their entries in the outcome file.
Weight: medium

### Phase 3: The result names the subject

Goal: the pull request description lists each unread subject under `Unread subjects` with its statement and the line the writing step gave it, and a docs-only fixture run taken to its end shows the section in the hand-off and in the description, and nothing new in a run with no unread subject.
Weight: light

### Phase 4: Documents and the stale fixture

Goal: the README, the answering skill and the task skill name the reading pause, the three answers and the cost of `proceed`, and the stale fixture and the removed unit's name in the outcome file are gone.
Weight: light

## 3. Verification

- `cd plugins/temperspec-tgraph && python -m pytest tests`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_workflow_packages.py`
- `ruff check plugins/temperspec-tgraph/workflow plugins/temperspec-tgraph/tests`

The expand step writes the proof table: one row for each of AC 1 to AC 5, with the test file of a `test` row and the command above that runs it. The test that carries PRL-AC21 (AC 4) proves its clauses that a package can drive and states in its comment which clause waits for the engine (Section 0).

## 4. Docs to update

- `plugins/temperspec-tgraph/README.md`: the rows and the list that call the owner's pause "the one pause" never say that a reading item can pause, what the three answers do or what `proceed` costs
- `plugins/temperspec-tgraph/skills/answer/SKILL.md`: says a run "pauses once, after triage and before discovery" and walks the owner's questions only; it names no reading pause or the answers `proceed`, `retry` and `stop`
- `plugins/temperspec-tgraph/skills/task/SKILL.md`: words the conversation values as "one pause" and "no pause" and never mentions the pause of a reading session
- `plugins/temperspec-tgraph/rules/task-notes.rule.md`: the Hand-off and Setup note formats gain the optional section `Unread subjects`
- `plugins/temperspec-tgraph/outcome.json`: the note of revision 17 names the removed unit `list_components`, and `ts-dis-unread` and `ts-set-unread` need entries (the revision number, stamps and digests stay as they are)
