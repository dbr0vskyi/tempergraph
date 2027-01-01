# A spec states each value once, where its owner holds it, and a criterion states the property a test decides, not a sample

Ready (2027-01-01), stream C (owner priority), PACKAGE (temperspec), `plugins/temperspec-tgraph`. Medium size, one run, target 40 USD.

Start note (operator, written by an agent). The owner filed issue #779 on 2027-01-01 and said: "This is crucial and our specs quality should describe invariants, behaviors, requirements and not specific or hardcoded, narrow cases". This request is the writing side of #779. The gate side (a judge criterion with calibration cases, and leads on added lines) is a second request, `vo2`, after this one lands. Evidence: an analysis of 38 discovery runs in one repository that uses temperspec (3,626 added spec lines) and of this repository's 289 specs; the summary is below. It found 253 added rule lines with a value: 31 % came from the task's criteria, up to 51 % were brought in by discovery itself, and 18 % were kept or moved from existing specs. Criteria that copy a scenario with its samples appear at a median of 1 per run.

## Why the rule did not hold (read each place before the plan)

1. `rules/spec.rule.md`, "General rules, not cases", says nothing about values: who owns a number, stating it once, naming a setting, or a criterion that copies a scenario.
2. The rule teaches the defect. Its example SES-B1 puts the idle time in the SHALL sentence and names no setting, and SES-AC1 is scenario 1 copied with its sample. The example is installed in every repository as the spec template, and the triage template in `rules/task-notes.rule.md` has a number in it too.
3. Triage's coverage rule (TRI-B4, `prompts/triage.md` step 6) and the short visit (`prompts/discovery_short.md`) count a need as covered only when a spec states the criterion's "limits, defaults and cases". A spec that names a setting instead of the number then reads as a gap.
4. Discovery step 7 (DIS-B3, DIS-B4, `prompts/discovery.md`) has two kinds of value: one that illustrates a rule (replaced) and one the capability itself defines (kept). It has no kind for a value another owner holds (a setting, another spec, a rule file, an outside party). It also never says to state a value once.
5. `rules/extraction.rule.md` sends extraction to "calculations, defaults, limits and retries" and never asks who owns them.
6. The task skill (`skills/task/`) says nothing about values. The operator's own requests restate limits their owners already hold, such as the spec size limit and the change note word limit.
7. This repository's specs show the pattern too: one text clip is stated in four behaviours (STD-B20, RDD-B15, EAG-B22, SSN-B7) and declared as four constants, and the spec size limit is restated in several specs.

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

Version and notes: one note in the package's change notes of the unreleased version, next free id read at the run's base, written for a user: specs written by a run state each value once, by the setting or spec that owns it, and their criteria state what a test decides instead of repeating an example. The line stays within the limit the release-content rule sets.

Verify: the package's declared command exactly as `tempergraph.commands.json` declares it (no added option); the test files the run adds or touches may also be run alone with `-n 0`; the free check suite; `author verify`; `ruff check` on changed Python files.

## Out of scope

- The judge criterion and its calibration cases, and the check leads on added lines (`vo2`, after this lands).
- Grooming the existing specs of any repository (a later change with the groom skill).
- A check that compares a spec's numbers with code constants: the analysis found it imprecise, and it flags the spec that owns a value.
- Engine code.

Must not run beside: `dr1` (it changes `prompts/discovery.md` and pins sentences there; this run starts from a base that holds `dr1`). `vo2` comes after this one.

Likely files (under `plugins/temperspec-tgraph/` unless noted):
- rules: `rules/spec.rule.md`, `rules/task-notes.rule.md`, `rules/extraction.rule.md`;
- prompts: `prompts/discovery.md`, `prompts/discovery_short.md`, `prompts/triage.md`;
- skills: `skills/task/`, `skills/extract/`, `skills/groom/`;
- the generated templates;
- specs: `docs/specs/discovery.spec.md`, `triage.spec.md` and the specs of the skills and rules, with their prompt-content tests;
- the repository's `.claude/rules/temperspec/` and `docs/templates/`;
- the change notes.
