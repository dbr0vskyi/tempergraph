# Hand-off: v1b

## Problem

The review gate's verdict on blocking findings, the step the run goes back to and the statement of a finding marked `cannot be met` move from a judge to the review's check, so the gate holds no judge: the engine reads a check's target only on a gate with no judge. The package gets a spec for who decides (`review-blockers.spec.md`), the section rule and the unreadable-document rule are written into `review-findings.spec.md`, the review judge is taken out of `judge-reading.spec.md` and `continued-thread.spec.md`, and the gate's calibration cases are stated as held with their labels. One question needs the owner and was closed on a default: the exception that sets aside a blocking finding whose only ground is a criterion the thread left out has no model-free form, so it is retired (Open questions, Q1).

## Gaps closed

- G1: `plugins/temperspec-tgraph/docs/specs/review-blockers.spec.md` (RBV-B1 to RBV-B6, JRD-B15, RBV-AC1 to RBV-AC6, JRD-AC17): who decides `ts-rev-blockers` (RBV-B1 to RBV-B4), the step the check names (RBV-B5), the fact the check states for a finding marked `cannot be met` (JRD-B15, with its criterion JRD-AC17) and the gate with no judge (RBV-B6). The statement behaviour and its criterion keep the two ids they had in `judge-reading.spec.md`: it is the same requirement (the reader's fact reaches the pause under `ts-rev-blockers`) with the check as its actor, the triage note and earlier plans cite those ids, and the discovery check fails a document that links an id no spec defines. It is a new spec because `independent-review.spec.md` stands within about 1 KB of the 30 KB limit of a spec (a search of its characters found between 29,500 and 30,300) and the rules are one capability of their own beside its trips; IRV-B9 to IRV-B14, IRV-B27 and IRV-B28 keep their wording, since none of them names a judge (the one change, a link in IRV-B28, is listed under Changed documents), and `independent-review.spec.md` gains a `Does not own` row that points to the new spec
- G2: `plugins/temperspec-tgraph/docs/specs/judge-reading.spec.md` (JRD-B13, JRD-B14 and JRD-B16 to JRD-B19 narrowed to the judge of the code gate and the outcome judge; JRD-AC15, JRD-AC16 and JRD-AC18 to JRD-AC21 edited; JRD-B15 and JRD-AC17, which told the review judge to state the reader's fact, leave it and are defined in `review-blockers.spec.md` as what the check does) and `plugins/temperspec-tgraph/docs/specs/continued-thread.spec.md` (CTD-B2, CTD-B3, CTD-B4, CTD-B7, CTD-AC2, CTD-AC3 and CTD-AC6 edited; the sixth behaviour and the fifth criterion removed and their ids retired), because a gate with no judge has no brief to change
- G3: `plugins/temperspec-tgraph/docs/specs/review-blockers.spec.md` (RBV-B7, RBV-B8, RBV-AC7, RBV-AC8)
- G4: `plugins/temperspec-tgraph/docs/specs/review-findings.spec.md` (RVF-B4 and RVF-AC4 extended; RVF-B8 and RVF-AC8 new), with RBV-B3 for the verdict on a document that cannot be read

## Uncertainties closed

- U1: Answered: the gate has no judge. The engine sends a run back to the target a check names only for a gate with no judge that declares `on_fail: back` (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 1867-1873; `plugins/tempergraph/engine/src/tempergraph/run/checks.py`, lines 1182-1206), refuses `on_fail: back` on a gate with a judge (`plugins/tempergraph/engine/src/tempergraph/model/validate.py`, lines 416-423; HUM-B18, `plugins/tempergraph/docs/specs/gate-and-human.spec.md`, line 174; CBT-B1, `plugins/tempergraph/docs/specs/check-chosen-back-target.spec.md`, line 24), and a failing check on a gate with a judge retries the step and starts no judge session (`nodes.py`, lines 1874-1878; JDG-B1). The gate's only judged criterion, `ts-rev-blockers`, moves to the check by criterion 1, and `plugins/temperspec-tgraph/outcome.json` (lines 2056-2128) declares no other aspect for a judge. So the first branch of criterion 6 holds; the second (a judge stays and a blocking finding still sends the run back) cannot be built with the engine as it stands. Written as RBV-B4 and RBV-B6
- U2: Answered: the cases stay where they are with their labels as confirmed (criterion 5 and the task's rule that no label changes), and the engine does not read a gate's calibration folder when the gate has no judge: `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` (lines 104-118 and 151-155) takes only judged gates, `plugins/tempergraph/engine/src/tempergraph/package/readiness.py` (lines 59-71) counts a gate's cases for judged gates alone, and JCL-B9 states the case set "for a judged gate" (`plugins/tempergraph/docs/specs/judge-calibration.spec.md`, line 28). Written as RBV-B7 and RBV-B8; where the check cases are placed (in the folder or copied under `evals/checks/independent_review/`, the form of EVS-B9) is left to the plan
- U3: Answered: `review.parse_document` takes `findings` from the section `Findings` alone and `earlier` from `Earlier review` alone (`plugins/temperspec-tgraph/workflow/temperspec/review.py`, lines 101-104); `choose_step` and `reason_text` read the findings they are given (`review.py`, lines 316-330) and `review_check` gives them `doc.findings` (`plugins/temperspec-tgraph/workflow/temperspec/checks.py`, lines 4003-4015), so a mark in `Earlier review` decides nothing; a file that cannot be read gives one `ts-rev-form` failure (`checks.py`, lines 3993-3995); `form_problems` fails a missing section, an empty one and one with neither a numbered item nor `None` (`review.py`, lines 115-127). Written as RVF-B8 and RVF-B4. Basis `read`: no test asserts the section rule (a search of `plugins/temperspec-tgraph/tests/` for "Earlier review" finds only the tests of the document builder and a list of names withheld from the reader)

## Changed documents

- `plugins/temperspec-tgraph/docs/specs/review-blockers.spec.md`: new
- `plugins/temperspec-tgraph/docs/specs/review-findings.spec.md`: RVF-B4 and RVF-AC4 extended in place, RVF-B8 and RVF-AC8 added, one `Does not own` row
- `plugins/temperspec-tgraph/docs/specs/independent-review.spec.md`: no behaviour is added or removed; the Purpose sentence that counts a finding whose only ground is a left-out criterion as no blocking finding is removed, IRV-AC29 loses the words "and judge", one `Does not own` row is added, and the link of IRV-B28 to the engine's rule for the pause names CNM-B9 (a check's statement) in place of CNM-B3 (a judge's), as does the `Depends on` row; no other wording of IRV-B9 to IRV-B14, IRV-B27 and IRV-B28 changes
- `plugins/temperspec-tgraph/docs/specs/judge-reading.spec.md`: the judge of the review gate is removed from the Purpose, JRD-B13, JRD-B14 and JRD-B16 to JRD-B19; JRD-B15 and JRD-AC17, which told it to state the reader's fact, are defined in `review-blockers.spec.md` instead; the criteria JRD-AC15, JRD-AC16 and JRD-AC18 to JRD-AC21 follow; the `Depends on` row for `review-findings.spec.md` goes because nothing links it
- `plugins/temperspec-tgraph/docs/specs/continued-thread.spec.md`: the judge of the review gate is removed from CTD-B2, CTD-B4 and CTD-B7 and from CTD-AC2 and CTD-AC6, "six prompts" becomes "five" in CTD-B2, CTD-B3 and CTD-AC3, the sixth behaviour and the fifth criterion are removed, the Purpose loses its clause on findings of the review, and the `Depends on` row for `independent-review.spec.md` goes because nothing links it
- `plugins/temperspec-tgraph/docs/specs/proving-tests-at-the-base.spec.md`: one `Does not own` row names the judge of the code gate alone (collateral, reported)
- `plugins/temperspec-tgraph/docs/specs/overview.spec.md`: the new spec is named in the paragraph that names the specs beside the units

## Decisions

- The triage note lists no owner decision; none was answered or taken by default
- The review gate has no judge (U1); the plan states its reason, as criterion 6 asks
- The review's check counts every finding marked blocking in `Findings`, with no exception for a criterion the thread left out: the default taken for Q1 below

## Architectural behaviours

- PNT-B1: met. The new spec and the edits name no spec, record or behaviour id of a particular repository, only the package's own and the engine's
- EWB-B2: met. No engine spec or engine source is edited; the package spec cites engine behaviours by id only

## Inferred behaviours

- RVF-B8: read in `plugins/temperspec-tgraph/workflow/temperspec/review.py` (lines 101-104) and `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 4003-4015); the triage note takes it as assumption A2 and the 50 confirmed labels agree with it
- RVF-B4 (the cases "cannot be read" and "neither a numbered finding nor `None`"): read in `checks.py` (lines 3993-3995) and `review.py` (lines 126-127)
- RBV-B2 (a document whose only finding is marked `cannot be met` passes `ts-rev-blockers`): IRV-B28, CNM-B9 and CBT-B2 together; a failing result that names no step on a gate with two targets is refused and keeps no statement, so the pause of IRV-B28 needs the pass
- RBV-B3 (the form check's refusals fail `ts-rev-blockers` too, and not only a missing, empty or unparseable document): criterion 2 and `form_problems` (`review.py`, lines 115-149), which refuses a section with no numbered finding, a mark outside the three and a file or line the branch lacks; the blocker evidence of the code is built only after the form check passes (`checks.py`, lines 4002-4015)
- JRD-B15 ("whatever else the document lists"): the second scenario of IRV-B28 and CNM-B9
- RBV-B6: HUM-B18 and CBT-B1, read in the engine at the lines of U1; criterion 6 leaves the choice to the plan, and the engine leaves one
- The removal of the review judge from JRD-B13, JRD-B14, JRD-B16 to JRD-B19 and from CTD-B2, CTD-B4 and CTD-B7, and the retirement of the exception for a left-out criterion: they follow from RBV-B6 and from criteria 1 and 6 (a finding marked blocking sends the run back whatever any session says)

## Open questions

- Q1: What does the review do with a finding marked blocking whose only ground is that the result of a criterion the thread's caller left out is missing (the sixth behaviour of `continued-thread.spec.md`, retired here)? The check reads marks and cannot read a ground, and the gate has no judge to apply it. That behaviour is neither an architectural behaviour nor an accepted record, so its conflict with criteria 1 and 6 is closed on the criteria (the truth ranking puts the task's criteria first); its reason, that a left-out criterion is no failure of the thread (CTD-B4, CTD-B5), still applies. Options: a) no exception: every finding marked blocking in `Findings` counts, the run goes back once, and a repeat pauses with `block_repeat`, where a person answers `proceed`; b) the check sets aside a finding marked blocking whose text names a left-out criterion by its number and no criterion that is not left out, which also sets aside a defect that names a left-out criterion, as the second scenario of the retired behaviour forbade; c) the reader is told which criteria are left out and marks such a finding not blocking, which changes what the reader reads (out of scope of this task and bound by IRV-B5); d) the gate keeps a judge for threads that leave out a criterion, which the engine refuses together with a check that names a target (HUM-B18) and so needs an engine change this task forbids. Until answered: a

## Left to the plan

- U4: the layout of the check's finding text. HUM-B16 numbers the reason's lines from 1 in the order the check returned them, while IRV-B11 asks for each blocking finding with its own number in the document, so the document's number must be in the finding's text
- U5: the existing assertions that pin a judge session or `verified_by: judge` at this gate, to list in the report with their reasons: `tests/test_judge_reading.py` (lines 181, 255-280), `tests/test_continued_thread.py` (lines 96-141, 172, 239-241, 340-377), `tests/test_independent_review.py` (46 mentions of the unit or the criterion), `tests/test_gate_criteria.py` (lines 120-122, 203-204, 397-404), `tests/test_temperspec.py` (lines 71-105, the seeds), and the files that name the unit, `test_quick_lane_review.py`, `test_quick_lane_runs.py`, `test_code_mode.py`, `test_regeneration_run.py` and `test_outcome_pause_run.py`; all under `plugins/temperspec-tgraph/`
- Two tests prove what no spec states any more: `plugins/temperspec-tgraph/tests/test_judge_reading.py` (line 270, a brief assertion for the review judge, under the id JRD-AC17, which `review-blockers.spec.md` now defines for the check) and `plugins/temperspec-tgraph/tests/test_continued_thread.py` (line 340, the test of the retired exception, whose comment names the retired fifth criterion). Both tests go with the judge; JRD-AC17 is proved by fixture checks and runs. The proof lists of two change notes name the same two criteria: `plugins/temperspec-tgraph/changes/0.9.0.json` (line 382, a released note, left as written) and `plugins/temperspec-tgraph/changes/0.9.1.json` (line 48, the unreleased note E0.9.1-2, which the task does not ask to edit)
- A failure that is not a blocking finding (the inputs, the form, the session record, the commit) on a gate with no judge and two targets: the engine ends a failing result that carries findings in two ways, back to the target the result names, or a refusal that spends a retry and drops the findings (`plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 1195-1205; `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 1862-1878; CBT-B2), and only a failing result with no finding retries as HUM-B15 says. How the reader keeps being retried with the form findings is the plan's; if only an engine change gives it, the plan stops for the owner, as the task allows no engine change
- RBV-B3 against the 50 cases: the form check reads each file and line of a finding in the branch, so a case whose document names a file or line that its fixture workspace lacks would fail `ts-rev-blockers` against a `MET` label. The plan builds each check case with the files its document names and runs all 50; a label never changes, so a case that cannot agree stops the plan for the owner
- The criterion `ts-rev-blockers` in `outcome.json`: its text and `check_method` stay as they are, so that the digest of each of the 50 labels stays current (JCL-B12); `verified_by`, `verifier` and the scale with its seeds are what change
- `plugins/temperspec-tgraph/stamp.json` (line 133) holds an `outcome-unverified-blocker` entry for `ts-rev-blockers`; the regeneration or the operator renews it
- The two oldest cases, `met-ts-rev-blockers` and `unmet-ts-rev-blockers`, hold a `check.json` line for each check-verified criterion, as criterion 5 asks
- The result of the check is built with `back_to` and `cannot_be_met` (`CheckResult`, `plugins/tempergraph/engine/src/tempergraph/contracts.py` lines 895-905), which the helper `checks.result` does not take (`plugins/tempergraph/engine/src/tempergraph/check_helpers.py` lines 95-99)
- Text that has no reader once the judge goes: `judges/independent_review.md`, the `_judge("independent_review", ...)` call and the comment above the gate in `workflow/temperspec/__init__.py` (lines 347-363), the review sentence of `continued.evidence_block` (`workflow/temperspec/continued.py` lines 182-186) and the call `_with_adjustment(..., "review")` (`checks.py` line 4021), the `Base proof:` line the check adds for the review judge (`checks.py` lines 4018-4020), the lines of `plugins/temperspec-tgraph/README.md` (37 and 140) and the seed count of TS-L1 in `plugins/temperspec-tgraph/docs/plans/live-checks.plan.md` (lines 15 and 19)
- The unreleased notes E0.9.1-1 and E0.9.1-2 of `plugins/temperspec-tgraph/changes/0.9.1.json` name the review judge; the task adds one note (E0.9.1-6 is the last, so E0.9.1-7 is free) and says nothing of editing the others
- The gate keeps `loop_budget` 1 and the default `on_budget_spent` `ask` (`contracts.py` lines 207-211), so that IRV-B13's third scenario, an operator's `stop` exiting 3 with the pause, holds
- The audit's rules about check criteria with no consumer (GDR-B8, GDR-B9) will meet a gate whose four criteria all name one check; the plan runs the audit
- The scores in `plugins/temperspec-tgraph/evals/calibration/independent_review/scores.jsonl` are the judge's and stay with the folder; the engine does not read them for a gate with no judge
- The declared minimum engine 0.12.1 and its two tests (criterion 7): no spec states the minimum, so no spec changes

## Reach

- `plugins/temperspec-tgraph/workflow/temperspec/summary.py` (line 147): reads the findings with `review.parse_document` for the pull request text; RVF-B8 is the rule it already follows
- `plugins/temperspec-tgraph/workflow/temperspec/verification.py` (line 121): `read_base_proof`, which `review_check` calls
- `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` (lines 104-118, 151-155) and `plugins/tempergraph/engine/src/tempergraph/package/readiness.py` (lines 59-71): read only a judged gate's calibration folder
- `plugins/temperspec-tgraph/docs/research/check-states-criterion-cannot-be-met.rsrch.md` (line 56): says the judge's repeat of the statement stays valid, which the gate without a judge overtakes; a research note is left as it was written
- `plugins/temperspec-tgraph/docs/specs/side-by-side-runs.spec.md`, `plugins/temperspec-tgraph/docs/specs/code-join.spec.md`, `plugins/temperspec-tgraph/docs/specs/regeneration.spec.md` and `plugins/temperspec-tgraph/docs/specs/pull-request-description.spec.md`: each links `independent-review.spec.md`; no id they link moved
- The `ts-dis-adrpair` leads of the discovery preview name pairs of accepted decision records that name each other with no pointer line each way (among them the two records that `independent-review.spec.md` links, `plugins/temperspec-tgraph/docs/adr/review-independence-is-held-by-inputs-and-the-session-record.adr.md` and `plugins/temperspec-tgraph/docs/adr/a-quick-lane-run-takes-a-bounded-spec-edit-and-the-review-unit.adr.md`); they predate this run and no record is edited here

## Reading list

- `plugins/temperspec-tgraph/docs/specs/review-blockers.spec.md` (RBV-B1 to RBV-B8, JRD-B15, RBV-AC1 to RBV-AC8, JRD-AC17): the behaviours the plan implements
- `plugins/temperspec-tgraph/docs/specs/review-findings.spec.md` (RVF-B4, RVF-B8, RVF-AC4, RVF-AC8): the document rules the check follows
- `plugins/temperspec-tgraph/docs/specs/independent-review.spec.md` (IRV-B9 to IRV-B14, IRV-B27, IRV-B28, IRV-AC9 to IRV-AC14, IRV-AC27, IRV-AC29, the criteria list at its end): the trips and the pause that the fixtures prove with no judge
- `plugins/temperspec-tgraph/docs/specs/judge-reading.spec.md` (JRD-B13, JRD-B14, JRD-B16 to JRD-B19, JRD-AC15, JRD-AC16, JRD-AC18 to JRD-AC21): the briefs the tests pin
- `plugins/temperspec-tgraph/docs/specs/continued-thread.spec.md` (CTD-B2 to CTD-B4, CTD-B7, CTD-AC2 to CTD-AC4, CTD-AC6): the prompts the tests pin
- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 3474-3480, 3943-4021): `review_check`, the code the plan changes
- `plugins/temperspec-tgraph/workflow/temperspec/review.py` (lines 49-62, 101-149, 316-330): the parser, the form check and the step choice
- `plugins/temperspec-tgraph/workflow/temperspec/__init__.py` (lines 345-363): the gate declaration and its comment
- `plugins/temperspec-tgraph/workflow/temperspec/continued.py` (lines 163-199): the evidence block that carries the review sentence
- `plugins/temperspec-tgraph/outcome.json` (lines 2056-2128): the gate's four criteria
- `plugins/temperspec-tgraph/judges/independent_review.md` (lines 1-22): the brief that goes with the judge
- `plugins/temperspec-tgraph/evals/calibration/independent_review/rv-met-01/case.json` (labels, `seed`, `reach`): the form of a case whose labels stay as they are
- `plugins/temperspec-tgraph/evals/checks/independent_review/must-pass/1-none/findings.md` (the folder `evals/checks/independent_review/`): the form check cases take
- `plugins/tempergraph/docs/specs/check-chosen-back-target.spec.md` (CBT-B1 to CBT-B3): how a check names the step and what is refused
- `plugins/tempergraph/docs/specs/criterion-cannot-be-met.spec.md` (CNM-B8 to CNM-B11): how a check states a fact
- `plugins/tempergraph/docs/specs/gate-and-human.spec.md` (HUM-B15 to HUM-B18): the line back, its reason, its budget and the refusal with a judge
- `plugins/tempergraph/docs/specs/repeated-block-pause.spec.md` (RBP-B1, RBP-B2): `block_repeat` for a gate with no judge
- `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B9): the form of check cases
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 1837-1878): where the engine reads the statement and the target
- `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 1182-1230): the refusals of a result
- `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 895-905): the fields of a check's result
- `plugins/tempergraph/engine/src/tempergraph/model/validate.py` (lines 416-423): `on_fail: back` refused with a judge
- `plugins/temperspec-tgraph/tests/test_independent_review.py` (the fixture runs of IRV-AC9 to IRV-AC14, IRV-AC27, IRV-AC29): the runs the plan reuses with no judge
- `plugins/temperspec-tgraph/tests/test_continued_thread.py` (lines 96-141, 239-241, 340-377): the review judge's stand-in and the test of the retired criterion
- `plugins/temperspec-tgraph/tests/test_judge_reading.py` (lines 181, 255-280): the brief assertions of the review judge
- `plugins/temperspec-tgraph/tests/test_gate_criteria.py` (lines 120-122, 203-204, 397-404): the criteria lists and the calibration fixtures' check records
- `plugins/temperspec-tgraph/tests/test_temperspec.py` (lines 71-105): the seeds and their cases
- `plugins/temperspec-tgraph/tests/test_min_engine.py` (line 27): the pinned minimum
- `plugins/tempergraph/engine/tests/test_package_engine_minimum_manifests.py` (line 29): the exact set of minimums
- `plugins/temperspec-tgraph/tempergraph.json` (line 6): the declared minimum
- `plugins/temperspec-tgraph/changes/0.9.1.json` (E0.9.1-1 to E0.9.1-6): where the one note is added
