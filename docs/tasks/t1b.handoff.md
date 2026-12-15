# Hand-off: t1b

## Problem

A trial of a grader proposal whose patch leaves a labelled case unscorable can end `shown_better` on the pairs that remain, and a trial on first-pass yield of a gate that has a judge starts by default and with a judge nobody has validated. The specs now give the first trial a verdict of its own, `not_comparable`, that no reader treats as better, and make the second target wait for a `reliable` and `accepted` judge, with `run_cost` as the default target on a judged gate.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/trial-comparability.spec.md` (TCO-B1, TCO-B2, TCO-B3; TCO-AC1, TCO-AC2: the verdict `not_comparable` with the reason `unscorable_cases`, no draft pull request from it, a new trial of its proposal), with `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md` (PCI-B11 narrowed to the counts, PCI-B17 extended to the funnel, PCI-AC12 and PCI-AC19 reworded, one `Does not own` row) and the pointers in `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (PRP-B13, PRP-B19)
- G2: `plugins/tempergraph/docs/specs/trial-targets.spec.md` (TGT-B1, TGT-B2, TGT-B3, TGT-B4; TGT-AC1, TGT-AC2, TGT-AC3, TGT-AC4: the refusal of `first_pass_yield(unit)` on a judged gate, its message, the targets that stay open and the default `run_cost` on a judged gate), with the pointer in PRP-B20 of `plugins/tempergraph/docs/specs/improvement-proposals.spec.md`
- G3: `plugins/tempergraph/docs/specs/trial-targets.spec.md` (TGT-B1 for the three judge-graded targets and the `accepted` half, TGT-B4 for the default target of a grader proposal, of a proposal with no unit and of a unit with no judge), extracted from `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` before the task's change was written

## Uncertainties closed

- U1: Assumed: a gate has a judge when the workflow declares one for it (`plugins/tempergraph/engine/src/tempergraph/improve/calibration.py`, lines 104-113 and 151-155), and the rules are written for a target that names a unit, the form AC 3 and AC 4 state; a proposal whose cluster names no unit already takes `run_cost` by default (`plugins/tempergraph/engine/src/tempergraph/improve/trials.py`, line 337), and a bare `first_pass_yield` (accepted by the pattern at lines 31-32, measured over the first gate record of the run at lines 171-174) gets no behaviour and goes to the plan. If wrong: a person can start a bare `first_pass_yield` trial on a workflow whose first gate has an unvalidated judge, and the refusal needs one more behaviour (triage A3).
- U2: Answered: no reader of the verdict reads an unknown word as better. The decision is copied into the proposal's state (`plugins/tempergraph/engine/src/tempergraph/improve/trials.py`, lines 394 and 471) and every reader compares it with an enumerated list: the states a trial starts from (`trials.py`, lines 330 and 407), the proposal states (`plugins/tempergraph/engine/src/tempergraph/improve/proposals.py`, line 39), `improve open` (`proposals.py`, lines 1088-1090), the loop's pull request (`plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py`, line 189), the live states (`autonomy.py`, lines 24 and 105-110) and the funnel (`plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py`, lines 94-97 and 152-153). The ones that name a verdict word change (the closed set at `trials.py` line 34, the two start states, `STATES`, the funnel); the others treat the new word as they treat `not_shown`. Not readers of a trial verdict: `plugins/tempergraph/engine/src/tempergraph/improve/report_sets.py` (lines 45-48, the words of an operator's decision), `plugins/tempergraph/engine/src/tempergraph/improve/bench.py` (lines 383-405, `decide` with no listed case) and the monitor and workflow plugins (no verdict word in them).

## Changed documents

- `plugins/tempergraph/docs/specs/trial-targets.spec.md`: new
- `plugins/tempergraph/docs/specs/trial-comparability.spec.md`: new
- `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md`: PCI-B11, PCI-B17, PCI-AC12, PCI-AC19, one `Does not own` row
- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md`: PRP-B13 (the state), PRP-B19 and PRP-B20 (pointers), two `Depends on` rows
- `plugins/tempergraph/docs/specs/workflow-lessons.spec.md`: LSN-B4 and one `Depends on` row, collateral by consequence: the base targets a retirement trial at first-pass yield only through the default target, which is now `run_cost` on a judged gate
- `plugins/tempergraph/docs/specs/README.md`: the index lines of the two new specs (the overview's OVR-AC2 names every spec once)

## Decisions

- The triage note lists no owner decision, so none was asked and none took a default.
- The task puts the grader verdict in `proposal-case-isolation.spec.md`. The verdict and its readers sit in `trial-comparability.spec.md` instead: with them the case-isolation spec measured 31,194 bytes against the 30,720 budget, so the rule to split by capability applies. PCI-B11 is narrowed in the case-isolation spec as the task says, and PCI-B17 counts the new verdict in the funnel.
- The verdict word `not_comparable`, its reason `unscorable_cases` and the default `run_cost` on a judged gate are stated by the task (AC 1, AC 4; the owner's decision of 2026-12-15).
- PRP-B13 names the proposal's state as the decision of its last trial instead of listing the decision words, so that a decision word is defined once (PRP-B19, TCO-B1). Its sentence was 627 characters on the base and is 606 now; the check lists it as a lead (over 500). It was not cut further: what remains is the list of the record's fields, each an existing rule that no criterion of the task changes, and `improvement-proposals.spec.md` had 54 free bytes on the base, too few to split the behaviour in two.
- AC 2's "No text holds a case id, label, criterion or fixture text" is met for the texts that leave the machine or add up trials: PCI-B16 (result comment, pull request body) and PCI-B17 (loop report) give counts only. PCI-B10 is not narrowed: the output of `improve trial` and the record that `improve show` prints keep each listed case's id, the person who relabels needs them, and AC 2 asks for the verdict to appear "exactly where the verdict is shown today".
- Triage assumptions A2 and A4 held as written; A3 is closed under U1; A1 is the open question below.
- The check preview lists seven pairs of decision records as leads (for example `improvement-closes-through-measured-proposals` with `paired-trial-on-a-fixed-case-set`). Every pair is between records the base branch holds; this run created or changed no decision record, and the task puts any new decision record out of scope.

## Architectural behaviours

- EWB-B2: met. The new and changed lines name only engine verbs, metrics and words (`improve trial`, `evals bar`, `labels grades`, `run_cost`), no workflow and no identifier a package declares; `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md` is as the base branch holds it.
- EWB-B6: met. The rules are stated for any workflow with a gate that has a judge, and are proven with fixtures of the engine.
- EWB-B7: met. Nothing written is for one workflow only.

## Inferred behaviours

- TGT-B1: the `accepted` half and the three judge grades are read in `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` (lines 33, 307-321 and 341-344); the `reliable` half is tested by `plugins/tempergraph/engine/tests/test_proposals.py` (lines 499-505, an unmeasured judge on `gate_pass` spends nothing); JCL-B17 states `accepted` beside the grade for judge-graded trial targets. The task asks only for the first-pass-yield case
- TGT-B3: that `run_cost` and `label_agreement(gate)` are held for no judge's grade or state is read in `trials.py` (lines 33, 341-344 check the three judge-graded targets only; lines 353-356 and 399-431 take the grader path with no judge check); AC 3 says only that they keep their behaviour
- TGT-B4: the default for a proposal whose cluster names no unit (`run_cost`) and for a grader proposal (`label_agreement`) is read in `trials.py` (lines 334-337); no test asserts a default `target_metric` (a search of `plugins/tempergraph/engine/tests` for `first_pass_yield` and `target_metric` finds no such assertion), and the two tests that run a default trial on a judged unit are named under "Left to the plan"
- TGT-B2: that `labels grades <workflow>` shows the grade and `evals bar <workflow>` the state is read in FBK-B13 and JCL-B18; AC 3 names both verbs without the pairing
- PCI-B17: the keys `not_comparable` and `not_comparable_unscorable` and the text segments follow `shown_better_unscorable` (`plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py`, lines 94-97 and 152-153); the task asks only that the funnel count the verdict apart
- TCO-B2: the exit 2 of `improve open` is read in `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` (lines 794-795) and `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (lines 1635-1637); AC 1 says only that it refuses as it refuses `not_shown`
- PRP-B13: the proposal's state is the decision of its last trial because a trial's decision is copied into it (`trials.py`, lines 394 and 471), so the new word needs no further edit
- LSN-B4: reworded to the default target of its unit (TGT-B4); no code or test of the engine names LSN-B4 (searched `plugins/tempergraph/engine`)

## Open questions

- Does the record `plugins/tempergraph/docs/adr/paired-trial-on-a-fixed-case-set.adr.md` stand as an accepted record that TCO-B1 and PRP-B19 contradict? Its Status row says `proposed`, so the task and the triage note take no accepted record (A1); the check reads a record as accepted when the base branch holds it and no record replaces it (ABH-B9), whatever its Status row says. Read as accepted, its decision (a sign test on the out-of-sample non-tied pairs of a trial on a fixed case set) holds unchanged for every trial that lists no unscorable case, and TCO-B1 covers a trial whose case set is no longer the fixed one, which the record does not address; no conflict was found, and no record was written or changed. Options: a) keep this reading; b) read the record as contradicted and decide, as ABH-B10 says, between a record that replaces it whole and keeping it, which stops the task for a changed request. Until answered: a

## Left to the plan

- U3 (Detail): how stored records are read after the change: a `shown_better` trial record from before that lists unscorable cases (the funnel's `shown_better_unscorable` keeps summing them, `loop_report.py` lines 94-97; a pull request body built from it still states their count, PCI-B16, `proposals.py` lines 1059-1067), a proposal in `not_shown` that may be trialled, and records that hold no new word
- U4 (Detail): the exact refusal wording of TGT-B2 when both conditions fail, and the wording for `gate_pass`, `criterion_met` or `outcome_met` on a gate with no judge or whose grade cannot be read, which reads `unscored` today (`trials.py`, lines 315-316)
- A bare `first_pass_yield` target with no unit: TGT-B1 states `first_pass_yield(unit)` only, so the plan decides whether to treat it as judged when any gate has a judge (triage A3, the task's proposed design) or to keep it as on the base; the pattern accepts it (`trials.py` lines 31-32) and the measure takes the run's first gate record (lines 171-174), so "any judged gate" and "every judged gate" would refuse different trials. The check "has a judge" must not raise for a unit the workflow does not declare, for the outcome gate or for no unit (`calibration.gate_spec` raises, lines 104-113)
- A grader proposal whose cluster names no unit: the default builds `label_agreement(None)` (`trials.py`, lines 336 and 356) and the calibration check refuses it (lines 430-431); no behaviour written
- Existing tests that the task's rule lets change: `test_a_trial_decides_on_paired_cases` and `test_in_sample_case_is_reported_apart` (`plugins/tempergraph/engine/tests/test_proposals.py`, lines 473-526, a default trial on a judged unit that now takes `run_cost`, so the table of PRP-B6 stays proven only on a unit whose gate has no judge or on an explicit target), the assertions at lines 246 and 257 of `plugins/tempergraph/engine/tests/test_grader_trial_case_set.py` (PCI-B11 and its criterion PCI-AC12), the funnel test at lines 69-84 of `plugins/tempergraph/engine/tests/test_unscorable_counts.py` (PCI-AC19, hand-written `shown_better` records that list cases), and the decision cases at lines 263-264 and 285-286 of `plugins/tempergraph/engine/tests/test_autonomy.py`, which gain `not_comparable`
- The loop's own trial at autonomy `trial` passes no target (`autonomy.py`, lines 176-177), so on a judged unit it now trials on `run_cost`; the comment it posts and the funnel read that trial like any other
- Words that say what the code now does and are not specs: the paragraph at line 142 of `plugins/tempergraph/docs/guides/improving-workflows.guide.md` (the decision counts the pairs that exist only; `shown_better_unscorable`) and the `--target` help at line 186 of `cli/improve.py`
- The change note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json` is the task's and is not written here
- A second `improve trial` of a proposal that again lists cases ends `not_comparable` as TCO-B1 states; two trials of one proposal at once meet the same state check as on the base (`trials.py`, lines 330 and 407)

## Reach

- `plugins/tempergraph/engine/src/tempergraph/improve/bench.py` (lines 383-405): `pair` calls `decide` for `evals bench report --pair` (EVS-B28) with no listed case; `decide` must stay as it is
- `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` (lines 104-118, 151-155, 985-1001): `gate_spec`, `judged_gates` and `has_score`, which the judge check and a "has a judge" test would call
- `plugins/tempergraph/engine/src/tempergraph/improve/reliability.py` (line 321): `report`, which gives the grade the refusal reads
- `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B28): names `not_shown` for `--pair` by PRP-B19; true after the change, no edit

## Reading list

- `plugins/tempergraph/docs/specs/trial-targets.spec.md` (TGT-B1 to TGT-B4, TGT-AC1 to TGT-AC4): the refusal of a judge-graded target, its message, the targets that stay open and the default target
- `plugins/tempergraph/docs/specs/trial-comparability.spec.md` (TCO-B1 to TCO-B3, TCO-AC1, TCO-AC2): the verdict `not_comparable`, no pull request from it and a new trial of its proposal
- `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md` (PCI-B9 to PCI-B11, PCI-B15 to PCI-B17, PCI-AC12, PCI-AC19): the listed cases, their texts and the funnel
- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (PRP-B8, PRP-B13, PRP-B19, PRP-B20, PRP-B23, PRP-B25, PRP-AC4): the pointers, and the rules of the readers that stay as they are
- `plugins/tempergraph/docs/specs/workflow-lessons.spec.md` (LSN-B4): the retirement trial on the default target
- `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` (lines 31-34, 101-125, 307-344, 399-473, 483-514): the target pattern, the closed set, `decide`, the judge check, the default target, the grader trial and the texts
- `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (lines 39, 1036-1074, 1077-1111): the proposal states, the pull request body and `open_pr`
- `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` (lines 24, 105-116, 163-194): the loop's trial and pull request
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py` (lines 90-98, 146-153): the funnel and its text line
- `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` (lines 186, 745-793): the `--target` help, the output of `improve trial`, `improve open` and `improve show`
- `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` (lines 104-118, 151-155, 985-1001): the judged gates and the `accepted` check
- `plugins/tempergraph/engine/src/tempergraph/improve/reliability.py` (line 321): the grade
- `plugins/tempergraph/engine/tests/test_proposals.py` (lines 443-526): the fixtures `cases`, `fake_runner` and `drafted`, and the tests that run a default trial on a judged unit
- `plugins/tempergraph/engine/tests/test_grader_trial_case_set.py` (lines 232-258): the grader trial that lists cases and pins `shown_better` and `not_shown`
- `plugins/tempergraph/engine/tests/test_unscorable_counts.py` (lines 31-84): the funnel test
- `plugins/tempergraph/engine/tests/test_autonomy.py` (lines 255-341): the loop's pull request on each decision
- `plugins/tempergraph/engine/tests/test_spec_form.py` (lines 18-22, 90-95): the form check and the index check every spec meets
- `plugins/tempergraph/docs/guides/improving-workflows.guide.md` (line 142): the paragraph on unscorable cases
