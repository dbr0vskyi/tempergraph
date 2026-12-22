The specs of step-level trials are corrected where a design review found that a guard fires on noise, that pauses and narrowed steps can win, and that a verdict's strength is not stated, before any code is built on them (follow-up of the landed specification; issues: none filed)

Ready (2026-12-22), small, one run, target 12 USD. Docs only: specs and one record that is still `proposed`; no source file changes; the implementation is a later request. ENGINE (generic), `plugins/tempergraph`: the specs name no workflow, unit or criterion of a package.

Start note (operator, 2026-12-22; decisions under the owner's standing instruction to decide and record, open to the owner's correction). The nine points below are DECIDED; none of them is a conflict to ask about. The specs they change were written by one earlier run and landed on the same day as the basis for building; nothing is built on them yet, so changing these behaviours is the work. The record `step-level-trials-run-beside-whole-run-trials` has the status `proposed`: its text may be corrected here. No ACCEPTED record's body is edited; the two older records keep their one pointer paragraph each.

If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record; a changed accepted record takes the form "a new record, pointer in the old one". No other stop is expected.

Known to bear on it, read before the plan: `plugins/tempergraph/docs/specs/step-level-trials.spec.md` (STT), `trial-case-intake-and-review.spec.md` (TCR), `eval-suites.spec.md` (EVS-B10, EVS-B30), `improvement-proposals.spec.md` (PRP-B17 to PRP-B21, 30,668 of 30,720 bytes: edit in place, add no length), `trial-targets.spec.md`, `trial-comparability.spec.md`, the record `plugins/tempergraph/docs/adr/` whose name ends `step-level-trials-run-beside-whole-run-trials.adr.md`, and the code the behaviours build on, for what exists only: `engine/src/tempergraph/improve/trials.py` (`decide`, `sign_count`, `noise_floor`, `aa`), `improve/suites.py` (`run_step_trial`).

## Measured (by a design review of the landed specs, 2026-12-22)

- The guard STT-B13 ("a criterion that passed in all of arm A fails once in arm B") fires in about two of three 12-case sets when a criterion passes 98 percent of the time and the two arms are identical. The attempts guard has no margin.
- With 12 cases, 5 runs per case and arm and 8 non-tied pairs: a first-attempt pass rate going from 0.5 to 0.75 is shown in about 63 percent of trials when all cases are alike, about 29 percent for a realistic mix of easy and hard cases, 13 percent for 0.5 to 0.6. A false win happens in about 2 percent.
- A paused step trial leaves the share (STT-B4), so an arm that pauses more looks better. The `expect` assertions of a step case are read by no target, so a narrower step can win. `step_cost` is a target, so doing less can win.
- The A/A run is a precondition that decides nothing, has no cap of its own, and a trial is started and spent even when no A/A exists and the verdict can only be `not_shown` (STT-B14 against STT-B8).
- The outcome field value `held` can be reached by a whole-run trial that ended `not_shown` with few pairs.
- Step cases harvested from the cluster's own threads count in no decision (in-sample), and cases from successful runs are all ties: as written, no discriminating case set can be assembled.
- The record cites a path under a queue folder that does not exist on the integration branch. EVS-B10's per-case `trials` and the trial's own number of runs per case can disagree.

## Acceptance criteria

1. The check guard is a comparison of rates with a margin: a criterion's pass share over the arm's graded step trials, arm B lower than arm A by more than a stated parameter, makes the trial `regressed` on that guard; a single failure never does. The attempts guard has a stated margin, as the cost guard has. The spec gives one worked example with numbers for each.
2. Pauses cannot win: a step trial that ends paused or ungraded counts against the arm's first-attempt pass (it is not a pass), and when arm B's share of ungraded trials exceeds arm A's by more than a stated margin the trial is `not_comparable` with a closed reason word.
3. A first-attempt pass means the check passed at attempt 1 AND every `expect` assertion of the case holds. Cost is a guard and never a target on a step: a proposal cannot be shown better by cost alone.
4. No spend without a usable noise run: a trial on a step target is refused before any spend when no A/A record exists for the case set's digest and the current version, naming the verb that makes one. The A/A run has its own estimate and its own cap, and its record states the share of cases that are neither always-pass nor never-pass; a verdict is refused, before spend, when that share is below a stated parameter (the set cannot tell two versions apart).
5. The strength of a verdict is stated: the spec holds a short table of the chance that a true improvement is shown for at least three effect sizes and two case mixes under the default parameters, and says in words that `not_shown` means "not shown with these cases", never "no effect". The default minimum number of cases is the smallest that gives at least a 70 percent chance for the effect 0.5 to 0.75 on a mixed set under the stated rule, or the spec keeps a smaller default and says plainly what chance it gives; either way the number and its chance stand side by side.
6. Which cases count: a thread whose text the cause analysis read or the proposer was shown is in-sample for that proposal and its cases count in no decision; any other thread of the same cluster is out of sample and its cases count. The proposal's record lists the threads it was shown, by id only. A trial is refused before spend when fewer than the minimum number of pairs could be non-tied among the out-of-sample cases. (Operator's decision: without this, the only discriminating cases - those where the problem occurred - could never be used.)
7. The outcome field: `held` only when a whole-run trial on out-of-sample cases had at least the minimum number of non-tied pairs and no guard regressed; otherwise `unknown`. For a step-level verdict whose outcome field is `unknown`, the loop itself opens no pull request: it records the proposal as drafted with its verdict and the sentence "better at the step, outcome effect unknown", and lists it where items waiting for a person are listed; a person may open the pull request. (Operator's decision, the cautious side; whether the loop may open such a pull request by itself is the owner's to change.)
8. In a trial on a step target the trial's own number of runs per case applies, not a case's `trials` field, and the spec says so in both places.
9. The record's "Current state" names the analysis it rests on by its title, not by a path; the record's status and the two older records' bodies are otherwise unchanged. Every changed or new behaviour has at least one acceptance criterion a test can decide; every parameter introduced has a name, a default and one sentence of why; the specs pass the repository's spec-form checks; each spec stays within 30,720 bytes and 400 lines; every id is defined once.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base. No criterion asks for a whole-suite measurement, a live model session, a code host or any command outside `tempergraph.commands.json`.

Version and notes: the integration branch holds the unreleased engine 0.13.0; one note in the open version's notes file (`plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json`), next free id read at the run's base, in the form the neighbouring specification-only entry uses, saying it is a specification and not yet built. No test pins a fixed note id.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_spec_form.py` with any test file that reads the specs' index or the records' index, and `cd plugins/tempergraph/engine && ruff check src tests`.

## Proposed design (not binding)

- Guards as one-sided comparisons of shares with a margin parameter; the same shape for checks, attempts, cost and ungraded trials.
- The power table computed once by simulation or exact sign-test arithmetic and written as numbers; no code is asked for it.
- The in-sample rule as a list of thread ids on the proposal's record, compared with each case's origin.

## Out of scope

Any source file; building the step arm; step cases for any workflow; the switches that let the loop propose or try by itself, and all caps' values beyond naming the parameters (the owner's).

Likely files: the two step-trial specs, `eval-suites.spec.md`, `trial-targets.spec.md`, `trial-comparability.spec.md`, `improvement-proposals.spec.md` (in place), the `proposed` record, the specs' index, one change note.

Must not run beside: a run that edits the same spec files.
