# Hand-off: tm2

## Problem

A proposal that changes one step with a deterministic check is trialled today by whole workflow runs, 19 to 37 USD each, so a verdict lands far over the cap. This run specifies a trial arm that runs one step and its check on reviewed step cases for both versions, graded by the check alone, with the case review, intake, targets, guards, cost, scope and outcome rules around it, and one decision record that stands beside the two records of the trial. Documents only: no source, test, changelog or package file changed.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/step-level-trials.spec.md` (STT-B1 to STT-B8, STT-AC1 to STT-AC3); `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (PRP-B18 scoped to a target other than a step target)
- G2: `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B10 rewritten, EVS-B32, EVS-AC15)
- G3: `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B30, EVS-B31, EVS-AC16), extracted from `suites.py` lines 255 to 316
- G4: `plugins/tempergraph/docs/specs/trial-case-intake-and-review.spec.md` (TCR-B1 to TCR-B5, TCR-AC1 to TCR-AC3); `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (PRP-B17 amended)
- G5: `plugins/tempergraph/docs/specs/trial-case-intake-and-review.spec.md` (TCR-B6 to TCR-B9, TCR-AC4 to TCR-AC6); `evals draft` and `evals add` are reused as CCI-B1, CCI-B3, CCI-B6 and CCI-B7 state them, `evals harvest` is unchanged and its candidates can start a step draft (LIF-B14, TCR-B9)
- G6: `plugins/tempergraph/docs/specs/step-level-trials.spec.md` (STT-B9 to STT-B13); `plugins/tempergraph/docs/specs/trial-targets.spec.md` (TGT-B3, TGT-B4)
- G7: `plugins/tempergraph/docs/specs/step-level-trials.spec.md` (STT-B1, STT-B4); `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (PRP-B18)
- G8: `plugins/tempergraph/docs/specs/step-level-trials.spec.md` (STT-B14 to STT-B16, STT-AC6)
- G9: `plugins/tempergraph/docs/specs/step-level-trials.spec.md` (STT-B17, STT-B18, STT-AC7); `plugins/tempergraph/docs/specs/trial-comparability.spec.md` (TCO-B4, TCO-AC3)
- G10: `plugins/tempergraph/docs/specs/step-level-trials.spec.md` (STT-B19 to STT-B22, STT-AC8)
- G11: `plugins/tempergraph/docs/specs/step-level-trials.spec.md` (STT-B23 to STT-B26, STT-AC9, STT-AC10); `filed-finding-recurrence.spec.md` read, not changed
- G12: `plugins/tempergraph/docs/adr/step-level-trials-run-beside-whole-run-trials.adr.md`, standing beside the two accepted records by a pointer line in each, and its row in `plugins/tempergraph/docs/adr/README.md`

## Uncertainties closed

- U1: Assumed: no file says how an existing authored case becomes reviewed (`trials.py` lines 72 to 73 never check an authored case, nothing in `engine/src` writes `reviewed_by`, and the `evals/cases.json` of each package holds no review). The rule written is the amended PRP-B17 with a recording verb: a person's `evals review` (TCR-B1 to TCR-B4) is the one transition, and a case with no matching review counts in no trial. If wrong: a one-time migration or a grace rule is added; the behaviours hold.
- U2: Answered: EVS-B10 takes earlier units' values from `inputs` and `suites.py` lines 261 to 280 copies `workspace/` into the repository; VAL-B2 (`plugins/tempergraph/docs/specs/step-values-and-template-keys.spec.md`, lines 107 to 110) renders a file artifact as its path, never its content. So a file an earlier unit wrote is in `workspace/` and its key in `inputs` holds the path. Written in EVS-B10 and its third scenario, so the question is no longer open in the spec.
- U3: Assumed: one digest per arm over the parts criterion 9 lists (the unit's check, the target criterion's text, severity and verifier, the declared tools, the case set); no file gives a recipe, and none of the three digests read (`trials.py` lines 75 to 78, `calibration.py` lines 250 to 252, `proposals.py` lines 539 to 548) covers the check, the criterion fields or the tools. If wrong: one digest per part, so the record holds more members; STT-B18 and TCO-B4 hold.
- U4: Assumed: the criterion guard counts per case (at least `trial.guard_check_cases`, 1, cases), the cost and attempts guards compare the means over all graded step trials of the arm, and the attempts guard has no margin (criterion 6 says "not worse"). If wrong: the attempts guard gains a margin parameter like the cost guard's 15 %; STT-B13 gains a number.
- U5: Assumed: a case with no graded step trial in an arm is listed `ungraded` and is in no pair, and no trial is refused for too few graded pairs, since PRP-B19 already decides `not_shown` with `too_few_pairs` under 8 non-tied pairs. If wrong: a refusal or a reason word of its own is added to STT-B5 and STT-B6.

## Changed documents

- `plugins/tempergraph/docs/specs/step-level-trials.spec.md`: new (prefix STT, 26 behaviours, 10 criteria, four open questions)
- `plugins/tempergraph/docs/specs/trial-case-intake-and-review.spec.md`: new (prefix TCR, 9 behaviours, 6 criteria); a second spec because one would pass 30 KB, split by capability: the trial arm, and the case review and intake
- `plugins/tempergraph/docs/adr/step-level-trials-run-beside-whole-run-trials.adr.md`: new, ten sections, no status table
- `plugins/tempergraph/docs/adr/paired-trial-on-a-fixed-case-set.adr.md`: one pointer line under the title, nothing else
- `plugins/tempergraph/docs/adr/steps-and-their-graders-change-apart.adr.md`: one pointer line under the title, nothing else
- `plugins/tempergraph/docs/adr/README.md`: one row for the new record, status `proposed`
- `plugins/tempergraph/docs/specs/eval-suites.spec.md`: EVS-B10 rewritten in place; EVS-B30 to EVS-B32 and EVS-AC15, EVS-AC16 added; two `Depends on` rows
- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md`: PRP-B17 and PRP-B18 changed in place, no row added (see Left to the plan)
- `plugins/tempergraph/docs/specs/trial-targets.spec.md`: TGT-B3, TGT-B4, TGT-AC3, TGT-AC4 changed in place; two `Depends on` rows; one `Does not own` row
- `plugins/tempergraph/docs/specs/trial-comparability.spec.md`: TCO-B4 and TCO-AC3 added; TCO-B2 and TCO-B3 name TCO-B4; one `Depends on` row and one `Does not own` row; the Purpose names the second cause (collateral, reported here)
- `plugins/tempergraph/docs/specs/README.md`: two index lines for the new specs and the line of TCO extended (the overview links this index)
- `plugins/tempergraph/docs/tasks/tm2.handoff.md`: this note

## Decisions

- The triage note lists no owner decision, so no option was chosen on an answer or a default.
- Stated by the task and taken as given (A1 of the triage note): the prefix `STT` (free at the base), `k` 5 (`trial.step_k`), the minimum of 12 reviewed step cases (`trial.step_min_cases`), `trial.step_cap_usd` with its value left to the plan, the three outcome values and the words for `unknown`.
- A step trial's spent retry budget is graded (a failure of the target), while a pause for a person and an infrastructure failure are ungraded; the first follows `run_step_trial` (`suites.py` line 309), the second is stated in EVS-B31.
- The default target of a trial with no target is `check_first_try(unit)` for a producer proposal whose cluster names a unit with 12 reviewed step cases, the other branches of TGT-B4 unchanged; no package holds a step case today, so no existing default changes.

## Architectural behaviours

- EWB-B2: met. The new specs and the record name no workflow, unit or criterion of a package; each unit and criterion in a scenario is a placeholder.
- EWB-B6: met. The need is written as a general trial arm for any workflow's step with a deterministic check, in engine specs, and every acceptance criterion names an engine fixture and a stand-in executor.

## Inferred behaviours

- EVS-B31: the status `infra_failed` for a step trial; read in `plugins/tempergraph/engine/src/tempergraph/improve/suites.py` (lines 306 to 316), where a run failed for infrastructure is graded `failed` by code today, with EVS-B26 as the model; criterion 5 asks for ungraded
- EVS-B32: a unit with no judge graded by code; read in `plugins/tempergraph/engine/src/tempergraph/improve/suites.py` (lines 194 to 204, `grade`) and EVS-B16
- STT-B16: a step trial's spend counts in the month's trial spend; read in `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` (lines 260 to 263, `month_spend` sums every trial record's spend) and PRP-B7
- STT-B25: `improve open` refuses a proposal whose trial ended `aborted`; read in `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (lines 1088 to 1090: only `shown_better`, or a drafted one never trialled, opens)
- STT-B5, STT-B13: the `ungraded` listing, the per-case criterion guard and the attempts guard with no margin (U4, U5); precedent in PRP-B18 (guards of one case) and PRP-B19
- STT-B8: `no_noise_floor` applies to `regressed` as well as `shown_better`; criterion 5 says "a verdict needs one"
- TCR-B1, TCR-B2: the verb `evals review` and its two address forms; precedent LPC-B1 and `evals label` (`cli/improve.py` lines 125 to 135) for a person-only record, PRV-B13 for the caller
- TCR-B6, TCR-B7: the `--step` and `--item` forms and the folder `evals/steps/<unit>/<case>/`; precedent CCI-B1, CCI-B6 and `cli/improve.py` lines 103 to 113, 549 to 583
- TCR-B9: a harvest candidate is left as it was by a step draft; precedent CCI-B3 (a draft writes nothing outside its own folder) and LIF-B14
- TGT-B4: the new first branch; read in `trials.py` lines 335 to 339 for the branches it precedes
- PRP-B18: scoped to a target other than a step target, so that its child-run arms and its pause rule do not meet STT-B1 and STT-B4

## Open questions

- Does the number of attempts under the check alone predict the attempts of a real run, where a judge's remarks reach the step? Options: a) step-only evidence, with the scope and the outcome field (STT-B19, STT-B22); b) a whole-run trial before any pull request. Until answered: a
- What does a step trial cost, and what is the default of `trial.step_cap_usd`? Options: a) the live-suite default of EVS-B14 (20 USD), provenance `default_no_data`; b) the whole-run trial cap (200 USD). Until answered: a
- How many reviewed cases are enough for a mapped step, whose cases are items? Options: a) 12 as for any step; b) a number per distinct item shape. Until answered: a
- Where does whole-run evidence come from while a workflow has no whole-run case? Options: a) `outcome` stays `unknown`; b) the owner writes whole-run cases first. Until answered: a

## Left to the plan

- U6 (Detail): the cost of a step trial and the default of `trial.step_cap_usd` have no data; the estimate is `unknown` until a step A/A record exists (STT-B14).
- U7 (Detail): where whole-run evidence comes from while a workflow has no whole-run case; STT-B20 reads the latest whole-run trial of the proposal and writes `unknown` when there is none.
- `improvement-proposals.spec.md` is at its 30 KB limit (about 30,670 bytes before this run and no more after it), and its PRP-B17 sentence is now under 500 characters while PRP-B18's was over 500 at the base and still is; splitting that spec by capability is a later task.
- PRP-B17 says only a reviewed case counts; what makes a case reviewed (the digest, the lapse, the person-only record) is TCR-B1 to TCR-B4, and the spec has no room for a link back, so the plan builds them together (slice 1). PRP-B23 lets the loop trial a proposal under "the trial cap"; for a trial on a step target that cap is `trial.step_cap_usd`, which the plan states where the loop reads it.
- Under the amended PRP-B17 the `evals/cases.json` of each package under `plugins/` holds no review, so those cases count in no trial and in no workflow suite (`workflow_cases`, `suites.py` lines 141 to 160, reads the same case set) until a person runs `evals review`; fixtures that set `reviewed_by` by hand, such as `tests/test_proposals.py` lines 444 to 448, hold no digest.
- Whether the run records the commit a step started from (TCR-B6) and what `evals draft --step` says when it does not, as CCI-B4 says for a judged attempt; whether a mapped unit needs `--item` and what the verb does without it.
- What a check's "reference" is in the engine's model (STT-B17 names `check_reference`) and how the plan tells which parts a patch edits (a classification of the patch or a comparison of the two packages' parts).
- The parameter keys `trial.step_k`, `trial.step_min_cases` and `trial.step_cap_usd` in `params.py` with provenance `default_no_data`, and whether the step cap has a per-workflow key like `improvement.trial_cap_usd`.
- How `improve aa` takes the step target, what kind its record has and how a trial finds the latest A/A record by case-set digest (`noise_floor`, `trials.py` lines 266 to 269).
- STT-B20 reads the latest whole-run trial of the proposal that ended `shown_better`, `not_shown` or `regressed`; the plan finds it among the trial records (a whole-run record holds no `scope`).
- What the loop's own trial (PRP-B23) and its summary print of the scope and the outcome, and the exact wording of the refusals of STT-B14, STT-B17 and TCR-B5.
- What `evals run --kind step` does with a step case that is not reviewed (this run leaves suites ungated for step cases).
- The record check lists pairs of accepted records that name each other with no pointer line, for example `improvement-closes-through-measured-proposals` with the two records this run touched; they exist at the base, and the task bars any edit to a record beyond the two pointer lines, so they stay.
- Failure and removal cases: a case removed or edited between an A/A run and a trial (the digest differs, so `no_noise_floor`); two trials of one unit at once; a step trial interrupted by a stop; a unit whose check reads files outside its workspace.

## Reach

- `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` (lines 104 to 113, 433 to 447): `gate_spec` raises for a unit with no judge and `current_binding` calls it, so `step_binding` (`suites.py` lines 169 to 184) fails for such a unit until it is changed
- `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (lines 539 to 548, 1077 to 1111): `package_digest` leaves `evals/` out; `open_pr` and the pull request body read the trial record
- `plugins/tempergraph/engine/src/tempergraph/improve/params.py` (lines 97 to 110): where the trial parameters and their sources are declared
- `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` (lines 99 to 152, 186, 544 to 583, 802 to 811): the `evals` parsers and the case verbs, the `--target` help and `improve show`
- `plugins/tempergraph/engine/src/tempergraph/improve/intake.py` (lines 564 to 650) and `plugins/tempergraph/engine/src/tempergraph/improve/harvest.py` (lines 25 to 26, 84 to 130): the draft and add verbs and the harvest candidates a step draft reuses
- `plugins/tempergraph/skills/evals/SKILL.md` and `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: describe `evals draft` and `evals add`; kept true to the CLI

## Reading list

- `plugins/tempergraph/docs/specs/step-level-trials.spec.md` (STT-B1 to STT-B26): the trial arm the slices build
- `plugins/tempergraph/docs/specs/trial-case-intake-and-review.spec.md` (TCR-B1 to TCR-B8): the review, the minimum and the intake the first and third slices build
- `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B10, EVS-B16, EVS-B26, EVS-B30 to EVS-B32): the case form, the step trial and its statuses
- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (PRP-B7, PRP-B8, PRP-B17 to PRP-B19, PRP-B21, PRP-B22, PRP-B25): the whole-run rules the arm follows
- `plugins/tempergraph/docs/specs/trial-targets.spec.md` (TGT-B3, TGT-B4): the judge-free targets and the default target
- `plugins/tempergraph/docs/specs/trial-comparability.spec.md` (TCO-B2 to TCO-B4): the `not_comparable` decision for a changed grader
- `plugins/tempergraph/docs/adr/step-level-trials-run-beside-whole-run-trials.adr.md`: the reasons, the forces and the assumptions to check once a step trial has a cost
- `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` (lines 30 to 34, 53 to 78, 101 to 125, 253 to 269, 324 to 406, 508 to 526, 565 to 594): the whole-run trial the arm sits beside
- `plugins/tempergraph/engine/src/tempergraph/improve/suites.py` (lines 100 to 160, 169 to 215, 255 to 316): the case reader, the grading and the step runner
- `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` (lines 104 to 113, 433 to 447): why a unit with no judge fails today
- `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (lines 539 to 548, 1077 to 1111): the digest, the pull request opening and its body
- `plugins/tempergraph/engine/src/tempergraph/improve/params.py` (lines 97 to 110): the parameter catalogue
- `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` (lines 99 to 152, 186, 544 to 583, 802 to 811): the verbs to extend
- `plugins/tempergraph/engine/src/tempergraph/improve/intake.py` (lines 564 to 650): the add and the draft of a judged case
- `plugins/tempergraph/engine/tests/test_eval_suites.py` (lines 166 to 187, 259 to 263): the step-trial tests that exist
- `plugins/tempergraph/engine/tests/test_proposals.py` (lines 444 to 448, 601 to 615): the case-set fixture and the no-reviewed-case refusal
- `plugins/tempergraph/engine/tests/test_trial_comparability.py`: the tests TCO-B4 extends

## Build order

Eight slices, each about 15 USD, each landing and passing alone and in this order. A test that proves a criterion carries its id. The first slice also adds the change note, kind `added`, to the open version's notes file under `plugins/tempergraph/engine/src/tempergraph/data/changelog/`; no test pins a fixed note id.

1. The case form and the review gate. Builds: EVS-B10, EVS-B32, TCR-B1 to TCR-B4 and PRP-B17 as amended. Files: `improve/suites.py` (`StepCase` gains `item`, `origin`, `reviewed_by`, `reviewed_digest`; `step_cases` reads a unit with no judge; `step_binding` and the grading for a unit with no judge), `improve/trials.py` (`case_set`, lines 72 to 74, counts a case only when its digest matches, whatever its origin), a new `improve/review.py` (the digest and the record), `cli/improve.py` (`evals review`), the skill and the guide for the verb, and the tests `tests/test_eval_suites.py`, `tests/test_proposals.py` (fixture reviewed through the verb) and a new `tests/test_trial_case_review.py`. Proof: EVS-AC15, TCR-AC1, TCR-AC2, with PRP-AC4 and PRP-AC5 unchanged. Must not run beside: a run that edits `trials.py`, `suites.py` or the `evals` parsers of `cli/improve.py`, or `eval-suites.spec.md`, `improvement-proposals.spec.md` or the skill.
2. The step trial's statuses. Builds: EVS-B30 and EVS-B31. Files: `improve/suites.py` (`run_step_trial`: an infrastructure failure is `infra_failed`, a pause `paused`, a refusal `invalid`) and `tests/test_eval_suites.py`, which pins the fresh repository, the removed back targets and fallback and each status. Proof: EVS-AC16. Must not run beside: slices 1 and 5, which edit the same file.
3. The intake verbs. Builds: TCR-B6, TCR-B7, TCR-B9 and the draft and case part of TCR-B8. Files: `improve/intake.py` (step draft and step add), `cli/improve.py` (`evals draft --step`, `evals add --step`), the skill and the guide, `tests/test_eval_harvest_replay.py` (stays green) and a new `tests/test_step_case_intake.py`. Proof: TCR-AC4, TCR-AC5 and the canary of TCR-AC6 up to the case. Must not run beside: slice 1 (the same parsers), and a run that edits `calibration-case-intake.spec.md` or `calibration-case-comparison.spec.md`.
4. The step target names and the grader refusal. Builds: STT-B17 and TGT-B3. Files: `improve/trials.py` (`TARGET` line 31 gains the three names; the refusal before spend after line 355 names the changed parts by the closed words; a step target that passes the refusal stops with a refusal that the arm is not built, until slice 5), `improve/proposals.py` (which parts a patch edits), `cli/improve.py` (the `--target` help, line 186) and a new `tests/test_step_grader_guard.py`. Proof: the refusal half of STT-AC7 and TGT-AC3. Lands alone because no step target can run yet. Must not run beside: slices 5 to 8.
5. The step arm and its targets. Builds: STT-B1 to STT-B6, STT-B9 to STT-B13, the digests of STT-B18, TCO-B4 and TCR-B5. Files: a new `improve/step_trials.py` (k trials per case in turn, grading by the check alone, ungraded rows, pairs), `improve/suites.py` (`run_step_trial` with no judge session and no judge state), `improve/trials.py` (`trial()` dispatch, guards, decision, digests), `improve/params.py` (`trial.step_k`, `trial.step_min_cases`), `tests/test_step_level_trials.py` and `tests/test_trial_comparability.py`. Proof: STT-AC1, STT-AC2, STT-AC4, STT-AC5, the digest half of STT-AC7, TCO-AC3 and TCR-AC3. Must not run beside: slices 2, 4, 6, 7 and 8.
6. The A/A run, the noise floor, the estimate and the cap. Builds: STT-B7, STT-B8 and STT-B14 to STT-B16. Files: `improve/trials.py` (`aa` takes a step target, `noise_floor` finds a record by case-set digest, the estimate and its refusal, the cap that decides `aborted`, `month_spend` counting step spend), `cli/improve.py` (`improve aa --target`), `improve/params.py` (`trial.step_cap_usd`) and `tests/test_step_level_trials.py`. Proof: STT-AC3, STT-AC6. Must not run beside: slices 5 and 7.
7. The outcome field and its texts. Builds: STT-B19 to STT-B26. Files: `improve/trials.py` (`scope`, `outcome`, the whole-run evidence read, `lowered` deciding `regressed`, `result_text` lines 508 to 526), `improve/proposals.py` (the pull request body before line 1074), `cli/improve.py` (the printed words), the loop's text where it words a result, and fake-host tests in `tests/test_proposals.py` and `tests/test_step_level_trials.py`. Proof: STT-AC8, STT-AC9, STT-AC10. Must not run beside: slices 5 and 6.
8. The default target. Builds: TGT-B4. Files: `improve/trials.py` (the default, lines 335 to 339), `cli/improve.py` (the help, line 186) and the target tests. Proof: TGT-AC4. Last, so that the default never picks an arm that is half built. Must not run beside: slices 4 to 7.
