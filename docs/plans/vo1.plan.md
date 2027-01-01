---
task: vo1
complexity: complex
status: planned
specs: [plugins/temperspec-tgraph/docs/specs/rule-files.spec.md, plugins/temperspec-tgraph/docs/specs/discovery-value-handling.spec.md, plugins/temperspec-tgraph/docs/specs/extraction.spec.md, plugins/temperspec-tgraph/docs/specs/task-skill.spec.md, plugins/temperspec-tgraph/docs/specs/groom-skill.spec.md, plugins/temperspec-tgraph/docs/specs/triage.spec.md, plugins/temperspec-tgraph/docs/specs/discovery-short.spec.md, plugins/temperspec-tgraph/docs/specs/discovery.spec.md, plugins/temperspec-tgraph/docs/specs/conversation.spec.md]
---

# Plan: specs state each value once by its owner, and a criterion states what a test decides

## 0. Hand-off

- Triage note: `docs/tasks/vo1.triage.md`; hand-off: `docs/tasks/vo1.handoff.md`
- Specs read: the nine specs of the front matter, all under `plugins/temperspec-tgraph/docs/specs/`. Discovery wrote them; this plan edits none.
- Extra files opened beyond the hand-off's reading list, and why: `plugins/temperspec-tgraph/README.md` (lines 143-145) to see whether a document says what the skills or the rule files ask about values (it does not, so no document is listed under section 4); `plugins/temperspec-tgraph/changes/0.11.0.json` and `plugins/temperspec-tgraph/tests/test_package_facts.py` (lines 455-478) for U4; `tempergraph.commands.json` and `tempergraph.regenerations.json` for the verification commands and the regenerated files.
- Why this design: the plan is `complex` because it has four phases, and its rows touch more than ten files (four rule files, three prompts, three skills, the change notes and the new test files). The work splits by where the text lives, so that each phase is checked by its own tests: the rule files first (their examples feed the templates), then the extraction rule and the skills, then the prompts, whose pinned sentences limit the wording, then the change note and the regenerated copy. The expand step writes the rows and the proof table.

How each line left to the plan is settled (the expand step builds these into rows):

- U4: the note is one new entry `E0.11.0-22` in `plugins/temperspec-tgraph/changes/0.11.0.json` (the package's unreleased version; the last entry is `E0.11.0-21`). Its `line` is at most 25 words and 200 characters (the release-content limit the engine's `tests/test_release_content.py` holds), written for a user, and its `proof` lists the ids of the new criteria. It is covered by R10.
- The prompt-content tests: one new test file for each of RLF-AC1 to RLF-AC10, DVH-AC1 to DVH-AC5, EXT-AC1 to EXT-AC5, and one for TSK-AC1, TSK-AC2 and GRM-AC1 to GRM-AC7, in the form of `plugins/temperspec-tgraph/tests/test_discovery_reread.py` (a phrase matched in lower case with spacing ignored, inside the step or section that holds it, each phrase proved by its removal). TRI-AC4 and TRI-AC6 are proved in `plugins/temperspec-tgraph/tests/test_triage_needs.py` and DSH-AC1 in a new file for the short visit. Each test carries its criterion's id and its `AC <n>` of this task.
- The pinned sentences: the phrases of DIS-AC1 to DIS-AC4 in step 7 of `prompts/discovery.md` and of TRI-AC1 to TRI-AC5 in steps 4 and 6 of `prompts/triage.md` stay word for word. New value text goes into the existing steps as added sentences or sub-items, with no renumbering, and repeats no sentence of steps 5, 6, 7 and 11 of the discovery prompt or of steps 4 and 6 of the triage prompt (tests pin that no sentence repeats). The TRI-AC4 phrase "with the limits, defaults and cases of the criterion the need comes from" stays, and the clause that a limit or default named by its setting or owner counts as stated is added beside it.
- The examples that carry a sample value: the spec rule's example, the triage example and its owner-decision example in `rules/task-notes.rule.md`, and the plan example in `rules/plan.rule.md` (requirement, test row and code row). The hand-off, code-report and setup examples hold no rule value (line numbers and a test count are results, not values) and stay. The spec rule's example states its idle limit once, in SES-B1, as a setting with its default; its scenarios use durations relative to the limit ("longer than the idle limit", "shorter than it") and its criterion names the limit and states the property for every value of the setting, so no number of the limit stands outside the behaviour sentence (RLF-B9, RLF-AC9). The plan example and the triage example's criterion name the limit and hold no number of it; the numbers of the owner-decision options stand once, in that entry, because they are options for a value with no owner.
- The hand-off's `Values` section: described once in the hand-off part of `rules/task-notes.rule.md` after `Inferred behaviours` and before `Open questions`, with one line in its example; `HANDOFF_HEADINGS` in `workflow/temperspec/specfmt.py` is not changed (an extra section passes `headings_missing`), and no check reads the section. The discovery prompt's step 10 names it.
- Where the owner's file and lines are recorded for extraction (EXT-B1): the extraction rule's `Where the evidence goes` section says the evidence names where the owner of each limit, default or threshold was read, which covers the setup note's `Evidence` table, the hand-off's `Inferred behaviours` and the extract skill's evidence note; the extract skill's step 3 shows the owner in the candidate list and its step 5 row names it.
- The groom skill (GRM-B5 to GRM-B7): the findings join step 2; the owner is found in step 2 before step 4 proposes an edit; the owner's spec comes first in step 1, where the first group is proposed; the question which values are a rule and which tuning is asked in step 4, before the first-pass report is taken as agreed and before any edit.
- TRI-B6 is carried by both places: the `limits` category in `rules/task-notes.rule.md` and a sub-item of step 5 of the triage prompt, which the test of TRI-AC6 reads. The prompt's step 2 (copy word for word) is unchanged.
- The flagged-word list in `rules/spec.rule.md` (read by `tests/test_discovery_limits.py`) stays as it is.
- Empty and first-time states, and two runs naming one unowned value differently: no requirement covers them; the specs state no behaviour for them, and the later run finds the earlier name as an owner (DVH-B1).
- The regeneration `temperspec-rules-copy` (`python plugins/temperspec-tgraph/skills/setup/install_rules.py --update`) writes `.claude/rules/temperspec/` and `docs/templates/` after the code step. No row names those files (a session cannot write under `.claude/`), and R10 is met by that regeneration. `tempergraph evals run temperspec --kind check` and `tempergraph author verify plugins/temperspec-tgraph` are not commands the repository declares for the verification list, so the code gate and the regeneration run them.
- Tests left out of the verification list: none. Every test that carries an id of a spec this run edits (this run edits no spec), every test that reads the spec files of the package and every test that names a changed file is in the package suite, which the first command runs whole.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The spec rule states where a value stands, by its kind: a defined value once in the behaviour that owns it, a setting by its name with its default, a value owned elsewhere by its owner, an illustration only in a scenario, and a list of tuning values as no rule | RLF-B1, RLF-B2, RLF-B3, RLF-B4, RLF-B5, RLF-AC1, RLF-AC2, RLF-AC3, RLF-AC4, RLF-AC5 |
| R2 | AC 2 | The spec rule states that a criterion states the property a test decides and is no copy of a scenario, that the test holds the numbers and takes the rule's value from its owner, and that a measuring tolerance belongs in the criterion | RLF-B6, RLF-B7, RLF-B8, RLF-AC6, RLF-AC7, RLF-AC8 |
| R3 | AC 3 | The example of the spec rule, the examples of the other rule files that hold a number, and each template generated from the rule files follow R1 and R2 | RLF-B9, RLF-AC9 |
| R4 | AC 4 | The discovery prompt has the session find each value's owner, say what makes it right, write it by its kind, write a value with no owner once under a name and ask it under the conversation setting, and record each value's kind and where its owner was found in the hand-off's `Values` section, which the task-notes rule describes | DVH-B1, DVH-B2, DVH-B3, DVH-B4, DVH-B5, DVH-AC1, DVH-AC2, DVH-AC3, DVH-AC4, DVH-AC5, RLF-B10, RLF-AC10 |
| R5 | AC 5 | Triage still copies the criteria word for word and asks, in its limits category, which kind each number is; triage's coverage and the short visit count a limit or default named by its setting or owner as stated | TRI-B4, TRI-B6, TRI-AC4, TRI-AC6, DSH-B1, DSH-AC1 |
| R6 | AC 6 | The extraction rule and the extract skill write a limit, default or threshold read in code with its owner, never a fixture value, and a tuning value only when someone outside would notice a change to it | EXT-B1, EXT-B2, EXT-B3, EXT-B4, EXT-B5, EXT-AC1, EXT-AC2, EXT-AC3, EXT-AC4, EXT-AC5 |
| R7 | AC 7 | The task skill has the session ask, for each number of a criterion, whether it is a rule, a setting (name it), a value another part owns (name the owner) or an example, and shows the property first, then the example | TSK-B1, TSK-B2, TSK-AC1, TSK-AC2 |
| R8 | AC 8 | The groom skill finds and proposes fixes for a value stated outside its owner's place, a criterion that copies a scenario, a sample stated as the rule, and a tolerance or tuning list in a behaviour sentence; it finds each owner first, grooms the owner's spec first and asks which values are a rule and which tuning | GRM-B1, GRM-B2, GRM-B3, GRM-B4, GRM-B5, GRM-B6, GRM-B7, GRM-AC1, GRM-AC2, GRM-AC3, GRM-AC4, GRM-AC5, GRM-AC6, GRM-AC7 |
| R9 | AC 9 | Every changed prompt, rule or skill behaviour has a prompt-content test that carries its criterion's id, and the sentences that other behaviours pin stay word for word | DIS-AC1, DIS-AC2, DIS-AC3, DIS-AC4, TRI-AC1, TRI-AC2, TRI-AC3, TRI-AC4, TRI-AC5, RLF-AC1, DVH-AC1 |
| R10 | AC 10 | The package's change notes of the unreleased version hold one note for a user within the release-content limit, the installed copy of the rules and the templates are regenerated from the package's rule files, and the package's tests, the lint and the structure checks of the specs pass | RLF-AC9 |

## 2. Phases

### Phase 1: The spec rule and the examples of the rule files

Goal: the spec rule states where each kind of value stands and what a criterion and its test state, its example and the examples of the other rule files hold no value outside its owner, and the hand-off part of the task-notes rule describes the `Values` section and the limits category asks which kind each number is.
Weight: medium

### Phase 2: The extraction rule and the skills

Goal: the extraction rule and the extract skill write a limit, default or threshold with its owner and leave out a fixture value and an unnoticed tuning value, the task skill asks the kind of each number and shows the property first, and the groom skill finds and fixes the value defects owner first.
Weight: medium

### Phase 3: The prompts

Goal: the discovery prompt handles each value by owner and kind and records it in the hand-off, the triage prompt asks the kind of each number and counts a named setting or owner as stated, and the short visit's prompt counts the same, with every sentence that other behaviours pin unchanged.
Weight: medium

### Phase 4: The change note and the regenerated copy

Goal: the package's change notes of the unreleased version hold one note for a user about this change, and the installed copy of the rules and the templates match the package's rule files after the regeneration.
Weight: light

## 3. Verification

- `cd plugins/temperspec-tgraph && python -m pytest`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_spec_form.py tests/test_spec_budget.py tests/test_release_content.py tests/test_released_change_notes.py tests/test_repository_forms.py tests/test_workflow_packages.py`
- `ruff check plugins/temperspec-tgraph`

## 4. Docs to update

- None. The specs that state these behaviours were written by discovery; `.claude/rules/temperspec/` and `docs/templates/` are outputs of the regeneration `temperspec-rules-copy`, written after the code step.
