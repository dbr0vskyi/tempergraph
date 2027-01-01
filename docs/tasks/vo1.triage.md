# Triage: vo1

## Task

`batch-queue/tasks/vo1-a-spec-states-each-value-once-by-its-owner-and-a-criterion-states-what-a-test-decides.md`: the writing side of issue #779. The spec rule, the prompts, the skills and the templates of the package stop teaching and producing specs with hardcoded sample values, and state each value once, by its owner.

## Acceptance criteria

1. The spec rule states where a value in a spec stands:
   - a value the capability itself defines stands once, in the behaviour that owns it, and every other line names that behaviour or the value's name;
   - a value a person can change is named as the setting, with its default;
   - a value another spec, a rule file or an outside party owns is named by that owner and not restated;
   - a value that only illustrates a rule stands only in a scenario;
   - a list of an algorithm's tuning values is not an observable rule: the behaviour states what the algorithm guarantees.
2. The spec rule states that an acceptance criterion states the property a test decides, in the behaviour's terms, and is not a copy of one of its scenarios. The test holds the numbers and takes the rule's value from its owner. A measuring tolerance belongs in the criterion a test decides with, not in the behaviour sentence.
3. The rule's own example, and every template generated from the rule files, follows criteria 1 and 2.
4. The discovery prompt has the session handle each value that a behaviour or criterion it writes or edits would state:
   - it looks for the value's owner in the repository in any language: the value in its units and the name of the concept, in code, configuration and specs;
   - it says what makes the value right, from the task's intent;
   - it writes the value by its kind;
   - a value with no owner that the task does not fix is written once, under a name, and asked of the owner as the run's question policy allows;
   - the hand-off records, for each such value, its kind and where the owner was found, in a form a judge can verify.
5. Triage still copies the task's criteria word for word. Its limits category asks, for each number, which kind it is. Triage's coverage rule (TRI-B4) and the short visit no longer count a need as uncovered because a spec names the setting or the owner of a value instead of restating the number.
6. The extraction rule and the extract skill write a limit, default or threshold read in code with its owner. A fixture value is never written as a rule. A tuning value is written only when someone outside the capability would notice a change to it.
7. The task skill has the person or agent ask, for each number in a criterion, whether it is a rule they decided, a value someone may change (name the setting), a value another part owns (name the owner), or an example. It shows how to write an example: the property first, then the example.
8. The groom skill finds and proposes fixes for:
   - a value stated in more than one spec, or in a behaviour and again in its criteria;
   - a criterion that copies a scenario;
   - an owned value restated;
   - a sample stated as the rule;
   - a tolerance or a list of tuning values in a behaviour sentence.

   It finds each value's owner before proposing an edit, grooms the owner's spec first, and asks the person which values are a rule and which are tuning.
9. Every changed prompt or skill behaviour is a spec behaviour of the package with an acceptance criterion and a prompt-content test. The sentences other behaviours pin stay word for word. This run's own new and changed spec lines follow criteria 1 and 2.
10. This repository's installed copy of the rules matches the package's (the setup skill's `install_rules.py --update`). The free check suite (`tempergraph evals run temperspec --kind check`) and `tempergraph author verify plugins/temperspec-tgraph` pass. Each spec stays within the spec rule's size limit.

## Intent

- Goal: specs written by runs, and by people using the skills, describe invariants and rules with each value stated once where its owner holds it, so that a spec does not fix a sample or restate another owner's number.
- In scope: the spec rule and the rule files' examples and generated templates; the discovery prompt (full and short visit) and the triage prompt; the task, extract and groom skills; the specs and prompt-content tests of those behaviours; the installed copy of the rules; the unreleased version's change note.
- Out of scope: the judge criterion, its calibration cases and the check leads on added lines (`vo2`); grooming existing specs of any repository; a check comparing a spec's numbers with code constants; engine code.
- Assumptions:
  - A1: the four kinds of value are those the criteria name (defined by the capability, a setting, owned by another spec, rule file or outside party, illustration), plus a tuning value. If wrong: the names in the rule, the prompts and the skills are rewritten.
  - A2: the short visit's prompt and TRI-B4 change their wording only as far as criterion 5 needs, and the sentences other behaviours pin stay as they are. If wrong: a pinned prompt test fails and the wording is redone.
  - A3: the base holds `dr1`'s changes to `prompts/discovery.md`. If wrong: pinned sentences are missing and the edit collides.
  - A4: the change note goes in the package's existing change notes of the unreleased version. If wrong: the note is moved.

## Existing documents

- `plugins/temperspec-tgraph/docs/specs/discovery.spec.md`: DIS-B3 (replace an example value copied from the task) and DIS-B4 (keep a value the capability defines) cover two kinds of value; no behaviour names an owner held elsewhere, states a value once, or records kind and owner in the hand-off
- `plugins/temperspec-tgraph/docs/specs/triage.spec.md`: TRI-B4 decides coverage by "limits, defaults and cases" of the criterion, the wording criterion 5 changes; TRI-B1 names the kinds of need; nothing about the limits category
- `plugins/temperspec-tgraph/docs/specs/discovery-short.spec.md`: only package criteria, no behaviours; says nothing about coverage by a named owner
- `plugins/temperspec-tgraph/docs/specs/project-note.spec.md`: what prepare installs of the rule files and templates (PNR-B3, PNR-B7); does not cover their content
- `plugins/temperspec-tgraph/docs/specs/package-neutrality.spec.md`: architectural, PNT-B1
- `plugins/temperspec-tgraph/rules/spec.rule.md`, `rules/extraction.rule.md`, `rules/task-notes.rule.md`: read; the spec rule's example holds the number in its behaviour sentence, its criterion copies the first scenario, and the triage template holds a number

## Architectural behaviours

- PNT-B1: meets. The rule, prompt and skill text written by this task names no repository's documents

## Uncertainties

- U1 terms: the names of the kinds of value (defined by the capability, setting, owned elsewhere, illustration, tuning) are not fixed by the task, and the prompts, skills, hand-off and groom findings must use one vocabulary. Shapes which behaviours are written and what the prompt-content tests pin. Route: docs
- U2 actors: criterion 4 says a value with no owner is asked of the owner "as the run's question policy allows"; which policy (the conversation setting, the owner questions) carries such a question is not stated. Shapes the discovery behaviour that writes the value once under a name. Route: docs
- U3 data: criterion 4 asks a hand-off form "a judge can verify" for each value's kind and owner; where it sits in the hand-off (an existing section or a new one) and its row form is not stated. Shapes the hand-off form in `task-notes.rule.md` and the checks that read it. Route: docs
- U4 life cycle: the next free id of the change notes and the limit the release-content rule sets on the line are read at the run's base. Detail of the note. Route: plan

## Gaps

- G1 spec gap: what the spec rule and the templates generated from the rule files state about where a value stands (criteria 1 to 3, 10). No spec states the content of the rule files; `project-note.spec.md` covers only their installation. Searched `.tempergraph/capabilities.md` and the package's `docs/specs/` for "rule file", "template", "spec rule": nothing on their content. Findable
- G2 spec update: discovery handles each value by owner and kind, states it once, and records kind and owner in the hand-off (criterion 4). Owner spec `plugins/temperspec-tgraph/docs/specs/discovery.spec.md`; DIS-B3 and DIS-B4 cover only illustrations and capability-defined values. Searched the spec for "owner", "setting", "once": nothing. Findable
- G3 spec update: triage asks the kind of each number in its limits category and counts a need as covered when a spec names the setting or owner (criterion 5). Owner spec `plugins/temperspec-tgraph/docs/specs/triage.spec.md`; TRI-B4 names the criterion's limits, defaults and cases. Findable
- G4 spec update: the short visit's coverage test no longer counts a need as uncovered for a named setting or owner (criterion 5). Owner spec `plugins/temperspec-tgraph/docs/specs/discovery-short.spec.md`, which has no behaviour. Searched it and `discovery.spec.md` for "covered": nothing on the short visit's prompt. Findable
- G5 spec gap: the extraction rule and the extract skill write a limit, default or threshold with its owner, never a fixture value (criterion 6). Searched the capability list and `docs/specs/` for "extraction", "extract": no spec states the extraction rule's content; only `setup.spec.md` names the file. Findable
- G6 spec gap: the task skill asks the kind of each number in a criterion and shows how to write an example (criterion 7). Searched the capability list and `docs/specs/` for "task skill", "skill": no spec of the package's skills. Findable
- G7 spec gap: the groom skill finds and proposes fixes for the value defects, owner first, asking which values are a rule (criterion 8). Searched the capability list and `docs/specs/` for "groom": nothing. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
