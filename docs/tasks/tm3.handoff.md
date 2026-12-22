# Hand-off: tm3

## Problem

A design review found that the specs of step-level trials let a guard fire on noise, let a pause, a narrowed step or a lower cost win, spend before a noise run exists, and leave the strength of a verdict unstated. This run corrects the specs and the record before anything is built on them: rate guards with margins, pauses counted against their arm, `expect` in a first-attempt pass, cost as a guard only, a noise run and a discriminating share before spend, the cases that count, the chance of a verdict and the outcome rule. Documents only: no source, test, configuration or changelog file changed.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/step-level-trials.spec.md` (STT-B13 as the cost guard, new STT-B27 check guard, new STT-B28 attempts guard, STT-B6, STT-AC5); the worked examples with numbers are the scenarios of STT-B27 and STT-B28
- G2: `plugins/tempergraph/docs/specs/step-level-trials.spec.md` (STT-B4, STT-B5, STT-B23, STT-AC2); `plugins/tempergraph/docs/specs/trial-comparability.spec.md` (new TCO-B5, TCO-AC4, TCO-B2 and TCO-B3 name it); `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B31 scoped to a suite run, EVS-AC16)
- G3: `plugins/tempergraph/docs/specs/step-level-trials.spec.md` (STT-B9, STT-B10, STT-B11, STT-B12, STT-B1, STT-AC4); `plugins/tempergraph/docs/specs/trial-targets.spec.md` read and not changed (TGT-B3 names a step target through STT-B9, TGT-B4 names `check_first_try`, neither names `step_cost`)
- G4: `plugins/tempergraph/docs/specs/step-trial-evidence.spec.md` (new spec: STT-B7 and STT-B8 moved and rewritten, STE-B1 to STE-B4, STE-AC1 to STE-AC4); `plugins/tempergraph/docs/specs/step-level-trials.spec.md` (STT-B14 reads the A/A record, which STT-B8 now guarantees, STT-AC3)
- G5: `plugins/tempergraph/docs/specs/step-trial-evidence.spec.md` (STE-B7 with the table of chances, STE-B8 with the words on `not_shown`, STE-AC6)
- G6: `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (PRP-B17 in place); `plugins/tempergraph/docs/specs/step-trial-evidence.spec.md` (STE-B5, STE-B6, STE-AC4, STE-AC5); `trial-case-intake-and-review.spec.md` read and not changed
- G7: `plugins/tempergraph/docs/specs/step-level-trials.spec.md` (STT-B20, STT-B24 scenario, STT-B29, STT-B30, STT-AC8, STT-AC9, STT-AC11); `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (PRP-B8 in place)
- G8: `plugins/tempergraph/docs/specs/step-level-trials.spec.md` (STT-B3, STT-AC1) and `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B10, EVS-AC16)

## Uncertainties closed

- U1: Assumed: each new default is a guess with provenance `default_no_data` (IMD-B23, `plugins/tempergraph/docs/specs/improvement-data.spec.md` lines 198-206): `trial.step_guard_check` 0.10, `trial.step_guard_attempts` 0.15, `trial.step_ungraded_margin` 0.10, `trial.step_min_discriminating` 0.5, and `trial.step_aa_cap_usd` taking the value of `trial.step_cap_usd` until the owner sets one; each has its one sentence of why in the new record. If wrong: the numbers of the worked examples change and the behaviours hold.
- U2: Assumed: `trial.step_min_cases` stays 12 and its chance stands beside it (STE-B7: 63 % on 12 cases alike and 32 % on a mixed set at an effect of 0.5 to 0.75, both below 70 %, so the smallest number that gives 70 % on the mixed set is above 12 and was not computed). The table was computed by hand with the exact sign test of PRP-B19 at `trial.alpha` 0.05, `k` 5 and 8 non-tied pairs, and it reproduces the review's 63, 13 and about 2 percent. If wrong: the owner raises the number, and TCR-B5 and its scenarios (11 and 12), the 12-case examples of STT-B14 and STT-AC1 and TGT-B4's scenarios take it, and the table is recomputed.
- U3: Assumed: criterion 2 holds for both targets, so an ungraded step trial is no first-attempt pass and counts as one more than the most attempts the retry budget allows (STT-B4, STT-B10, STT-B11), is in no criterion share and no cost, and every case pairs on all its step trials, so no case is listed `ungraded` any more (STT-B5); EVS-B31's "no rate" is scoped to a suite run, because it would contradict STT-B4 otherwise. Read in `plugins/tempergraph/docs/specs/step-level-trials.spec.md` (as landed STT-B4, STT-B5, STT-B11) and `plugins/tempergraph/docs/specs/eval-suites.spec.md` lines 65-71. If wrong: `check_attempts` stays over graded trials only and STT-B11 loses one clause.
- U4: Assumed: one in-sample rule for both kinds of trial, because PRP-B17 is the one place both read it (`plugins/tempergraph/engine/src/tempergraph/improve/trials.py` lines 81-86 and 101-108 mark and drop in-sample pairs for both, from the cluster's threads only). A case is in-sample when it was harvested from a thread the proposal's record lists, as read by the cause analysis or shown to the proposer (STE-B5, PRP-B17). If wrong: a whole-run trial keeps the cluster rule and PRP-B17 splits in two, which needs room in a spec that has none.
- U5: Assumed: "could be non-tied" is read before spend from the A/A step record: the out-of-sample reviewed cases flagged discriminating are counted against `trial.min_pairs` (STE-B6); origin alone gives only an upper bound. The refusal applies to a trial on a step target, since only a step A/A record holds the flags. If wrong: the count reads origin and the A/A flags only set the share of STE-B4.
- U6: Assumed: a proposal "drafted with its verdict" is the proposal left `shown_better` with the words of STT-B21 and no pull request (no new state: `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` line 39-40 holds the states and PRP-B8 keeps a `shown_better` proposal that `open` can rerun), and the listing is `improve backlog` (STT-B30), because `attention` reads status documents only (`plugins/tempergraph/docs/specs/engine-cli.spec.md` line 119). If wrong: `attention` lists it and CLI-B6 and CLI-B20 change.
- U7: Answered: no accepted record is contradicted by criterion 7 (`plugins/tempergraph/docs/adr/improvement-closes-through-measured-proposals.adr.md` lines 5, 16, 41, 45: no level merges and the loop closes through a person; `plugins/tempergraph/docs/adr/first-release-is-simple-trusted-workflows-on-one-machine.adr.md` lines 80, 87: the loop never merges). Only the spec rule PRP-B8 changes, in place (`plugins/tempergraph/docs/specs/improvement-proposals.spec.md` line 149).

## Changed documents

- `plugins/tempergraph/docs/specs/step-trial-evidence.spec.md`: new (prefix STE; STT-B7 and STT-B8 moved here with their ids and rewritten, STE-B1 to STE-B8, STE-AC1 to STE-AC6)
- `plugins/tempergraph/docs/specs/step-level-trials.spec.md`: STT-B1, B3, B4, B5, B6, B9 to B14, B20, B23, B24 (scenario), new B27 to B30, ACs; B7 and B8 moved out; one `Does not own` row; the Purpose names the new record
- `plugins/tempergraph/docs/specs/trial-comparability.spec.md`: new TCO-B5 and TCO-AC4; TCO-B2, TCO-B3 and the Purpose name it
- `plugins/tempergraph/docs/specs/eval-suites.spec.md`: EVS-B10 and EVS-B31 reworded in place, EVS-AC16; the words "whether or not its gate has a judge" of EVS-B10 became "with a judge or none" (same rule, collateral wording) so that its sentence stays under 500 characters
- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md`: PRP-B17 and PRP-B8 in place, net length +5 bytes by count of the replaced words (the file held 30,668 of 30,720 bytes)
- `plugins/tempergraph/docs/specs/README.md`: the row of step-level-trials corrected, one row for the new spec
- `plugins/tempergraph/docs/adr/step-level-trials-run-beside-whole-run-trials-with-a-stated-strength.adr.md`: new, replaces `step-level-trials-run-beside-whole-run-trials` whole, its Current state names the analysis by its title
- `plugins/tempergraph/docs/adr/step-level-trials-run-beside-whole-run-trials.adr.md`: one pointer line under the title, nothing else
- `plugins/tempergraph/docs/adr/paired-trial-on-a-fixed-case-set.adr.md` and `plugins/tempergraph/docs/adr/steps-and-their-graders-change-apart.adr.md`: one pointer line each, nothing else
- `plugins/tempergraph/docs/adr/README.md`: the old row marked replaced and one row for the new record

## Decisions

- The triage note lists no owner decision; none was asked and none answered.
- The record `step-level-trials-run-beside-whole-run-trials` is replaced whole by a new record and not edited in place: the run's base holds it, so the decision rule reads it as accepted whatever its status cell says (decision rule, `plugins/temperspec-tgraph/workflow/temperspec/checks.py` lines 1194-1216), and the start note names this form as the fallback. The triage assumption A3 is therefore wrong, and the task's criterion 9 is met by the new record: its Current state names the analysis by its title and the two older records gain a pointer line only.
- The new step-level specs name no workflow, unit or criterion of a package.

## Architectural behaviours

- EWB-B2: met. The specs, the new record and the changes name no workflow, unit or criterion of a package.
- EWB-B6: met. Each need is written as a general mechanism of the trial (rate guards, a noise run, the cases that count), stated without a workflow.

## Inferred behaviours

- STT-B4, STT-B11: an ungraded step trial counts as one more than the budget's attempts, and a trial that fails an `expect` counts the same in `check_attempts`; criterion 2 names only the first-attempt pass, and criterion 3's aim (no narrowing wins) reaches the second target; basis: STT-B11's existing never-passes rule and EVS-B30 (`plugins/tempergraph/docs/specs/eval-suites.spec.md` lines 58-63)
- STT-B5: no case is listed `ungraded` or left out of the pairs, because counting pauses against an arm gives every case a value; basis: the old rule would let an arm that pauses on its losing cases lose no pair
- STT-B12: a trial asked on `step_cost(unit)` is refused before spend with exit 2; criterion 3 says cost is never a target
- STT-B27: the pass share is pooled over all graded step trials of the arm, as criterion 1 words it
- STE-B1: "best" and "worst" per target (first-attempt pass or one attempt; no first-attempt pass or no pass within the budget), so a case whose attempts are always 2 can differ for `check_attempts`; criterion 4 says "neither always-pass nor never-pass" only
- STE-B2, STE-B3: the A/A estimate comes from the latest A/A step record of the same unit, is `unknown` without one, and a capped A/A run writes no record; criterion 4 asks only for its own estimate and cap
- STE-B6: applies to a trial on a step target only (U5)
- STE-B8: the words are printed by `improve trial` and `improve show`; criterion 5 asks for the words in the spec
- STT-B30: the listing in `improve backlog` (U6)
- TCO-B5: the closed reason word `ungraded_share` (U9, chosen here because the spec has to state it)
- EVS-B31: scoped "of a suite run" so it does not contradict STT-B4; PRP-B8 excepts a step-level trial with an unknown outcome

## Open questions

- Is the replacing record the form the owner wants? The task's start note called the record `proposed`, and the decision rule reads a record on the base as accepted. Options: a) the replacing record stands; b) the owner confirms the record was never accepted and its body is edited in place. Until answered: a
- Where does a person find a step win that waits for `improve open`? Options: a) `improve backlog` (STT-B30); b) `attention`, which needs CLI-B6 and CLI-B20 changed. Until answered: a
- Should the minimum of reviewed cases rise above 12? Options: a) stay at 12 with the chance of STE-B7 beside it; b) the smallest number that gives 70 % on the mixed set, whose value was not computed. Until answered: a

## Left to the plan

- U8: how the proposal's record holds the thread ids (a member, its name, and how the cause analysis's reads reach it); the code only knows the cluster's threads (`trials.py` line 379)
- U9: STT-B12's refusal wording and the message text of each refusal before spend (the verb `improve aa` and the reason word `ungraded_share` are fixed in the specs)
- U10: the note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json` (next free id, the form of the specification-only entry) is not written: this step writes no data file and the route ends after discovery, so a person or a later step writes it; whether a test reads the specs' README rows (edited by hand here) is not checked
- When both `grader_changed` and `ungraded_share` hold, which reason the record carries
- TGT-B4 takes `check_first_try(unit)` with no target for a unit with the minimum of reviewed cases; the trial is then refused when no A/A record exists, which the loop at autonomy `trial` meets
- An A/A record written before the version and the flags exist is not usable by STT-B8
- Two trials or two A/A runs of one case set at once, and a case edited between the A/A run and the trial (its digest changes)
- The exit code and the message when an A/A run reaches its cap
- The rows of the table (STE-B7) were computed by hand from the multinomial of 12 cases and the exact sign test; recompute them in a test or by a script
- PRP-B8's sentence was over 500 characters before this run (about 536) and is 567 after the exception was added; the spec has no room to split it, so a later change that frees room splits it
- The new record is about 10 KB, the size the decision rule allows for one decision; the README rows of the specs and of the records were edited by hand, and the generator, if one runs, should confirm them

## Reach

- `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` (lines 72-86, 101-108, 128-141, 379, 396, 404-405, 475): marks in-sample from the cluster, decides, holds the whole-run guards that share `trial.guard_check_cases`, and copies a decision to the proposal's state
- `plugins/tempergraph/engine/src/tempergraph/improve/suites.py` (lines 137, 159, 255-316, 411, 422): reads a case's `trials` and holds the step runner
- `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (lines 39-40, 1066, 1088-1090): the states, the in-sample count printed, and what can open
- `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` (lines 163-194): the loop opens a pull request itself at `propose` and at `trial`
- `plugins/tempergraph/engine/src/tempergraph/improve/params.py` (lines 102-104): the guard parameters that exist

## Reading list

- `plugins/tempergraph/docs/specs/step-trial-evidence.spec.md` (STT-B7, STT-B8, STE-B1 to STE-B8): the noise run, the refusals before spend, the cases that count, the table
- `plugins/tempergraph/docs/specs/step-level-trials.spec.md` (STT-B3 to STT-B6, STT-B9 to STT-B14, STT-B20, STT-B27 to STT-B30): the pair, the targets, the guards and the outcome
- `plugins/tempergraph/docs/specs/trial-comparability.spec.md` (TCO-B5): the `ungraded_share` reason
- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (PRP-B8, PRP-B17, PRP-B19, PRP-B21): the shared rules the step specs link
- `plugins/tempergraph/docs/specs/eval-suites.spec.md` (EVS-B10, EVS-B30, EVS-B31): the case's `trials`, the pass rule and the statuses of a step trial
- `plugins/tempergraph/docs/specs/trial-case-intake-and-review.spec.md` (TCR-B5): the minimum of 12 reviewed cases
- `plugins/tempergraph/docs/specs/trial-targets.spec.md` (TGT-B3, TGT-B4): the default target of a trial
- `plugins/tempergraph/docs/adr/step-level-trials-run-beside-whole-run-trials-with-a-stated-strength.adr.md`: the reasons, the parameters and their why
- `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` (lines 72-141, 379-405): where in-sample, the decision and the guards live
- `plugins/tempergraph/engine/src/tempergraph/improve/suites.py` (lines 137-159, 255-316, 411-422): the step runner and the `trials` field
- `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` (lines 163-194): the loop's pull request
