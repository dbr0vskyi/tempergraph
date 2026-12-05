---
task: j1a
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/calibration-case-intake.spec.md, plugins/tempergraph/docs/specs/judge-calibration.spec.md, plugins/tempergraph/docs/specs/lifecycle-and-evals.spec.md, plugins/tempergraph/docs/specs/run-events.spec.md, plugins/tempergraph/docs/specs/run-options.spec.md, plugins/tempergraph/docs/specs/feedback-and-judge-reliability.spec.md]
---

# Plan: a calibration case from a judged visit

## 0. Hand-off

- Triage note: `docs/tasks/j1a.triage.md`; hand-off: `docs/tasks/j1a.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/calibration-case-intake.spec.md` (CCI-B1 to CCI-B13), `plugins/tempergraph/docs/specs/judge-calibration.spec.md` (JCL-B9, JCL-B19 to JCL-B22), `plugins/tempergraph/docs/specs/lifecycle-and-evals.spec.md` (LIF-B14, LIF-B17, LIF-B22 to LIF-B24), `plugins/tempergraph/docs/specs/run-events.spec.md` (EVT-B30), `plugins/tempergraph/docs/specs/run-options.spec.md` (ROP-B16)
- Code read from the hand-off's list: `improve/harvest.py`, `improve/calibration.py`, `cli/improve.py`, `run/nodes.py` (judge session, `judgement` and `gate` records), `run/judging.py`, `run/rerun.py`, `improve/causes.py`, both existing test files, `skills/evals/SKILL.md`, the guide lines 140 to 155.
- Extra files opened, for what the list does not answer: `tempergraph.commands.json` and `tempergraph.regenerations.json` (the commands a verification may start with; no regeneration output is touched), `git.py` (`Fingerprint` holds `head` and `dirty`, which EVT-B30 records), `model/flow.py` (`node_names` gives the judge node `<unit>.judge`), `author/trial.py` lines 343 to 373 (the other writer of a `harvested` case) and `tests/test_pr_review_canary.py` (where review text lies).
- Why this design: the judge node already holds `before = gitmod.fingerprint(workdir)`, so EVT-B30 is two keys on the `judgement` record. A draft is rebuilt from the thread's checkpoint history, the snapshot the judge node wrote for the attempt (its state holds the artifacts, values, request inputs, the step's account in `attempts[unit]` and the check result the judge node computed), and the workspace is exported from the recorded commit with git. One new module, `improve/intake.py`, owns the draft, the add and the evidence comparison, so the readers of local text sit in one place that no filing module imports (SEC-AC3). `evals harvest` keeps its candidate shape and gains the criteria rule and the trip back. The `reach` setter and the bar's cases-still-needed go in `calibration.py`, where `Case` and `needed` are.
- Left to the plan, each line settled:
  - U7, the CLI surface beyond ROP-B16: R12. The help lines, the `evals` help line and the text after `evals harvest` (which names `evals draft <thread> <gate> --attempt <n>` and keeps naming `evals label`, which a test pins) are code rows of phase 6.
  - A map or contest unit, and `--attempt`: attempt numbers rise across visits of a step unit (`budgets-and-failures.spec.md` line 40), so the number alone names the attempt. Where more than one `judgement` record carries the number (an item of a map, a slot of a contest), the verb exits 2 before writing and says the attempt is ambiguous. No spec states more, so no requirement; the code report names it.
  - How a past visit is read: R2 (the snapshot written by the judge node, read read-only as `rerun.find_fork` does). A thread whose checkpoint is gone is refused with exit 2 before writing, as CCI-B4 refuses; no requirement.
  - The workspace export, a dirty judge workspace, a repeated draft: R2. The export is `git` of the recorded commit into `fixture/workspace/`, symlinks not followed, no size limit; CCI-B2 records the dirty flag; a draft's id is a hash of thread, gate and attempt, so building it twice writes the same bytes. No further requirement.
  - A thread not finished, a package changed since the visit, a gate with no reference: R2 and R3 (the digest is the visit's own; the text a reach is read from is the package's as it is; no reference gives an empty `references.json` and no reach). No requirement of their own.
  - Fail closed in `evals add`: R8. A source the rule needs and cannot read (the checkpoint, the evidence, the commit) gives exit 2 and writes nothing, which is what CCI-B7 reads as "cannot say no line stands". Compared files are the regular files of the offered folder; a link in it is refused. No requirement of its own; the code report names it.
  - Where each text lives: R8. The request, inputs and accounts come from the checkpoint history, a person's answers and feedback from the thread state and run evidence, and a review from the file `improve/pr_later.py` writes (FBK-B15). The code step finds each by the test `tests/test_pr_review_canary.py` and names it in the code report; the source test of SEC-AC3 (expand adds the row) proves no filing module imports `intake.py`.
  - A candidate's origin for one attempt (label and trip back): R5. One candidate per attempt; its origin merges the label ids and the later gate's unit and attempt, and an existing file is rewritten only when the merge adds an id (LIF-B23 scenario 3).
  - A trip back's edges: R5. A BACK that a pause answered has no `BACK` token and is no trip back; "to or past" uses the workflow's order of units; the latest later gate of the attempt is the candidate's. No requirement of its own.
  - `evals draft`, `add` and `reach` and `--caller`: none. The verbs take no caller option; LIF-AC5 holds because nothing is written in a package except by `add`, which a person runs. No requirement.
  - The authoring trial's `_candidate` writer: left as it is. It takes the request of a package's own trial case, not a thread's, and no spec makes `evals add` the only writer. CCI-B7 and R8 bind `evals add` only; no requirement.
  - The code that makes the specs true (`variant` takes any blocker; a reach declared after a score): R10. The `reach` setter accepts judged blockers only (CCI-B11); a reach on a check-verified blocker, written by hand, stays as it is.
  - Tests that pin the old behaviour: `tests/test_eval_harvest_replay.py` lines 38 and 39 (every criterion suggested when a label names none), 79 (an escape suggests `UNMET`) and 118 (the harvest text names `evals label`) change in phase 2 and 6. The code step also searches `tests/` for an exact comparison of a `judgement` record before it adds two keys.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A `judgement` record names the head commit and whether uncommitted changes were present when the judge's session started | EVT-B30, EVT-AC15 |
| R2 | AC 1 | `evals draft` rebuilds, with no model call and only under the state root, what the gate's judge was given at one judged attempt (workspace at the graded commit, request, account, subject, reference keys, recorded check result), records the origin as ids, the dirty flag and the criteria digest of that attempt, and refuses a visit with no judgement, no recorded commit or a commit the repository lacks, with exit 2 and nothing written | CCI-B1, CCI-B2, CCI-B3, CCI-B4, CCI-AC1, CCI-AC2, CCI-AC3 |
| R3 | AC 4 | A draft carries a reach for a judged blocker whose text names, in backticks, exactly one reference key the attempt held, and none otherwise | CCI-B5, CCI-AC4 |
| R4 | AC 2 | A harvest candidate suggests a status for the criteria its origin names and says that none is named otherwise; a label that names no criterion and an escape suggest none | LIF-B22, LIF-AC16 |
| R5 | AC 2 | `evals harvest` lists a trip back as one candidate holding ids only: the later gate's unit and attempt, `trip_back` and `fact`, and the criteria that failed there and the gate also declares | LIF-B23, LIF-AC17 |
| R6 | AC 2, AC 5 | A candidate writes no label and is read as none: the ledger and every reliability figure stay as they were | LIF-B24, LIF-AC17 |
| R7 | AC 3, AC 5 | `evals add` writes a rewritten fixture into the package as a `harvested`, `candidate`, `holdout` case with no label, the draft's origin ids and the draft's reach for each key the offered references hold, and refuses a case id the package holds | CCI-B6, CCI-B13, CCI-AC5 |
| R8 | AC 3 | `evals add` refuses with exit 2 and writes nothing a fixture with a line that stands in the thread's local evidence or in a file of its workspace, compares only lines of 20 characters with a letter or digit (a workspace line only when it stands in fewer than three files), and names each file and its first line number without any text | CCI-B7, CCI-B8, CCI-B9, CCI-AC6, CCI-AC7, CCI-AC8 |
| R9 | AC 4 | `evals reach` records a key of the case's references as a judged blocker's reach, and refuses an id that is no judged blocker and a key the references lack, with exit 2 and the case unchanged | CCI-B10, CCI-B11, CCI-AC9 |
| R10 | AC 4 | The `out_of_reach` variant is built from a declared reach with the same digest on two builds, a reach makes nothing stale, and `evals bar` names the reviewed holdout cases without a usable reach under the cases still needed, or says the gate declares no reference | JCL-B19, JCL-B20, JCL-B21, JCL-B22, CCI-B12, JCL-AC10, JCL-AC11 |
| R11 | AC 5 | `evals add` and `evals reach` leave the state, split, labels and reviewers of every earlier case byte-equal, make no case `tune` and write no score | CCI-B13, CCI-AC10 |
| R12 | AC 1, AC 3, AC 4 | The CLI takes the three synopses of ROP-B16 and exits 2 before any write when a required option is missing, and the help, the text after `evals harvest`, the evals skill and the guide name the path from a judged visit to a case | ROP-B16, ROP-AC14, CCI-B1, LIF-B14 |

## 2. Phases

### Phase 1: The judgement names the graded commit

Goal: the `judgement` record of a judged attempt holds the head commit and the dirty flag of the judge session's start (R1).
Weight: light

### Phase 2: Harvest names criteria and lists trip backs

Goal: a candidate suggests statuses for the criteria its origin names only, a trip back is a candidate with ids only, and no candidate moves a label or a figure (R4, R5, R6).
Weight: medium

### Phase 3: Reach and the out-of-reach bar

Goal: a reach can be declared for a judged blocker without making anything stale, the variant is built from it with equal digests, and `evals bar` names the cases and gates that still need one (R9, R10, R11).
Weight: medium

### Phase 4: A draft of a judged visit

Goal: `evals draft` builds under the state root what the judge was given at one visit, with its origin as ids and its reach, and refuses a visit it cannot rebuild (R2, R3).
Weight: heavy (large-context)

### Phase 5: A rewritten case enters a package

Goal: `evals add` adds a rewritten fixture as a candidate holdout case, or refuses with file and line number and no text, and leaves reviewed cases as they were (R7, R8, R11).
Weight: medium

### Phase 6: The CLI surface and the texts

Goal: the three verbs are in the CLI with the synopses of ROP-B16, and the help, the skill and the guide say the same path from a visit to a case (R12).
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_calibration_case_intake.py tests/test_judgement_commit.py tests/test_eval_harvest_replay.py tests/test_calibration.py tests/test_cli.py`
- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

## 4. Docs to update

- `plugins/tempergraph/skills/evals/SKILL.md`: step 5 says a candidate is copied into the package and labelled, and step 3 knows no draft, add or reach verb; both are false once `evals draft`, `evals add` and `evals reach` are the path from a visit to a case
- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: lines 153 and 154 say harvest turns labelled judgements into cases and list no draft, add or reach verb
