# Triage: tm3

## Task

`batch-queue/tasks/tm3-the-step-level-trial-specs-are-corrected-before-anything-is-built-on-them.md`: correct the step-level trial specs and one `proposed` record after a design review found a noisy guard, winnable pauses and narrowed steps, and an unstated verdict strength. Documents only; no source file changes.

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

## Intent

- Goal: the step-level trial specs say rules that give a trial a fair, honest verdict (no guard on noise, no win by pausing, narrowing or doing less, a stated strength) before the step arm is built on them
- In scope: edits to `step-level-trials.spec.md`, `trial-case-intake-and-review.spec.md`, `eval-suites.spec.md`, `trial-targets.spec.md`, `trial-comparability.spec.md`, `improvement-proposals.spec.md` (in place, no added length) and the `proposed` record `step-level-trials-run-beside-whole-run-trials.adr.md`; the specs' index if a test reads it; one change note in `0.13.0.json`
- Out of scope: any source file; building the step arm; step cases for any workflow; the switches that let the loop propose or try by itself; the values of caps beyond naming the parameters; editing the two older accepted records beyond their pointer paragraph; a whole-suite measurement or a live session
- Assumptions:
  - A1: the nine points are decided, so none is asked of the owner. If wrong: the owner corrects the spec after the pull request
  - A2: defaults of new parameters (margins, minimum discriminating share) are chosen by discovery and recorded as provenance-free guesses as `improvement-data.spec.md` says. If wrong: the power table of criterion 5 is recomputed
  - A3: the record's body may change because it is `proposed`; it is not read as accepted. If wrong: the change takes the form of a new record with a pointer in the old one
  - A4: the power numbers come from sign-test arithmetic written down, with no code. If wrong: the table is unchecked by a test

## Existing documents

- `plugins/tempergraph/docs/specs/step-level-trials.spec.md`: STT-B1 to STT-B26; owns the guards (STT-B13), the pause rule (STT-B4), the noise floor (STT-B7, STT-B8), the estimate (STT-B14), the outcome (STT-B20 to STT-B22); defines no strength table
- `plugins/tempergraph/docs/specs/trial-case-intake-and-review.spec.md`: TCR-B3, TCR-B5 minimum of 12 reviewed cases
- `plugins/tempergraph/docs/specs/eval-suites.spec.md`: EVS-B10 (`trials`, `k` 3), EVS-B30 (a pass includes `expect`), EVS-B31
- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md`: PRP-B17 (in-sample is a case harvested from a run of the cluster), PRP-B19, PRP-B21, PRP-B8, PRP-B25; its target list in PRP-B18 omits the step targets
- `plugins/tempergraph/docs/specs/trial-comparability.spec.md`: TCO-B1 to TCO-B4 (no verdict when not comparable)
- `plugins/tempergraph/docs/specs/trial-targets.spec.md`: TGT-B1 to TGT-B4
- `plugins/tempergraph/docs/adr/step-level-trials-run-beside-whole-run-trials.adr.md`: the record to correct; Current state cites a queue path

## Architectural behaviours

- EWB-B2: meets. The corrected specs and the record name no workflow, unit or criterion of a package
- EWB-B6: meets. The need is written as a general mechanism of the trial

## Uncertainties

- U1 limits: the defaults of the new parameters (rate margins for checks and attempts, the ungraded-share margin, the minimum discriminating share, the A/A cap) are not given. Shapes the worked examples and the power table. Route: docs
- U2 limits: criterion 5 asks for 70 percent at 0.5 to 0.75 on a mixed set, and the review measured about 29 percent at 12 cases and 8 pairs; whether the minimum rises or stays with its chance stated is open, and a higher minimum changes TCR-B5 and the cost estimate. Shapes TCR-B5, STT-B14 and the table. Route: docs
- U3 existing behaviour: criterion 2 counts a paused trial as not a pass, while STT-B4 and EVS-B31 count it in no share; how this holds for `check_attempts` and which behaviour is rewritten. Shapes STT-B4, STT-B5 and the pair rule. Route: docs
- U4 existing behaviour: PRP-B17 marks a case in-sample by the cluster's runs, criterion 6 by the threads the analysis read or the proposer was shown; whether the new rule also holds for whole-run trials, which share PRP-B17 and PRP-B19. Shapes PRP-B17 and its length. Route: docs
- U5 failures: criterion 6 refuses a trial when fewer than the minimum number of pairs "could be non-tied"; how that is read before spend (from the A/A record's discriminating share or from the cases' origin). Shapes the refusal. Route: docs
- U6 life cycle: where the loop lists "items waiting for a person" and how a proposal is recorded as drafted with its verdict (no such status in PRP-B8). Shapes PRP-B8, STT-B24, STT-B25. Route: code
- U7 dependencies: whether any accepted record (for autonomy and the loop's pull requests) is contradicted by criterion 7; none was found among those the specs cite. Shapes criterion 7. Route: docs
- U8 data: how the proposal's record holds the thread ids it was shown, and whether a harvest of the cluster's own threads can be told from another thread. Detail of the record field. Route: plan
- U9 names: the closed reason word of `not_comparable` for criterion 2 and the name of the verb for the missing A/A record. Detail. Route: plan
- U10 data: the next free note id and the form of the specification-only entry in `0.13.0.json`, and whether a test reads the specs' index. Detail. Route: plan

## Gaps

- G1 spec update: a rate guard with a margin for checks and attempts. `plugins/tempergraph/docs/specs/step-level-trials.spec.md` (STT-B13) states a single-failure guard and an unmargined attempts guard. Findable
- G2 spec update: paused and ungraded step trials count against the first-attempt pass and a larger ungraded share makes a trial not comparable. Owner `plugins/tempergraph/docs/specs/step-level-trials.spec.md` (STT-B4, STT-B5) with `plugins/tempergraph/docs/specs/trial-comparability.spec.md`. Findable
- G3 spec update: a first-attempt pass includes the `expect` assertions, and cost is a guard and never a step target. `step-level-trials.spec.md` STT-B10, STT-B12, `trial-targets.spec.md`; EVS-B30 states `expect` for a pass. Findable
- G4 spec update: no spend without an A/A record, its own estimate and cap, the share of discriminating cases and the refusal under a minimum share. `step-level-trials.spec.md` STT-B7, STT-B8, STT-B14 and `improvement-proposals.spec.md` PRP-B21 state a verdict-time check. Findable
- G5 spec gap: the strength of a verdict (a power table and the words on `not_shown`). Searched `docs/specs/` for "power", "chance that", "not shown with these cases": only the sign-test rule of PRP-B19. Owner capability `step-level-trials.spec.md`. Findable
- G6 spec update: which cases count, with threads shown to the proposer as in-sample and the record's list of thread ids. `improvement-proposals.spec.md` PRP-B17 (in place) and `trial-case-intake-and-review.spec.md`. Findable
- G7 spec update: the outcome `held` only after a whole-run trial on out-of-sample cases with enough pairs, and no loop pull request for an unknown outcome. `step-level-trials.spec.md` STT-B20, STT-B24, STT-B25, `improvement-proposals.spec.md` PRP-B8. Findable
- G8 spec update: the trial's own number of runs per case over a case's `trials` field. `eval-suites.spec.md` EVS-B10 and `step-level-trials.spec.md` STT-B3. Findable

## Owner decisions

None

## Route

- Deliver: docs
- Route: discovery-only
