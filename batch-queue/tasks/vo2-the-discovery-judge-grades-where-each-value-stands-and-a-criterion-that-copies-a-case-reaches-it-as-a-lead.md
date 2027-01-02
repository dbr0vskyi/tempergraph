# The discovery judge grades where each value of a spec stands, and is graded on built cases before it gates; a criterion that copies a scenario, a sample or a task value reaches it as a lead

Ready once `vo1` has landed (2027-01-02), stream C (owner priority), PACKAGE (temperspec), `plugins/temperspec-tgraph` only: no engine source changes. Medium size, one run, target 40 USD.

Start note (operator, written by an agent; no decision of the owner is quoted except the owner's words about #779, as `vo1`'s request quotes them: "This is crucial and our specs quality should describe invariants, behaviors, requirements and not specific or hardcoded, narrow cases"). This request is the checking side of #779, parts 3 and 4 of the recommendation in the analysis comment on the issue. The writing side is `vo1` (its request, triage, hand-off and report are under `docs/tasks/vo1.*` and `batch-queue/tasks/vo1-*`). What `vo1` landed:
- the spec rule now says where a value stands and what a criterion states (RLF-B1 to RLF-B9);
- the hand-off has a `Values` section (RLF-B10);
- the discovery prompt finds each value's owner and writes the value by its kind (DVH-B1 to DVH-B5);
- triage, the short visit and its judge no longer count a named setting or owner as a gap;
- the extract, task and groom skills now deal with values.

`vo1` changed no criterion of the discovery gate, no line of `judges/discovery.md` and no check, so the gate is still blind to the defect. The judge's brief lists narration, workflow names and fixtures, but not where a value stands. `ts-dis-literal` matches only change words, issue references and the task id.

The analysis measured candidate leads on the lines that discovery added in one repository's runs, and over whole specs in this repository. It found three that a program can decide from the spec and the task alone, and that are precise enough to be leads. It found all three too frequent over whole specs to be failures. It did not recommend a check that compares a spec's numbers with code constants. Read the comment for the measures; none of its figures is a rule of this request.

The risk is a new false block on a value that the capability itself defines, the block that #410 was about. The cases that expect met guard against it.

The analysis called a measuring tolerance in the behaviour sentence a borderline case for the owner to label. This request departs from that: since `vo1`, RLF-B8 places a tolerance in the criterion, so the case's expectation follows RLF-B8. It stays outside the set that criterion 10 requires, and the owner may label it.

The record `steps-and-their-graders-change-apart` classes the improvement loop's proposals (PRP-B14). This request is no loop proposal. Its only prompt change is the statement of the check that DIS-B14 requires. A criterion that conflicts with an accepted decision record stops the run, naming the record.

Known to bear on it, read before the plan:
- #779 with its analysis comment: sections "What a check can decide", "The judge criterion" (seven invented example cases; they are examples, and the run may invent others) and "Recommendation";
- the package:
  - `rules/spec.rule.md`: `General rules, not cases` and `Acceptance criteria`, as `vo1` left them;
  - `docs/specs/rule-files.spec.md` (RLF-B1 to RLF-B10) and `docs/specs/discovery-value-handling.spec.md`;
  - `judges/discovery.md`;
  - `outcome.json`, the discovery gate: `ts-dis-general` with its scale and seeds, and the leads `ts-dis-literal`, `ts-dis-wording`, `ts-dis-depends` and `ts-dis-adrpair`;
  - `workflow/temperspec/checks.py`: the discovery check, the added-line reading `_added_lines` and the general-rules leads;
  - `prompts/discovery.md`: "What the gate's check applies" and steps 7 and 10;
  - `docs/specs/discovery.spec.md`: DIS-B3, DIS-B4 and DIS-B14, the criteria list and the package facts;
  - `docs/specs/gate-criteria.spec.md`;
  - `evals/calibration/discovery/` (the layout of `met-ts-dis-general` and `unmet-ts-dis-general`) and `evals/checks/discovery/`;
  - `tests/test_general_rules.py` (how a judged criterion's seeds are pinned) and `tests/test_discovery_preview_declared.py`;
- the engine:
  - `blueprint-and-scaffold.spec.md`: SCF-B19, rung 8 (the seed grading, and the author's expectation a seed case holds);
  - `built-calibration-cases.spec.md`: JCL-B27 to JCL-B30;
  - `judge-calibration.spec.md`: JCL-B16 and JCL-B17;
  - `judge-evidence.spec.md`: JEV-B10;
  - the guide `improving-workflows.guide.md`, the section on why a judge graded as it did;
  - the skill `skills/evals/SKILL.md`: what an agent may do with labels;
- the decision records `evidence-about-a-judge-counts-by-kind-and-a-person-is-optional`, `judged-criteria-carry-a-scale-and-authoring-guides-to-clarity`, `steps-and-their-graders-change-apart` and `outcome-revisions-are-grader-changes-and-verifiers-climb-a-ladder`.

## Acceptance criteria

1. The discovery gate holds a new judged blocker, `ts-dis-values`, with its line in the discovery judge's brief. It holds when every value that a behaviour or a criterion written or edited in discovery states stands where the spec rule says a value of its kind stands (RLF-B1 to RLF-B8):
   - a value the capability defines stands once, in the behaviour that owns it;
   - a setting is named with its default;
   - a value that another spec, a rule file or an outside party owns is named by that owner and not restated;
   - an illustration stands only in a scenario;
   - a measuring tolerance stands in the criterion;
   - a behaviour states what an algorithm guarantees, not its tuning values;
   - a criterion states the property a test decides, and is not a copy of one of its scenarios.

   It fails a value only for where it stands, never for being a number. A rule's own value stated once meets it, and so does a sample in a scenario. Its scale says, as every judged criterion of the package does, what met, partial and unmet look like and the evidence a met needs, in invented terms that hold no case's wording or values.
2. The texts and scales of `ts-dis-values` and `ts-dis-general` say which of the two grades where a value stands.
   - Nothing that the gate catches today stops being caught.
   - The text and scale of `ts-dis-general` lose no clause.
   - A behaviour's own value, stated once, meets both criteria.
3. The judge takes each line of the hand-off's `Values` section (RLF-B10) as a claim to verify, never as evidence. Before it grades the value, it opens the place the line names. A value whose named owner is not at that place, or whose kind the spec line does not follow, is a defect it names with its place. A hand-off with no `Values` section is no defect by itself, because RLF-B10 writes the section only when it has a line.
4. The discovery gate holds cases for the new criterion, in the layout of its existing cases. They are invented and name nothing of any repository the workflow runs on. There is one case expected not met and its twin expected met for each of:
   - a sample stated as the rule, and the setting named with its default;
   - a value restated where another spec owns it, and the value named by that owner;
   - criteria that are copies of their scenarios with the samples, and criteria that state the property;
   - a list of tuning values in a behaviour sentence, and the guarantee stated;
   - a `Values` line of the hand-off that names a place not holding the value's owner, and one that names the place that holds it.

   There is also a case expected met in which the rule's own value is stated once and no setting exists anywhere: the guard against a new false block. A case whose only value defect is a measuring tolerance in the behaviour sentence expects not met, as RLF-B8 places a tolerance in the criterion.

   A case and its twin differ only in where their values stand. Each case states its expected status and a reason that names a path of its fixture, in the form the seed grading reads (SCF-B19). That is the author's expectation, never a label or a proposed label: the run and the operator write no label, run neither `evals label` nor `evals confirm`, and ask no person to label.
5. The discovery check reports three leads, each under an id of its own that no criterion holds today (not `ts-dis-literal`). Each reads only the criterion lines that the discovery step added or changed in a spec, as the check already reads added lines; a changed line keeps its old values and is read too. A criterion line is a lead when:
   - it is a copy of a scenario of a behaviour it names (R3a in the analysis);
   - it holds a sample value: one that a scenario of a behaviour it names holds and that behaviour's sentence does not (R3b);
   - it holds a value that the task's acceptance criteria hold, as the triage note holds them (R5).

   The spec states once what counts as a value, how two values are compared and how alike a criterion and a scenario must be to count as a copy.
6. Each lead names the place (path and line) and what it matched: the scenario's place, or the task criterion by its number. Its fix is in the spec rule's terms. It fails no gate, spends no retry and pauses no run. No lead is reported for a behaviour sentence, a heading, a scenario, a line the step did not add or change, or a spec the step did not edit. The leads read only the spec and the triage note, and no code, configuration or test, so a repository in any language gets the same leads. The judge's brief names the three ids as lines to read for `ts-dis-values`: leads, not verdicts.
7. The discovery prompt's "What the gate's check applies" states what each new lead measures, with what the spec states once for it (criterion 5), as DIS-B14 requires. No other instruction of the prompt changes.
8. Tests, model-free, each failing at the run's base:
   - each lead fires on a fixture and not on its twin: a criterion that states the property, a sample only in a scenario, and a behaviour sentence that holds the task's value;
   - a changed criterion line that keeps an old sample fires, and an unchanged one does not;
   - a fixture repository that holds no Python file gets the same leads;
   - a discovery workspace that holds all three patterns passes the discovery check with a lead for each, and so does a must-pass case of the free check suite;
   - the new criterion's seeds exist, and each seed names it with its expected status, as the seeds of `ts-dis-general` are pinned.

   Every existing test stays unchanged, or its change is explained.
9. Every changed behaviour and package fact is a spec behaviour or a `Package facts` row, with an acceptance criterion and a test. This run's own new and changed spec lines follow RLF-B1 to RLF-B8. No number enters the code without a spec behaviour that names it. Ids are numbered on with each spec's own prefix, and each spec stays within the spec rule's size limit. The change to the good outcome is recorded as a revision with its origin (#779). The free check suite (`tempergraph evals run temperspec --kind check`) and `tempergraph author verify plugins/temperspec-tgraph` pass.
10. Checked once for real at the landing review, not by a step: the seed grading (`tempergraph author verify plugins/temperspec-tgraph --judge-seeds --cap <usd>`, with the cap named before it spends) grades every case of the new criterion with its stated status, both times. The tolerance case of criterion 4 is graded and reported, but is not required.
    - Until it does, the change does not land, so `ts-dis-values` gates no run before it is measured.
    - A seed of another criterion that this grading misgrades is graded at the run's base too, before it counts against the change.
    - The judge's state is reported as `tempergraph evals bar temperspec` gives it. The grading does not make the gate `accepted`: built cases stand for at most half of the known-bad evidence (JCL-B30). No person is asked to label.

The proof that each new test fails at the base is made at the landing review. No criterion asks a step to run a test at the base or to start a judge session.

Version and notes: one note in the package's change notes of the unreleased version, next free id read at the run's base, written for a user: the discovery gate now checks where each value of a spec stands, and points the judge at a criterion that repeats an example or the task's own numbers. The line stays within the limit the release-content rule sets. The stamp and the generated files are renewed by the repository's declared regeneration or by the operator at the landing, never by hand.

Verify: the package's declared command, exactly as `tempergraph.commands.json` declares it (`cd plugins/temperspec-tgraph && python -m pytest`, no added option). The test files the run adds or touches may also be run alone with `-n 0`. Also: the free check suite; `tempergraph author verify plugins/temperspec-tgraph` without `--judge-seeds`; `ruff check` on the changed Python files; `python .github/check-versions.py --base "$(git merge-base origin/main HEAD)" --head HEAD`, as CI runs it: its base is a commit of the main branch, and against the trunk a note added to the unreleased version is refused by design (RLC-B14).

## Out of scope

- The writing side: the rules, prompts and skills that `vo1` changed, apart from the check section of criterion 7.
- Grooming the existing specs of any repository.
- A lead for a value that repeats across specs (R2d in the analysis), and a form check of the hand-off's `Values` section: both optional, later.
- A check that compares a spec's numbers with code constants or settings files.
- The setup gate and the extract skill's specs.
- Scoring the gate to `accepted`, and any label of a person.
- The fix text of the existing vague-word lead.

Must not run beside: a run that edits the discovery check in `workflow/temperspec/checks.py`, `outcome.json`, `judges/discovery.md`, `prompts/discovery.md` or `evals/calibration/discovery/`. It starts from a base that holds `vo1`. The live runs `op2` and `av1` were compared at their local branch heads, because the code host holds no such refs. They change the engine plugin (`plugins/tempergraph/`: engine source, tests, specs, a guide, the operate skill), the monitor plugin's test fixtures (`op2`) and their own task notes, and no file of this package, so this run may run beside both. The package's change notes and stamp are edited by every package run, and are merged at the landing.

Likely files (under `plugins/temperspec-tgraph/`):
- `outcome.json`, `judges/discovery.md`, `workflow/temperspec/checks.py`, `prompts/discovery.md` (the check section);
- `evals/calibration/discovery/` (the new cases) and `evals/checks/discovery/must-pass/` (a case with leads);
- `docs/specs/discovery.spec.md` (the criteria list). It is close to the spec rule's size limit, so the leads and the judged criterion may need a spec of their own, linked from it;
- tests, and the change notes.
