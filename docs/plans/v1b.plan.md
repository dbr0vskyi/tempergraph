---
task: v1b
complexity: complex
status: planned
specs: [plugins/temperspec-tgraph/docs/specs/review-blockers.spec.md, plugins/temperspec-tgraph/docs/specs/review-findings.spec.md, plugins/temperspec-tgraph/docs/specs/independent-review.spec.md, plugins/temperspec-tgraph/docs/specs/judge-reading.spec.md, plugins/temperspec-tgraph/docs/specs/continued-thread.spec.md]
---

# Plan: the review's check decides blocking findings, the step and the statement

## 0. Hand-off

- Triage note: `docs/tasks/v1b.triage.md`; hand-off: `docs/tasks/v1b.handoff.md`
- Specs read: `plugins/temperspec-tgraph/docs/specs/review-blockers.spec.md`, `plugins/temperspec-tgraph/docs/specs/review-findings.spec.md`, and IRV-B1 to IRV-B14, IRV-B27 and IRV-B28 of `plugins/temperspec-tgraph/docs/specs/independent-review.spec.md`; the engine specs `check-chosen-back-target.spec.md`, `criterion-cannot-be-met.spec.md` (CNM-B8 to CNM-B11) and `gate-and-human.spec.md` (HUM-B15 to HUM-B18). Not opened: `judge-reading.spec.md`, `continued-thread.spec.md`, `overview.spec.md`, `proving-tests-at-the-base.spec.md` and the decision records; their edits are taken from the hand-off.
- Extra files opened beyond the reading list, and why: `tempergraph.commands.json` (the commands a verification line may start with), `tempergraph.regenerations.json` (which outputs get no row: `stamp.json`, `authoring.json`, `diagram/workflow.md` and `diagram/model.json` of the package), `plugins/temperspec-tgraph/README.md` and `plugins/temperspec-tgraph/docs/plans/live-checks.plan.md` (documents the change makes false), `plugins/temperspec-tgraph/changes/0.9.1.json` (the next free id is `E0.9.1-7`; `E0.9.1-6` is the last).
- Why this design (criterion 6): the review gate holds no judge. The engine reads a check's target only on a gate with no judge that declares `on_fail: back`, and refuses `on_fail: back` with a judge (HUM-B18); the gate's only judged criterion, `ts-rev-blockers`, moves to the check, and `outcome.json` declares no other aspect for a judge. The branch "a judge stays and a blocking finding still sends the run back" cannot be built with the engine as it stands. The gate therefore declares `Gate(check=review_check, on_fail="back", back_targets=["plan", "code"], loop_budget=1)` with the default `on_budget_spent` `ask`.
- Left to the plan, settled here:
  - U4 (layout of a blocking finding's text): one failing `ts-rev-blockers` finding for each blocking finding, in the order of the document, with `place` = `file:line` and `message` = `finding <number>: <text>`. The engine numbers the reason's lines from 1 in the order returned (HUM-B16), so the document's own number is in the message; this serves R1 and R3 (IRV-B11).
  - U5 (assertions that pin a judge session or `verified_by: judge` at this gate): `tests/test_judge_reading.py`, `tests/test_continued_thread.py`, `tests/test_independent_review.py` (its stand-in executor and the two evidence tests), `tests/test_gate_criteria.py`, `tests/test_temperspec.py` (the seeds) and the runs that name the unit (`tests/test_quick_lane_review.py`, `tests/test_quick_lane_runs.py`, `tests/test_code_mode.py`, `tests/test_regeneration_run.py`, `tests/test_outcome_pause_run.py`) are edited only where they pin that; each edit is listed in the code report with its reason (R6, R8). The test of the retired exception (`tests/test_continued_thread.py`, line 340) and the brief assertion of the review judge under JRD-AC17 (`tests/test_judge_reading.py`, line 270) are removed with the judge; JRD-AC17 is proved by R4's fixtures. The behaviour-set pin of `tests/test_independent_review.py` (line 1255: RVF has 7 behaviours) moves to 8.
  - A failure that is not a blocking finding (inputs, form, session record, commit) on a gate with no judge and two targets: the engine refuses a failing result with a failing finding and no target (CBT-B2: a retry is spent and the findings are dropped), and retries a failing result with no failing finding (HUM-B15). The first test row of Phase 1 proves through a run that a missing findings document retries the reader and goes to neither target (R2). The reader must still be told the problem on its retry; the code row arranges the result so that it is, using only the fields of `CheckResult`. If no arrangement in the package does it, the code step ends `BLOCKED` for the owner: the task allows no engine change.
  - RBV-B3 against the 50 cases: each fixture is built with the files its document names so that the form check passes; a case that cannot agree with its label stops the run for the owner. No label field is changed.
  - A blocking finding beside a finding marked `cannot be met`: the result still names the step (CBT-B2 refuses a failing result without a target on a gate with two, and keeps no statement from a refused one), and the pause of IRV-B28 lists the blocking findings beside the fact.
  - `outcome.json`: the text and `check_method` of `ts-rev-blockers` stay (the digest of each label stays current, JCL-B12); `verified_by` becomes `check`, `verifier` becomes `{"check": "tgwf_temperspec.checks:review_check"}`, the scale and its seeds go. The calibration folder `evals/calibration/independent_review/` stays with its labels and `scores.jsonl`; the engine does not read it for a gate with no judge (RBV-B7).
  - Text with no reader once the judge goes: `judges/independent_review.md` (a `remove` row), the `_judge("independent_review", ...)` call and the comment above the gate, the review sentence of `continued.evidence_block`, the call `_with_adjustment(..., "review")` and the `Base proof:` line the check adds for the review judge.
  - The audit's rules about check criteria with no consumer (GDR-B8, GDR-B9) meet a gate whose four criteria all name one check: the code step runs the package's tests that load the workflow and reports any finding.
  - Not listed under Docs to update: `plugins/temperspec-tgraph/stamp.json`, `authoring.json` and `diagram/` (regeneration outputs), the research note `check-states-criterion-cannot-be-met.rsrch.md` (left as written), the released `changes/0.9.0.json`, and the unreleased notes E0.9.1-1 and E0.9.1-2 (the task does not ask to edit them).
- Tests left out of the verification list: `tests/test_workflow_packages.py` of the engine runs every package's own tests, which the commands below already run; the thirteen test files that name the unit `independent_review` only inside lists of units (for example `test_stop_gates.py`, `test_delivery_runs.py`) pin no judge session and no edited file by path, and the package's full run covers them at landing.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | `review_check` fails `ts-rev-blockers` with one finding for each blocking finding of `Findings` (number, file, line, text, in order) and passes it for none or for `None`; the verdict is the same with no judge session and with a judge that would grade every criterion MET | RBV-B1, RBV-B2, RBV-B4, RBV-AC1, RBV-AC3, RVF-B8 |
| R2 | AC 2 | A findings document that is missing, empty or unparseable, or fails the form check, fails `ts-rev-blockers`; the run does not go on to the outcome gate and the reader is retried, with no judge session | RBV-B3, RBV-B4, RBV-AC2, RBV-AC3, RVF-B4, RVF-AC4 |
| R3 | AC 3 | The result names the step: the plan step for a blocking finding on an untouched file, the code step for changed files, the code step in the quick lane, the step of the first trip for a second review; the reason of the visit holds the blocking findings with their numbers; one trip for each target, then `block_repeat`; no blocking finding proceeds | RBV-B5, RBV-AC4, RBV-AC5, IRV-B9, IRV-B10, IRV-B11, IRV-B12, IRV-B13, IRV-B14, IRV-B27 |
| R4 | AC 4 | A finding marked `cannot be met` is stated by the check under `ts-rev-blockers` and passes that criterion; the run pauses with `cannot_be_met`, goes to neither step, lists the blocking findings beside the fact, and starts no judge session | JRD-B15, JRD-AC17, IRV-B28, RBV-B2 |
| R5 | AC 5 | The 50 calibration cases are kept with their labels, each is a check fixture whose expected result is its confirmed label for `ts-rev-blockers`, all 50 pass, a blocking mark under `Earlier review` does not fail the criterion and one under `Findings` does, and the two oldest cases hold a check record with a line for each check-verified criterion | RBV-B7, RBV-B8, RBV-AC7, RBV-AC8, RVF-B8, RVF-AC8 |
| R6 | AC 6 | The review gate has no judge, lists the plan and the code step as targets, and no criterion of it is verified by a judge; the judge's brief, call and text that only it read are removed | RBV-B6, RBV-AC6, RBV-B4 |
| R7 | AC 7 | The package declares minimum engine 0.12.1; `tests/test_min_engine.py` and the engine's `test_package_engine_minimum_manifests.py` hold the set that results | none (AC 7 only) |
| R8 | AC 8 | The specs state who decides, the step and the statement; the tests that pin the behaviour sets and the criteria of the specs follow them; each change to the wording of IRV-B9 to IRV-B14, IRV-B27 and IRV-B28 and each assertion changed for the judge is listed in the code report | RBV-B1, RBV-B3, RBV-B5, JRD-B15, IRV-B28, RVF-B8 |
| R9 | AC 9 | One note `E0.9.1-7`, kind `behaviour`, with a `line` of at most 25 words and a `group`, is added to `changes/0.9.1.json` and says the minimum engine is 0.12.1 | none (AC 9 only) |

## 2. Phases

### Phase 1: The check decides

Goal: `review_check` fails `ts-rev-blockers` for each blocking finding, passes it for none, fails it for a document that cannot be read, names the step in `back_to` and states each finding marked `cannot be met`, proven by fixture checks of the check function (R1, R2, R3, R4).
Weight: light

### Phase 2: The gate holds no judge

Goal: the gate declaration, the `ts-rev-blockers` criterion in `outcome.json`, the judge brief and the text that only the judge read are changed, and fixture runs with no judge session and with a judge that grades every criterion MET end as IRV-AC9 to IRV-AC14, IRV-AC27 and IRV-AC29 say; the existing assertions that pinned the review judge follow (R3, R4, R6, R8).
Weight: heavy (refactor)

### Phase 3: The 50 cases are check fixtures

Goal: each of the 50 calibration cases has a check fixture under `evals/checks/independent_review/` built from its review document with its confirmed label as the expected result, the two oldest cases hold their check records, and a test runs all 50 against `review_check` (R5).
Weight: heavy (many-tests)

### Phase 4: Minimum engine, change note and documents

Goal: the minimum engine 0.12.1 is declared and pinned in both tests, the change note is added, and the documents the change makes false are rewritten (R7, R8, R9).
Weight: light

## 3. Verification

- `cd plugins/temperspec-tgraph && python -m pytest tests/test_independent_review.py tests/test_review_blockers.py tests/test_review_blocker_cases.py tests/test_judge_reading.py tests/test_continued_thread.py tests/test_continued_documents.py tests/test_gate_criteria.py tests/test_temperspec.py tests/test_min_engine.py tests/test_package_neutrality.py`
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_quick_lane_review.py tests/test_quick_lane_runs.py tests/test_code_mode.py tests/test_regeneration_run.py tests/test_outcome_pause_run.py tests/test_base_proof_line.py tests/test_judge_brief_base_proof.py tests/test_judge_reread_run.py tests/test_left_out_expand_check.py tests/test_left_out_plan_checks.py tests/test_change_note_p7.py`
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_spec_budget_and_moved_ids.py tests/test_setup_scope.py tests/test_side_by_side_runs.py tests/test_traceability_brief.py tests/test_project_note.py tests/test_outcome_gate.py tests/test_outcome_pause.py tests/test_parallel_reading.py tests/test_architectural_run.py tests/test_decision_accepted.py`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_package_engine_minimum_manifests.py`
- `ruff check plugins/temperspec-tgraph`

The expand step writes the rows and the proof table.

## 4. Docs to update

- `plugins/temperspec-tgraph/README.md`: the Judges paragraph (line 37) names the review judge and its graded evidence, and the line on judge seeds (line 140) counts the review gate's seeds
- `plugins/temperspec-tgraph/docs/plans/live-checks.plan.md`: the seed count of TS-L1 (lines 15 and 19) includes the two seeds of the review gate, which a gate with no judge no longer grades
