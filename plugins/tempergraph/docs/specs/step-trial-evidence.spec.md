# Step trial evidence

## Purpose

What a trial on a step target rests on before it spends, and how far its verdict reaches: the noise run of the current version on the same cases, the cases that can tell two versions apart, the cases that count because no thread the proposer saw produced them, and the chance that a true improvement is shown. A trial without this evidence is refused before any spend, and a verdict that shows nothing says only that these cases did not show it. Parameters without data behind them are recorded with that provenance ([IMD](improvement-data.spec.md)). People who start trials and the loop depend on it.

## Depends on

- `step-level-trials.spec.md`: the trial on a step target, its `k`, the pair and the decision (STT-B3, STT-B6, STT-B10, STT-B11)
- `improvement-proposals.spec.md`: the case set and its in-sample cases (PRP-B17), the decision rule (PRP-B19), the A/A run (PRP-B21)
- `trial-case-intake-and-review.spec.md`: the minimum of reviewed step cases (TCR-B5)
- `eval-step-cases.spec.md`: the pass of a step trial (EVS-B30)

## Does not own

- The step trial, the pair, the guards and the estimate of a trial: `step-level-trials.spec.md`
- The decision rule and the sign test: `improvement-proposals.spec.md`
- How a case is reviewed and the minimum of reviewed cases: `trial-case-intake-and-review.spec.md`

## Behaviours

### STE-B1 The cases that can differ are recorded

WHEN an A/A step run records its trial record THE engine SHALL record the discriminating share, the share of the case set's cases whose step trials of the run are neither all at the target's best value (a pass at the first attempt, or one attempt) nor all at its worst (no pass at the first attempt, or no pass within the retry budget, [EVS-B30](eval-step-cases.spec.md)), and flag each case as discriminating or not.

- GIVEN 12 cases of which 4 pass at the first attempt in all ten step trials, 3 in none and 5 in some WHEN the A/A run is recorded for `check_first_try(unit)` THEN the discriminating share is 5/12 and the 5 cases are flagged
- GIVEN a case whose ten step trials all pass at the second attempt WHEN the A/A run is recorded for `check_attempts(unit)` THEN the case is flagged discriminating

### STE-B2 The A/A run is estimated before it spends

WHEN `improve aa` is given a step target THE engine SHALL estimate its spend before it spends, as the cost of a step trial in the latest A/A step record of the same unit times the cases, `k` and two runs, the estimate being `unknown` when no such record exists, and refuse it with exit 2, writing no record and starting no step trial, when the estimate is above the A/A cap (`trial.step_aa_cap_usd`, or a lower `--cap`).

- GIVEN a cap of 10 and an earlier A/A record of 12 cases, `k` 5 and 0.02 per step trial WHEN an A/A run is asked THEN the estimate is 2.40 and the run starts
- GIVEN the same record with 0.10 per step trial WHEN an A/A run is asked THEN the estimate is 12, the verb exits 2, no record is written and no step trial starts
- GIVEN no earlier A/A record of the unit WHEN an A/A run is asked THEN the estimate is `unknown` and the run is not refused for it

### STE-B3 The cap ends an A/A run without a record

WHEN the spend of an A/A step run reaches the A/A cap THE engine SHALL start no further step trial, let a running one finish and write no A/A step record.

- GIVEN a cap reached after 40 of 120 step trials WHEN the next step trial is due THEN none starts and no A/A step record is written
- GIVEN that case set WHEN a trial on a step target is asked afterwards THEN it is refused as STT-B8 states

### STE-B4 A set that cannot tell two versions apart is refused

WHEN `improve trial` is given a step target and the discriminating share of the A/A step record it reads is below `trial.step_min_discriminating` (0.5) THE engine SHALL refuse it before spend with exit 2, writing no trial record and starting no step trial, and name the share and the minimum.

- GIVEN a discriminating share of 5/12 WHEN a trial on a step target is asked THEN it exits 2 naming 5/12 and 0.5, writes no trial record and starts no step trial
- GIVEN a discriminating share of 7/12 WHEN a trial is asked THEN it is not refused for the share

### STE-B5 The proposal's record lists the threads it was shown

WHEN a proposal's record is written THE engine SHALL list in it, by id only, each thread whose text the cause analysis read or the proposer was shown, so that a case harvested from one of them is in-sample ([PRP-B17](improvement-proposals.spec.md)) and a case harvested from any other thread of the cluster is out of sample.

- GIVEN a proposer shown two threads of a cluster of five WHEN the proposal is recorded THEN its record lists those two ids and no text of either
- GIVEN a case harvested from a thread the record lists WHEN a trial decides ([PRP-B19](improvement-proposals.spec.md)) THEN its pair is reported and counted in no decision
- GIVEN a case harvested from another thread of the same cluster WHEN a trial decides THEN its pair counts

### STE-B6 A trial with too few pairs that could be non-tied is refused

WHEN `improve trial` is given a step target and fewer than `trial.min_pairs` (8) of its reviewed out-of-sample cases are flagged as discriminating in the A/A step record it reads THE engine SHALL refuse it before spend with exit 2, writing no trial record and starting no step trial, and name that number and the minimum.

- GIVEN 12 reviewed cases of which 5 were harvested from listed threads and 7 are out of sample and flagged WHEN a trial on a step target is asked THEN it exits 2 naming 7 and 8 and starts nothing
- GIVEN 12 reviewed cases of which 3 were harvested from listed threads and 9 are out of sample, 8 of them flagged WHEN a trial is asked THEN it is not refused for its pairs

### STE-B7 The chance of showing a true improvement is stated

WHEN a trial on a step target is decided with the default parameters (12 reviewed cases, `trial.step_min_cases` of [TCR-B5](trial-case-intake-and-review.spec.md); `k` 5; `trial.min_pairs` 8; `trial.alpha` 0.05) and every guard held THE engine SHALL show a true improvement of the first-attempt pass rate with the chance of the table, a case having one pass chance per arm in all its step trials and the cases being independent.

- GIVEN 12 cases alike, with a first-attempt pass rate of 0.5 for arm A and 0.75 for arm B WHEN trials are decided without limit THEN 63 of 100 end `shown_better`
- GIVEN the same rates in 9 cases and 3 cases that pass in every step trial of both arms WHEN trials are decided without limit THEN 32 of 100 end `shown_better`
- GIVEN two arms with the same pass rate of 0.5 in 12 cases alike WHEN trials are decided without limit THEN 2 of 100 end `shown_better`

| Effect on the first-attempt pass rate | 12 cases alike | 12 cases, 3 of them never differ |
|---|---|---|
| none (0.5 and 0.5): a false win | 1.9 % | 1.0 % |
| 0.5 to 0.6 | 13 % | 6 % |
| 0.5 to 0.75 | 63 % | 32 % |
| 0.5 to 0.9 | 98 % | 77 % |

The default of 12 cases does not reach a 70 % chance for the effect 0.5 to 0.75 (63 % alike, 32 % mixed). The smallest number that does is 14 cases alike (75 %; 13 give 70 % less a point, 69.6 %) and 20 cases of which 15 can differ and 5 never do, the mix of 3 in 4 (80 %; 16 cases of that mix give 63 %). The default stays 12, because a person reviews each case and review is the cost; the owner may raise it.

### STE-B8 A verdict that is not shown says so

WHEN a trial on a step target ends `not_shown` THE engine SHALL word its result as "not shown with these cases", never as "no effect", and say that these cases did not show an improvement that may exist.

- GIVEN a trial that ended `not_shown` with `too_few_pairs` WHEN `improve trial` ends THEN its output holds "not shown with these cases" and not "no effect"
- GIVEN the record of that trial WHEN `improve show` runs THEN it prints the same words

### STT-B7 An A/A step run records the noise floor

WHEN `improve aa <workflow> --target <step target>` runs THE engine SHALL run each reviewed step case of the target's unit twice on the current version, as the two arms of [STT-B3](step-level-trials.spec.md), and record in a trial record the noise floor (the share of cases whose pair is a win or a loss), the digest of the case set, the version and the cost of each step trial ([PRP-B21](improvement-proposals.spec.md)).

- GIVEN 12 cases of which 3 pair as a win or a loss in the A/A run WHEN it is recorded THEN the noise floor is 3/12 and the record holds the digest, the version and the cost of each step trial
- GIVEN a case set of 12 cases WHEN a trial on a step target decides THEN it reads the noise floor of the latest A/A record whose case-set digest and version equal its own

### STT-B8 A trial needs a noise run of the current version before it spends

WHEN `improve trial` is given a step target and no A/A step record holds the digest of its case set and the current version of the package THE engine SHALL refuse it before spend with exit 2, writing no trial record and starting no step trial, and name `improve aa`.

- GIVEN no A/A step record for the case set WHEN a trial on a step target is asked THEN it exits 2 naming `improve aa`, writes no trial record and starts no step trial
- GIVEN an A/A step record whose case-set digest differs from the trial's WHEN a trial is asked THEN it exits 2 naming `improve aa`
- GIVEN an A/A step record taken on an earlier version of the package WHEN a trial is asked THEN it exits 2 naming `improve aa`

## Acceptance criteria

- STE-AC1 (STT-B7, STE-B1): Against a fixture package with step cases and a stand-in executor that records its calls, `improve aa --target` of a step target runs each case twice as the two arms of STT-B3 and records the noise floor, the digest, the version, the cost of each step trial, the discriminating share and each case's flag
- STE-AC2 (STT-B8): `improve trial` on a step target exits 2 naming `improve aa`, writes no trial record and calls no stand-in when no A/A step record holds the case set's digest and the current version, whether the record is missing, of another digest or of an earlier version, and does not refuse it for this when one does
- STE-AC3 (STE-B2, STE-B3): `improve aa` on a step target whose estimate is above the cap exits 2 with no record and no call of the stand-in, estimates `unknown` with no earlier record, and a run that reaches its cap starts no further step trial and writes no record
- STE-AC4 (STE-B4, STE-B6): `improve trial` on a step target exits 2 before spend naming the share and 0.5 when the discriminating share is under the minimum, and naming the number and 8 when fewer than 8 out-of-sample cases are flagged, and is not refused for either at the limit
- STE-AC5 (STE-B5): A proposal's record lists by id only the threads the cause analysis read or the proposer was shown, a case harvested from one of them counts in no decision and a case harvested from another thread of the cluster counts
- STE-AC6 (STE-B7, STE-B8): The chances of the table are reproduced by the sign test of PRP-B19 over the stated cases at the default parameters, and a trial that ends `not_shown` prints "not shown with these cases" and never "no effect" in `improve trial` and `improve show`
