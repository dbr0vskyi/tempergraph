# Hand-off: vo1

## Problem

The rule files, prompts and skills of the package have no rule on where a value stands in a spec: a number is copied into several lines, a criterion copies a scenario with its sample, and a session invents a value nobody owns. The task is the writing side: the spec rule and every template generated from the rule files, the discovery, triage and short-visit prompts, and the task, extract and groom skills state each value once, by its owner, and a criterion states what a test decides. This step wrote the behaviours and criteria that the plan turns into text and tests; it wrote no rule file, prompt, skill, test or plan.

## Gaps closed

- G1: `plugins/temperspec-tgraph/docs/specs/rule-files.spec.md` (RLF-B1 to RLF-B10, RLF-AC1 to RLF-AC10): where each kind of value stands, what a criterion states, the examples and templates, and the hand-off's `Values` section
- G2: `plugins/temperspec-tgraph/docs/specs/discovery-value-handling.spec.md` (DVH-B1 to DVH-B5, DVH-AC1 to DVH-AC5): a new spec, because `plugins/temperspec-tgraph/docs/specs/discovery.spec.md` is within about 3 KB of the spec rule's byte limit and five behaviours with their criteria would pass it; its DIS-B3 and DIS-B4 stay as they are
- G3: `plugins/temperspec-tgraph/docs/specs/triage.spec.md` (TRI-B4 and TRI-AC4 changed, TRI-B6 and TRI-AC6 added)
- G4: `plugins/temperspec-tgraph/docs/specs/discovery-short.spec.md` (DSH-B1, DSH-AC1): the spec had no behaviour, so the section of behaviours and the section of their criteria are new, in the layout the spec already has
- G5: `plugins/temperspec-tgraph/docs/specs/extraction.spec.md` (EXT-B1 to EXT-B5, EXT-AC1 to EXT-AC5): the extraction rule and the extract skill
- G6: `plugins/temperspec-tgraph/docs/specs/task-skill.spec.md` (TSK-B1, TSK-B2, TSK-AC1, TSK-AC2)
- G7: `plugins/temperspec-tgraph/docs/specs/groom-skill.spec.md` (GRM-B1 to GRM-B7, GRM-AC1 to GRM-AC7)

## Uncertainties closed

- U1: Assumed: the kinds are the four that criterion 1 names plus tuning, named `defined`, `setting`, `owned elsewhere`, `illustration` and `tuning`, each defined once by RLF-B1 to RLF-B5 in `plugins/temperspec-tgraph/docs/specs/rule-files.spec.md`, and every other spec links those ids and restates none. No file fixed the names: a search of `plugins/temperspec-tgraph/prompts/`, `rules/` and `skills/` found two kinds only, in `plugins/temperspec-tgraph/prompts/discovery.md` (step 7, line 72) and DIS-B3 and DIS-B4. If wrong: the names in the rule, the prompts, the skills and their content tests are rewritten; the behaviour ids stay.
- U2: Answered: the run's question policy is the conversation setting. A question that only a person can answer and that the triage note does not list goes on with the option that changes the least of what exists under `never`, and ends blocked when it blocks planning under `blocking` and `always` (`plugins/temperspec-tgraph/docs/specs/conversation.spec.md`, Purpose and CONV-B5, lines 52-59; `plugins/temperspec-tgraph/prompts/discovery.md`, lines 88-90). DVH-B4 names that policy and restates none of it: a value with no owner that the task does not fix is such a question.
- U3: Assumed: a new optional section `Values` of the hand-off, after `Inferred behaviours`, with one line for each limit, default, name or fixed wording that a behaviour or criterion states: the value's name, its kind, and where its owner was found (a file with its lines, a behaviour id, or `none found`). It is described once, in the hand-off part of the task-notes rule (RLF-B10), and the discovery prompt tells the session to write it (DVH-B5). No check reads it: the required headings are `HANDOFF_HEADINGS` in `plugins/temperspec-tgraph/workflow/temperspec/specfmt.py` (line 26), and `headings_missing` (lines 162-171) keeps their order and lets an extra section pass. If wrong: the record moves into an existing section or gains a check; the behaviour ids stay and the rule's description and the prompt's sentence change.

## Changed documents

- `plugins/temperspec-tgraph/docs/specs/rule-files.spec.md`: new
- `plugins/temperspec-tgraph/docs/specs/discovery-value-handling.spec.md`: new
- `plugins/temperspec-tgraph/docs/specs/extraction.spec.md`: new
- `plugins/temperspec-tgraph/docs/specs/task-skill.spec.md`: new
- `plugins/temperspec-tgraph/docs/specs/groom-skill.spec.md`: new
- `plugins/temperspec-tgraph/docs/specs/triage.spec.md`: TRI-B4 (sentence and its third scenario) and TRI-AC4 changed in place so that a limit or default named by its setting or owner counts as stated; TRI-B6 and TRI-AC6 added; a `Depends on` row added
- `plugins/temperspec-tgraph/docs/specs/discovery-short.spec.md`: DSH-B1 and DSH-AC1 added with a `Depends on` section; the existing criteria and package facts are untouched
- `plugins/temperspec-tgraph/docs/specs/overview.spec.md`: the list of component specs names the five new specs (the spec rule says that edit is not collateral)
- `docs/tasks/vo1.triage.md`: one line of `Existing documents` reworded so that it names no example id that no spec defines (the link check failed on the two example ids of the spec rule's example); the criteria, the intent, the uncertainties and the gaps are untouched

## Decisions

- The triage note lists no owner decision (`Owner decisions` says `None`), so this step closed none.
- The prompt of this step carried the conversation value and the owner's answers as unfilled placeholders. Nothing here depended on either: no owner decision exists, and U1 and U3 are `Shapes` rows that an assumption closes under every conversation value.
- The discovery prompt's value handling is a spec of its own, and `plugins/temperspec-tgraph/docs/specs/discovery.spec.md` is not edited, so the sentences that DIS-AC3 and DIS-AC4 pin stay word for word.
- The check preview lists two pairs of accepted decision records that name each other with no pointer line (`plugins/tempergraph/docs/adr/the-engine-names-no-workflow.adr.md` and `plugins/tempergraph/docs/adr/model-and-effort-per-unit.adr.md`, each with `plugins/temperspec-tgraph/docs/adr/short-discovery-visit.adr.md`). The run touches none of the three records; the pairs are listed because `plugins/temperspec-tgraph/docs/specs/discovery-short.spec.md`, which the run edits, links the short-visit record. The body of an accepted record is not edited, so no pointer line is added
- A value is written by one of five kinds: a defined value stands once in the behaviour that owns it, a setting is named with its default, a value owned elsewhere is named by its owner, an illustration stands only in a scenario, and a list of tuning values is no rule (RLF-B1 to RLF-B5).

## Architectural behaviours

- PNT-B1: met. The new specs name only the package's own specs; the rule, prompt and skill text that they ask the plan to write is to name no spec, behaviour id or folder of a repository the package is installed in, so the examples of the rule files keep invented ids and folders.

## Inferred behaviours

- EXT-B4: read in `plugins/temperspec-tgraph/skills/extract/SKILL.md` (lines 13-14): the candidate list shown before the spec is written is where the skill can show each value's owner; the task asks only that the skill write a value with its owner
- RLF-B10: the values the `Values` section covers (a limit, a default, a name or a fixed wording) are the list of DIS-B4 in `plugins/temperspec-tgraph/docs/specs/discovery.spec.md`
- DSH-B1: the limit left out is named in the `Not covered` line, as `plugins/temperspec-tgraph/prompts/discovery_short.md` (line 29) writes that line

## Values

- the five kind names (`defined`, `setting`, `owned elsewhere`, `illustration`, `tuning`): defined. Owner: none found; a search of `plugins/temperspec-tgraph/prompts/`, `rules/` and `skills/` for "tuning", "fixture value" and "sample value" gave no vocabulary; written once in RLF-B1 to RLF-B5
- `Values` (the section's name) and `none found` (its wording): defined. Owner: none found; the hand-off headings in `plugins/temperspec-tgraph/workflow/temperspec/specfmt.py` (line 26) and the hand-off template hold no such section; written once in RLF-B10
- `Not covered` (used in DSH-B1): owned elsewhere. Owner: the hand-off part of `.claude/rules/temperspec/task-notes.rule.md` (line 183)
- `limits` (the category named in TRI-B6): owned elsewhere. Owner: `.claude/rules/temperspec/task-notes.rule.md` (line 59)

## Open questions

- None

## Left to the plan

- U4: the next free id of the package's change notes of the unreleased version, and the limit the release-content rule sets on the note's line, both read at the run's base (one note for a user: specs written by a run state each value once, by the setting or spec that owns it, and their criteria state what a test decides)
- The prompt-content tests: each new or changed criterion (RLF-AC1 to RLF-AC10, DVH-AC1 to DVH-AC5, EXT-AC1 to EXT-AC5, TSK-AC1, TSK-AC2, GRM-AC1 to GRM-AC7, TRI-AC4, TRI-AC6, DSH-AC1) needs a test that carries its id, in the form of `plugins/temperspec-tgraph/tests/test_discovery_reread.py` and `plugins/temperspec-tgraph/tests/test_triage_needs.py` (a phrase matched in lower case with spacing ignored, inside the step or section that holds it)
- The pinned sentences: `plugins/temperspec-tgraph/tests/test_discovery_reread.py` finds step 7 of `plugins/temperspec-tgraph/prompts/discovery.md` by its number and matches the phrases of DIS-AC1 to DIS-AC4 in it, and `plugins/temperspec-tgraph/tests/test_triage_needs.py` finds steps 4 and 6 of `plugins/temperspec-tgraph/prompts/triage.md`; the discovery prompt also names its step 11 inside step 6. The new value text goes into existing steps or as sub-items without renumbering, and the matched phrases stay word for word
- Which examples of the rule files carry a sample value: the spec rule's example (the idle limit in its sentence and the copied criterion), the triage example in `plugins/temperspec-tgraph/rules/task-notes.rule.md` (a number in the criterion and in the owner options), and the plan example in `plugins/temperspec-tgraph/rules/plan.rule.md` (lines 34, 45 and 46: the idle limit stated in a requirement row and repeated in a test row and a code row); the examples of `decision.rule.md` and `research.rule.md` that I read hold no number, and the plan confirms the hand-off, code-report and setup examples
- `python plugins/temperspec-tgraph/skills/setup/install_rules.py --update` refreshes `.claude/rules/temperspec/` and `docs/templates/` after the rule files change, and `plugins/temperspec-tgraph/workflow/temperspec/routing.py` (line 564) installs the same templates at prepare
- `plugins/temperspec-tgraph/tests/test_discovery_limits.py` (lines 111-114) reads the flagged-word list in `spec.rule.md`: the words stay
- A check that reads `Values`, the judge's criterion and its calibration cases are out of the task's scope; the hand-off template's `Values` example is generated from the rule
- Empty and first-time states: a run whose documents state no limit, default, name or fixed wording writes no `Values` section (RLF-B10); a repository with no code gives the owner search specs and configuration only
- Two runs that each add a value with no owner may name it differently; no behaviour settles this and the later run finds the earlier name as an owner
- Whether the setup note's `Evidence` table or the extract skill's evidence note records the file and lines where a value's owner was read (EXT-B1): the plan chooses the place, the spec states only that the evidence names it
- Where in the groom skill's steps the question about rule and tuning values sits (GRM-B7): before the first-pass report and the edits; the wording is the plan's
- The triage prompt's scan (step 5) and the rule's `limits` category at `plugins/temperspec-tgraph/rules/task-notes.rule.md` (line 59) are the two places TRI-B6 may be carried; the plan picks one or both

## Reach

- `plugins/temperspec-tgraph/skills/setup/install_rules.py` (lines 30-37): applies `rule_templates` to every rule file, so a changed example changes its template
- `plugins/temperspec-tgraph/workflow/temperspec/specfmt.py` (lines 26, 133-145, 162-171): the hand-off headings, the template generator and the heading order check
- `plugins/temperspec-tgraph/workflow/temperspec/routing.py` (line 564): prepare generates the templates from the rule files
- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 1307, 1701-1733, 2077, 2127): the checks that read the hand-off's headings and `Uncertainties closed`
- `plugins/temperspec-tgraph/tests/test_project_note.py` (line 178), `plugins/temperspec-tgraph/tests/test_temperspec.py` (line 590) and `plugins/temperspec-tgraph/tests/test_decision_format.py` (line 103): read the templates generated from the rule files
- `plugins/temperspec-tgraph/judges/discovery.md` (line 13, from a reading session's finding, not opened here): the judge brief that checks `Inferred behaviours` against their source

## Reading list

- `plugins/temperspec-tgraph/docs/specs/rule-files.spec.md` (RLF-B1 to RLF-B10, RLF-AC1 to RLF-AC10): what the spec rule, the examples, the templates and the hand-off part of the task-notes rule must say
- `plugins/temperspec-tgraph/docs/specs/discovery-value-handling.spec.md` (DVH-B1 to DVH-B5): what the discovery prompt tells the session about each value
- `plugins/temperspec-tgraph/docs/specs/extraction.spec.md` (EXT-B1 to EXT-B5): what the extraction rule and the extract skill say about values
- `plugins/temperspec-tgraph/docs/specs/task-skill.spec.md` (TSK-B1, TSK-B2): what the task skill asks about each number and shows
- `plugins/temperspec-tgraph/docs/specs/groom-skill.spec.md` (GRM-B1 to GRM-B7): what the groom skill finds and the order it works in
- `plugins/temperspec-tgraph/docs/specs/triage.spec.md` (TRI-B4, TRI-B6, TRI-AC4, TRI-AC6): the coverage sentence and the limits category question
- `plugins/temperspec-tgraph/docs/specs/discovery-short.spec.md` (DSH-B1, DSH-AC1): the short visit's coverage sentence
- `plugins/temperspec-tgraph/docs/specs/discovery.spec.md` (DIS-B3, DIS-B4, DIS-AC3, DIS-AC4, DIS-B14): the pinned sentences and the limits the prompt states for the gate's check
- `plugins/temperspec-tgraph/docs/specs/conversation.spec.md` (CONV-B5): the question policy a value with no owner is asked under
- `plugins/temperspec-tgraph/rules/spec.rule.md` (lines 34-44 the example, 62-67, 74-84, 86-91): the text and the example the plan rewrites
- `plugins/temperspec-tgraph/rules/task-notes.rule.md` (lines 15-53 the triage example, 59 the `limits` category, 134-189 the hand-off part): the category question and the `Values` section
- `plugins/temperspec-tgraph/rules/extraction.rule.md` (lines 16-26, 42-44, 58-60): where the value statements go
- `plugins/temperspec-tgraph/rules/plan.rule.md` (lines 34-46): the plan example that holds the idle limit
- `plugins/temperspec-tgraph/prompts/discovery.md` (steps 5 to 7 and 10, lines 70-72 and 75; the limits at lines 86-90): where the value handling goes
- `plugins/temperspec-tgraph/prompts/discovery_short.md` (step 3, line 28): the short visit's coverage sentence
- `plugins/temperspec-tgraph/prompts/triage.md` (steps 4 to 6, lines 37-46): the scan of the categories and the coverage sentence
- `plugins/temperspec-tgraph/skills/task/SKILL.md` (steps 2 and 5, lines 13-16): where the question about each number goes
- `plugins/temperspec-tgraph/skills/extract/SKILL.md` (steps 2 to 4, lines 13-15): the candidate list
- `plugins/temperspec-tgraph/skills/groom/SKILL.md` (steps 2 to 4, lines 13-15): the findings and the first pass
- `plugins/temperspec-tgraph/tests/test_discovery_reread.py` (lines 14-32, 39-57): the phrases of step 7 that stay
- `plugins/temperspec-tgraph/tests/test_triage_needs.py` (lines 16-30, 37-56): the phrases of steps 4 and 6 that stay
- `plugins/temperspec-tgraph/workflow/temperspec/specfmt.py` (lines 26, 133-145): the template generator and the hand-off headings
- `plugins/temperspec-tgraph/skills/setup/install_rules.py` (lines 30-37): the update of the installed copy
- `.claude/rules/temperspec/spec.rule.md` (lines 16-44 the example, 74-91 the rules a value and a criterion follow): the installed copy of the rules that criterion 10 brings in line
- `docs/templates/spec.template.md` (lines 1-27, the behaviour and criterion at lines 18-27): the generated template that follows the rule's example
