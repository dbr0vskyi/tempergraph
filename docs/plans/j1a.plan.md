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

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `plugins/tempergraph/engine/tests/test_judgement_commit.py` | EVT-AC15 | New file. Run a fixture workflow with a judged gate in a git workspace on stand-in executors, once with a clean workspace and once with an uncommitted file at the judge session's start; the `judgement` record holds `head_commit` equal to the workspace's head and `dirty` false in the first run and true in the second, and a retry inside one visit records the head of its own judge session. No existing test pins the record's exact keys (the only exact `judgement` rows are recorded fixture data under `tests/fixtures/recorded/`, which no code reads by key set) |  |
| 1.2 | code | R1 | `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` | | In the judge method, write `head_commit` and `dirty` from the `before = gitmod.fingerprint(workdir)` fingerprint (`Fingerprint.head`, `Fingerprint.dirty`) as two keys of the `judgement` record written at the `self.ctx.log.write("judgement", ...)` call; no other key and no model call change |  |

### Phase 2: Harvest names criteria and lists trip backs

Goal: a candidate suggests statuses for the criteria its origin names only, a trip back is a candidate with ids only, and no candidate moves a label or a figure (R4, R5, R6).
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 2.1 | test | R4 | `plugins/tempergraph/engine/tests/test_eval_harvest_replay.py` | LIF-AC16 | Rewrite the pinned assertions: line 38 stays (a label naming `c2` suggests `UNMET` for `c2` only); line 39 becomes a label with no criterion id giving an empty `suggested` list and a statement that no criterion is named; line 79 becomes an escape candidate with an empty `suggested` and the same statement. Add a trip-back fixture whose later gate failed one criterion the gate declares and one it does not, and assert a suggestion for the first only |  |
| 2.2 | test | R5, R6 | `plugins/tempergraph/engine/tests/test_eval_harvest_replay.py` | LIF-AC17 | Add tests on a fixture thread (written as run-log `gate` and `unit_entered` records and `judgement` records) in which gate `review` proceeded and a later gate sent the run back to it, and one in which the later gate sent the run to a unit after it: one candidate for the first holding the later gate's unit and attempt, `trip_back`, `fact` and no text, none for the second, one candidate for an attempt a label also disagreed with (origin holds the label ids and the later gate), a pause-answered BACK with no `BACK` token gives none, a second harvest is idempotent, and the ledger's label rows and the `labels grades` figures are equal before and after |  |
| 2.3 | code | R4 | `plugins/tempergraph/engine/src/tempergraph/improve/harvest.py` | | In `harvest` (and `_escape_candidates`), give a candidate a `suggested` entry only for the criteria its origin names (`UNMET` where the gate proceeded, `MET` where it blocked), and where it names none an empty list and a `criteria: none named` statement in the candidate and the returned row; remove the `named or blockers` fallback and the `UNMET` for every blocker of an escape |  |
| 2.4 | code | R5, R6 | `plugins/tempergraph/engine/src/tempergraph/improve/harvest.py` | | Add the trip-back reader: from the thread's `gate` records find a record with verdict and token `BACK` and its `route_target`, take the latest later gate of the attempt, require the target to be the harvested gate's unit or an earlier unit of the workflow's order (`flow.effective_order`), and pick the attempt of the harvested gate that had most recently proceeded; write one candidate per attempt with origin ids only (thread, attempt, later gate's unit and attempt, `trip_back`, `fact`, failed criteria the gate also declares); merge the label ids and the trip-back ids into one existing candidate file only when the merge adds an id; write nothing to the ledger and read no suggestion as a label |  |

### Phase 3: Reach and the out-of-reach bar

Goal: a reach can be declared for a judged blocker without making anything stale, the variant is built from it with equal digests, and `evals bar` names the cases and gates that still need one (R9, R10, R11).
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 3.1 | test | R10 | `plugins/tempergraph/engine/tests/test_calibration.py` | JCL-AC10 | Add a test: the `out_of_reach` variant of a case with a reach lacks the named reference with equal digests on two builds, is none for a case with no reach, for a reach naming a key its references lack, and for a reach on a check-verified (not judged) blocker. The existing test at lines 160 to 173 keeps passing (its reach is on judged `c1`), so no existing test is changed |  |
| 3.2 | test | R10 | `plugins/tempergraph/engine/tests/test_calibration.py` | JCL-AC11 | Add tests: a scored fixture gate with no reach on any reviewed holdout case is `below_bar` with `variant out_of_reach scored` and `needed` names each case without a usable reach (including a reach whose key its references lack); a gate whose judge declares no reference gets the line that it declares none; after a reach is declared and the gate scored again the rule is not listed; a reach declared after a score makes no label stale |  |
| 3.3 | test | R9, R11 | `plugins/tempergraph/engine/tests/test_calibration_case_intake.py` | CCI-AC9 | New file (its fixtures are reused by phases 4 and 5). Add tests of the reach setter: a judged blocker and a held key records the reach and the variant builds with equal digests; the key named last is recorded; the id of a warning criterion, a check-verified blocker, an unknown id and a key the references lack each raise `CalibrationError` and leave `case.json` byte-equal |  |
| 3.4 | test | R11 | `plugins/tempergraph/engine/tests/test_calibration_case_intake.py` | CCI-AC10 | Add a test on a gate with one reviewed case and one new case: after the reach setter runs for the new case, the reviewed case's `case.json` is byte-equal, no label is stale (`usable` lists both), no case is `tune` and no score row is new |  |
| 3.5 | code | R9, R11 | `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` | | Add the reach setter beside `write_label`: given spec, gate, case id, criterion id and key, refuse (`CalibrationError`) an id that is no judged blocker of the gate (`judged_blockers`), a missing case and a key the case's references lack, then set `Case.reach[criterion]` and call `Case.save()` for that case only; touch no label, state, split or digest |  |
| 3.6 | code | R10 | `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` | | In `variant`, take only judged blockers for `out_of_reach` (first in the gate's order whose reach key its references hold); in `needed`, when the rule `variant out_of_reach scored` fails, list each reviewed holdout case with no reach naming a judged blocker and a key of its own references, or say that the gate declares no reference for the variant to remove when its judge declares none; the case set digest and staleness code stay as they are |  |

### Phase 4: A draft of a judged visit

Goal: `evals draft` builds under the state root what the judge was given at one visit, with its origin as ids and its reach, and refuses a visit it cannot rebuild (R2, R3).
Weight: heavy (large-context)

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 4.1 | test | R2 | `plugins/tempergraph/engine/tests/test_calibration_case_intake.py` | CCI-AC1 | Add a test on a finished fixture thread (stand-in executors, git workspace) with two judged attempts of one gate whose subjects, references and criteria differ: each draft's `fixture/` holds that attempt's request, account, subject, reference keys and check result, its `case.json` holds the commit, the dirty flag and the criteria digest of its own `judgement` record, the judge input rebuilt from each draft carries the recorded subject, reference keys and criteria digest, an attempt no label disagreed with is drafted, a dirty judge workspace sets the flag, and the same attempt drafted twice writes the same bytes and the same draft id |  |
| 4.2 | test | R2 | `plugins/tempergraph/engine/tests/test_calibration_case_intake.py` | CCI-AC2 | Add a test: the draft of a built and of a refused visit leaves every file of the fixture package byte-equal, writes no label and no score, writes nothing outside `evals/drafts/<gate>/<draft>/` of the state root, and a refusal leaves the state root byte-equal |  |
| 4.3 | test | R2 | `plugins/tempergraph/engine/tests/test_calibration_case_intake.py` | CCI-AC3 | Add tests: an attempt with no judgement, a judgement record with no `head_commit` and a recorded commit the repository lacks each raise the refusal with a different message and write nothing; a thread whose checkpoint is gone and an attempt number carried by more than one `judgement` record (a map item) are refused with the same no-write guarantee |  |
| 4.4 | test | R3 | `plugins/tempergraph/engine/tests/test_calibration_case_intake.py` | CCI-AC4 | Add a test: a judged blocker whose text backticks one reference key the attempt held gives that key as reach in the draft's `case.json`; a blocker backticking two keys, none, or a key the attempt's references lack gives none; a gate with no reference gives an empty `references.json` and no reach |  |
| 4.5 | code | R2 | `plugins/tempergraph/engine/src/tempergraph/improve/intake.py` | | New module (imported by no filing or publishing module). Add the draft builder: read the thread's `judgement` record for the gate and attempt from the run log (exit-2 refusals, each naming which of no judgement, no commit, commit missing, ambiguous attempt, unreadable checkpoint), read the attempt's snapshot read-only through `durability/checkpoint.open_readonly` as `run/rerun.py` does, rebuild request, inputs, account, subject, references and recorded check result, export the workspace from the recorded commit with git into `fixture/workspace/` (symlinks not followed, no size limit), write `case.json` (origin ids, dirty flag, the visit's criteria digest) and the fixture under `evals/drafts/<gate>/<id>/` where the id is a hash of thread, gate and attempt; call no model and write nowhere else |  |
| 4.6 | code | R3 | `plugins/tempergraph/engine/src/tempergraph/improve/intake.py` | | In the draft builder, record a reach for each judged blocker whose criterion text names, in backticks, exactly one key of the references the attempt held (the `TICKED` convention of `audit/definition.py`), and none for a blocker naming none or two |  |

### Phase 5: A rewritten case enters a package

Goal: `evals add` adds a rewritten fixture as a candidate holdout case, or refuses with file and line number and no text, and leaves reviewed cases as they were (R7, R8, R11).
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 5.1 | test | R7 | `plugins/tempergraph/engine/tests/test_calibration_case_intake.py` | CCI-AC5 | Add tests: a rewritten fixture with no line of the thread's text is added as a `harvested`, `candidate`, `holdout` case with no label, the draft's origin ids and the draft's reach for each key the offered references hold (a key they lack drops its reach); the draft's own fixture offered unchanged and a case id the package holds are each refused with the package byte-equal |  |
| 5.2 | test | R8 | `plugins/tempergraph/engine/tests/test_calibration_case_intake.py` | CCI-AC6 | Add a test on a thread whose request, account and feedback each carry a canary (a review read for the thread too, from the file `improve/pr_later.py` writes): a fixture holding each canary line is refused, the output names the file and the first line number and holds no line, nothing is written in the package or the state root, a clean rewrite is then added, and the canary is in no file of the package and in no output of the verb before and after; a source it cannot read (missing checkpoint, evidence or commit) refuses with nothing written |  |
| 5.3 | test | R8 | `plugins/tempergraph/engine/tests/test_calibration_case_intake.py` | CCI-AC7 | Add a test: a `workspace/` file of the offered fixture holding a line of a file of the thread's workspace at the commit is refused with nothing written, and a link in the offered folder is refused |  |
| 5.4 | test | R8 | `plugins/tempergraph/engine/tests/test_calibration_case_intake.py` | CCI-AC8 | Add a test of the comparison limits: a request line of 19 characters is accepted and of 20 refused, a 30-character line of punctuation is accepted, a workspace line standing in three files is accepted and in two refused; add a source test that no module of the filing and publishing path imports `improve/intake.py` (SEC-AC3) |  |
| 5.5 | test | R11 | `plugins/tempergraph/engine/tests/test_calibration_case_intake.py` | CCI-AC10 | Add a test: on a gate with one reviewed case, `add` of a new case and the reach setter leave the reviewed case's state, split, labels and reviewers byte-equal, make no label stale, no case `tune` and write no score row; `add` of an id the package holds leaves that case as it was |  |
| 5.6 | code | R7, R11 | `plugins/tempergraph/engine/src/tempergraph/improve/intake.py` | | Add the add function: read the draft's `case.json`, refuse an existing case id, run the refusal check of the next row, then write `evals/calibration/<gate>/<case>/` with the offered fixture, provenance `harvested`, state `candidate`, split `holdout`, empty labels, the draft's origin ids and the draft's reach for each key the offered references hold; call no model, write no score and touch no other case |  |
| 5.7 | code | R8 | `plugins/tempergraph/engine/src/tempergraph/improve/intake.py` | | Add the evidence comparison: gather lines of the thread's local evidence (request and inputs, accounts, values and artifacts from the checkpoint history, answers and feedback from the thread state and run evidence, the review file `improve/pr_later.py` writes) and of the workspace files at the recorded commit; compare regular files of the offered folder only (a link is refused); compare a trimmed line only when it holds at least 20 characters and a letter or digit, and a workspace line only when it stands in fewer than three workspace files; on any hit, or on a source that cannot be read, raise the refusal naming each file and its first such line number and no text, before anything is written |  |

### Phase 6: The CLI surface and the texts

Goal: the three verbs are in the CLI with the synopses of ROP-B16, and the help, the skill and the guide say the same path from a visit to a case (R12).
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 6.1 | test | R12 | `plugins/tempergraph/engine/tests/test_cli.py` | ROP-AC14 | Add a test using the `cli` helper: each synopsis of ROP-B16 parses with the built CLI; a call lacking `--attempt`, `--draft`, `--fixture`, `--criterion` or `--reference` exits 2 with the state root and package byte-equal; `evals --help` names `draft`, `add` and `reach`; a refusal of any of the three exits 2. No existing test in the file pins the `evals` subparser list |  |
| 6.2 | test | R12 | `plugins/tempergraph/engine/tests/test_eval_harvest_replay.py` | AC 1 | In `test_harvest_and_replay_in_the_cli` (line 118) keep the assertion that the text names `evals label` and add one that it names `evals draft <thread> <gate> --attempt <n>` |  |
| 6.3 | code | R12 | `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` | | In the `evals` parsers add `draft` (thread, gate, required `--attempt` int, `--json`), `add` (WORKFLOW/GATE/CASE, required `--draft` and `--fixture`, `--json`) and `reach` (WORKFLOW/GATE/CASE, required `--criterion` and `--reference`, `--json`) with help lines, and extend the `evals` help line at line 37 to name them; none takes `--caller` |  |
| 6.4 | code | R12 | `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` | | In `cmd_evals` dispatch `draft`, `add` and `reach` to `improve/intake.py` and the reach setter of `calibration.py`, turning each refusal into a usage error (exit 2) and printing ids, paths and counts only, never text; replace the text after `evals harvest` (lines 238 and 239) with one that names `tempergraph evals draft <thread> <gate> --attempt <n>` and still names `tempergraph evals label`; fix the final error text to list the verbs |  |
| 6.5 | docs | R12 | `plugins/tempergraph/skills/evals/SKILL.md` | | Rewrite step 5 (a candidate is no label and not in the package: `evals draft` builds what the judge was given, the person or an agent rewrites it in their own words, `evals add` adds it only as a rewrite, then `evals label` by a person) and step 3 (`evals reach` declares a blocker's reference, `evals bar` names the cases lacking one); keep the rule that the skill never writes a gold label |  |
| 6.6 | docs | R12 | `plugins/tempergraph/docs/guides/improving-workflows.guide.md` | | Replace lines 153 and 154 so that harvest lists label disagreements, trip backs and escapes as candidates, and add the lines for `evals draft`, `evals add` and `evals reach` with the path from a judged visit to a case |  |

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_calibration_case_intake.py tests/test_judgement_commit.py tests/test_eval_harvest_replay.py tests/test_calibration.py tests/test_cli.py`
- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/tempergraph/engine/tests/test_calibration_case_intake.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_calibration_case_intake.py tests/test_judgement_commit.py tests/test_eval_harvest_replay.py tests/test_calibration.py tests/test_cli.py` |
| AC 2 | `plugins/tempergraph/engine/tests/test_eval_harvest_replay.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_calibration_case_intake.py tests/test_judgement_commit.py tests/test_eval_harvest_replay.py tests/test_calibration.py tests/test_cli.py` |
| AC 3 | `plugins/tempergraph/engine/tests/test_calibration_case_intake.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_calibration_case_intake.py tests/test_judgement_commit.py tests/test_eval_harvest_replay.py tests/test_calibration.py tests/test_cli.py` |
| AC 4 | `plugins/tempergraph/engine/tests/test_calibration.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_calibration_case_intake.py tests/test_judgement_commit.py tests/test_eval_harvest_replay.py tests/test_calibration.py tests/test_cli.py` |
| AC 5 | `plugins/tempergraph/engine/tests/test_calibration_case_intake.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_calibration_case_intake.py tests/test_judgement_commit.py tests/test_eval_harvest_replay.py tests/test_calibration.py tests/test_cli.py` |

## 4. Docs to update

- `plugins/tempergraph/skills/evals/SKILL.md`: step 5 says a candidate is copied into the package and labelled, and step 3 knows no draft, add or reach verb; both are false once `evals draft`, `evals add` and `evals reach` are the path from a visit to a case
- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: lines 153 and 154 say harvest turns labelled judgements into cases and list no draft, add or reach verb
