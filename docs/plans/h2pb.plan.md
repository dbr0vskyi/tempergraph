---
task: h2pb
complexity: complex
status: planned
specs: [plugins/temperspec-tgraph/docs/specs/continued-thread.spec.md, plugins/temperspec-tgraph/docs/specs/pull-request-description.spec.md, plugins/temperspec-tgraph/docs/specs/independent-review.spec.md, plugins/temperspec-tgraph/docs/specs/judge-reading.spec.md, plugins/tempergraph/docs/specs/thread-continuation.spec.md, plugins/tempergraph/docs/specs/step-values-and-template-keys.spec.md, plugins/tempergraph/docs/specs/criteria-stay-as-stated.spec.md, plugins/tempergraph/docs/specs/run-outcome.spec.md]
---

# Plan: the package reads the adjustment of a continued thread

## 0. Hand-off

- Triage note: `docs/tasks/h2pb.triage.md`; hand-off: `docs/tasks/h2pb.handoff.md`
- Specs read: `plugins/temperspec-tgraph/docs/specs/continued-thread.spec.md` (CTD-B1 to CTD-B9, CTD-AC1 to CTD-AC8, all read in this step), `plugins/temperspec-tgraph/docs/specs/pull-request-description.spec.md` (PRD-B1, PRD-B12, PRD-B13), `plugins/temperspec-tgraph/docs/specs/independent-review.spec.md` (IRV-B8, IRV-B9, IRV-B14, IRV-B28), `plugins/tempergraph/docs/specs/step-values-and-template-keys.spec.md` (VAL-B15 to VAL-B18), `plugins/tempergraph/docs/specs/criteria-stay-as-stated.spec.md` (CRS-B5, CRS-B7). No spec is edited (triage A6): the specs state criteria 1 to 3 and IRV-B28 states the pause for any review that lists a `cannot be met` finding, whichever answer the judge gives.
- Extra files opened beyond the reading list, and why: `plugins/temperspec-tgraph/workflow/temperspec/__init__.py` (where judge `references` and step scripts are declared), `plugins/tempergraph/engine/src/tempergraph/run/outcome.py` lines 192-220 (the outcome judge's references come from `judge.references` of `outcome.json`), `plugins/tempergraph/engine/src/tempergraph/render/template.py` (a field with no value renders the missing marker, an empty text renders nothing), `plugins/temperspec-tgraph/tests/test_delivery_runs.py` (the harness that keeps the last stage), `plugins/temperspec-tgraph/blueprint.json` and `tempergraph.regenerations.json` (what is generated: stamp, authoring, diagram, rule copies; none gets a row).
- Why this design: a judge's brief and a step's template are static text, so a sentence added to them would reach a thread that continues none (CTD-B3). The package therefore puts every sentence that exists only for an adjustment in text built from the adjustment: the entry lines reach the judges through `references` naming `adjustment` (VAL-B17, nothing added when the thread continues none), the sentences and the criterion each label names reach the three judges through the evidence of their gate's check (built from `ctx.adjustment` and the triage note, empty without entries), and the sentences for the early steps reach them through one package value `adjustment_note` that `prepare` produces (empty text without entries) and the four templates append to the end of their `{request}` line, so a thread that continues none renders the base's bytes. The judge files `judges/independent_review.md` and `judges/code.md` and the stance of `outcome.json` stay as they are, so tests that pin them (`tests/test_judge_reading.py`) stay true; the evidence block says that for this thread it wins over the brief lines that grade every blocking finding UNMET (CTD-B6). Naming `adjustment` in a judge's references changes no criterion, severity or scale of a gate (CRS-B5, CRS-B7), so it is no change of what a gate declares.
- Settled from the hand-off's `Left to the plan` and the triage `Detail` rows:
  - U1: the number left out is the first line of `Criteria not done` in both the hand-off (written by a workflow script) and the pull request text (PRD-B12); the code report has no field for it and gets none. Covered by R4.
  - U3: no judge file and no stance changes, and a case of the eval folders holds no adjustment, so its prompt is the base's (VAL-B17). The code report says so, and names `q5b`, `q6a`, `r3p`, `v1` and `e2a` as the review judge's cases whose recorded scores it leaves standing, adding whether the judge references enter the judge's digest. Covered by R7.
  - U4: the early prompts take the task as `{request}` and read no numbered criteria; each of `prompts/triage.md`, `prompts/discovery.md`, `prompts/discovery_short.md` and `prompts/plan.md` gets `{adjustment_note}` appended to its `{request}` line and no other change. The pull request builder reads `ctx.adjustment` (with `getattr`, since tests hand it a context without the field). Covered by R1 and R4.
  - Byte-for-byte clause: covered by R3 (CTD-AC3), proven by rendering the six prompts for a thread that continues none against the base's text.
  - CTD-B6 against brief lines 9, 12 and 13: covered by R2; the brief file is untouched.
  - Triage prompt (note not yet written): the note it gets names a criterion by its number only, and tells the step to keep every criterion of the request in the note under its own number. The later prompts and the judges' evidence name the number the same way; the judges' evidence also checks the number against the note (a number the note does not hold names no criterion, CTD-B1). Covered by R1.
  - Hand-off headings: a script after each discovery step inserts `Criteria not done` and `Criteria changed` before `## Reading list`; `specfmt.HANDOFF_HEADINGS` ignores them; `rules/task-notes.rule.md` is left as it is, so no copy under `.claude/` goes stale. Covered by R4.
  - Left-out criterion and the code gate's mechanical checks, the fixture of criterion 3, entries up to 20 with reasons up to 200 characters, `resume` and `rerun` reading the same adjustment: no check is exempted (CRS-B5); the evidence block holds labels and criterion numbers only (at most 1,500 characters, inside the 4,000 the judge's prompt keeps), and the reasons go through `references`; the fixtures run through `run` and `resume`. Covered by R1 and R5.
  - Task ids with characters outside `A-Za-z0-9._-`: no criterion asks, fixtures use plain ids; no requirement.
  - A finding set aside under CTD-B6 stays marked blocking in the findings document: no requirement.
  - The tests that pin base text: `tests/test_temperspec.py` line 625 pins the result of `routing.prepare` as `{"setup_needed": "yes"}` and changes with the new key (R1); the pull request text tests stay true because a thread that continues none gets the base's text (R4).
- Criterion 4 and the earlier review's notes: the engine derives `cannot_be_met` from the judge's row alone (hand-off U2), so criterion 4 cannot be done in the package and its last sentence applies; IRV-B28 is not reworded because it already states the pause for any review that lists such a finding, and it names no answer of the judge. The shortfall is in the code, only for a judge that states nothing, and no change of this task closes it. R6 carries what the package can do and proves; the code report row `AC 4` is `open` and says what the engine would need (a way for a gate's check to state a criterion's fact, kept as a judge's statement is: `plugins/temperspec-tgraph/docs/research/check-states-criterion-cannot-be-met.rsrch.md`, Conclusions 2 and 3). The outcome judge may then state `cannot_be_met` for criterion 4, which pauses the run for the owner as CNM-B3 says.
- The plan is `complex`: about 16 files are named (limit 10). The expand step writes the rows; it names `plugins/temperspec-tgraph/workflow/temperspec/continued.py` as a new module (label rule, prompt note, evidence block, hand-off sections, listing for the pull request text), and the existing files `checks.py`, `routing.py`, `summary.py`, `__init__.py`, `blueprint.json`, `outcome.json`, the four prompts, `README.md`, `changes/0.9.1.json`, `tests/test_temperspec.py`, and the new test files `tests/test_continued_thread.py` and `tests/test_continued_documents.py`.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A label names the criterion whose number it gives (digits alone or after `c` or `ac`, any case) and no criterion otherwise. For a thread that continues another, each of the triage, discovery (short visit included) and plan steps is told each entry, the criterion its label names and that the entries are data, and the review, code and outcome judges are told each entry through `references` and, through their check's evidence, the criterion each label names, the data sentence, that a left-out criterion is not achieved (all three judges), is no defect and is held against no criterion (code and outcome judges), is graded over the criteria not left out (outcome judge), and that a changed criterion is graded as the triage note states it with the entry's reason | CTD-B1, CTD-B2, CTD-B4, CTD-B5, CTD-B7, CTD-AC1, CTD-AC2, CTD-AC4, CTD-AC6, VAL-B15, VAL-B17 |
| R2 | AC 1 | For a thread with a left-out criterion, the review judge is told to count as no blocking finding one whose only ground is that the result of a left-out criterion is missing, and as blocking each finding with another ground of IRV-B8 whichever criterion its text names; a review whose only blocking finding has the first ground goes on to the outcome gate with no trip back and no pause, and one with the second ground goes back as IRV-B9 says, told the real finding only | CTD-B6, CTD-AC5, IRV-B8, IRV-B9, IRV-B14 |
| R3 | AC 1 | A thread that continues none gets, for each of the six units, the prompt the base gives it, byte for byte, and no judge prompt holds an entry or a sentence about an adjustment | CTD-B3, CTD-AC3, VAL-B17, VAL-B18, CRS-B7 |
| R4 | AC 2 | The hand-off of a thread whose adjustment holds entries has `Criteria not done` (first line the number of criteria left out, then each with its reason and the criterion its label names) and `Criteria changed`, each only when an entry of its kind exists; the pull request text lists the criteria not done directly after `Acceptance criteria of the task` with the count, leaves them out of that list, and lists the criteria changed after them, still in that list; a run with no entry has neither heading. The same fixture run ends with the verdict `met_with_open` | CTD-B8, CTD-AC7, PRD-B1, PRD-B12, PRD-B13, PRD-AC1, PRD-AC12, PRD-AC13, OUT-B37, OUT-B38 |
| R5 | AC 3 | Each check of the package (triage, discovery, short discovery, plan, code, outcome, review) and the pull request text report a missing document of the thread as missing and read no document named by another task id, also when the branch holds the earlier thread's documents; the findings document is read by the thread's own task id only. The test is a pin that passes at the base commit and fails when any lookup falls back to another id's file | CTD-B9, CTD-AC8 |
| R6 | AC 4 | Criterion 4 is carried out as the task words its last sentence: the review check keeps handing every reader statement to the review judge, with or without an adjustment, and a fixture run in a continued thread whose judge repeats the statement ends paused with the reason `cannot_be_met` and the fact shown; the package cannot make the pause hold when the judge's row holds none, and the code report states what the engine would need | IRV-B28, IRV-AC29, CTD-B6 |
| R7 | AC 1, AC 2 | The package carries one change note (a second entry in `changes/0.9.1.json`, group `Plans`, a line of at most 25 words) and documents the key `adjustment`, the value `adjustment_note` and the label convention in its README; the code report lists the tests it changed and the judge scores it leaves standing | CTD-B1, CTD-B2, CTD-B8 |

## 2. Phases

### Phase 1: The label rule and what the judges and early steps are told

Goal: a thread started with `--continues`, `--left-out` and `--changed` gives the triage, discovery, short discovery and plan prompts and the three judges' prompts each entry, the criterion its label names and the sentences of CTD-B2 to CTD-B7, a thread that continues none gets the base's bytes, and the reader's blocking finding on a left-out criterion alone sends the run nowhere.
Weight: heavy (many-tests)

### Phase 2: The hand-off and the pull request text list what is not done

Goal: the hand-off of both discovery visits and the pull request text of the same fixture run list each criterion left out with its reason under their own headings as not done, each criterion changed with its reason, the count, and the verdict of the run is `met_with_open`.
Weight: medium

### Phase 3: The pins and the change note

Goal: the documents of an earlier thread on the branch are never read as the new thread's own, the pause on a repeated reader statement holds in a continued thread, and the package's README, change note and code report state what changed and what criterion 4 needs of the engine.
Weight: light

## 3. Verification

- `cd plugins/temperspec-tgraph && python -m pytest`
- `cd plugins/temperspec-tgraph && ruff check workflow tests`

## 4. Docs to update

- `plugins/temperspec-tgraph/README.md`: its unit table must name the value `adjustment_note` that `prepare` produces, the key `adjustment` that the review, code and outcome judges read, the evidence block of their checks, the script after each discovery step, and the label convention of CTD-B1
