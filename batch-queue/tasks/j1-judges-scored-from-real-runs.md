Umbrella, not a request to run: a workflow's judges are scored from its own finished runs (issues: #446, #447, #448; related #34, #182, #322, #124)

Written 2026-12-04 from `drafts/judge-calibration-review.md` and `drafts/judge-calibration-evidence.md`. This file is not launched. Each slice is a request of 5 criteria or fewer with its own file and its own issue; all three are ENGINE (generic). Owner decisions of 2026-12-04: D39 (`HANDOVER.md`, "Decided 2026-12-04, judge calibration").

## The need

No judged gate of the one workflow read has ever been scored (`evals bar`: 12 of 12 `unscored`), so nobody knows by measurement whether a judge catches a gap. The loop cannot test its own judges until that can be done from real runs, without hand work that does not scale and without putting text of a project into a package. Preparing two gates showed five things that stand in the way:

1. No verb builds a calibration case from a judged visit of a finished thread (a review trip back, a person's pushback, an escape found at landing). Real misses stay local harvest candidates.
2. A fixture needs the request text. The owner decided that text of the project does not go into a package: a real case enters only as a neutral rewrite.
3. The `out_of_reach` variant the bar requires cannot be built, because no case declares what its judge reaches.
4. A case counts as reviewed only when a person labels every criterion, one command each (29 per case at one gate), with no way to confirm a prepared batch. The owner decided that an agent may prepare proposed labels and a person confirms them in bulk; the person stays the one who labels.
5. A defect found after a run's gates passed that no judged criterion covers is visible nowhere as "no criterion covers this": 54 of 63 landing fixes in this repository's ledger.

## Slices

| Slice | File | Issue | State | Covers |
|---|---|---|---|---|
| (a) A case from a judged visit; text only as a neutral rewrite; the reach declaration | `tasks/j1a-case-from-a-judged-visit.md` | #446 | ready, 5 criteria | points 1, 2 and 3 |
| (b) Proposed labels prepared by an agent, confirmed in bulk by a person | `tasks/j1b-prepared-labels-confirmed-in-bulk.md` | #447 | ready, 5 criteria | point 4 |
| (c) Defects after a pass by covering criterion, or by none | `tasks/j1c-defects-no-criterion-covers.md` | #448 | ready, 5 criteria | point 5 |

Why this order: (a) is first because nothing can be labelled or scored from a real run until a case exists and its `out_of_reach` variant can be built; (b) removes the largest count of hand commands and needs cases to act on; (c) changes no score and tells what the scores do not cover. The three share `cli/improve.py` and run one at a time.

## What holds in every slice

- An agent never writes a gold label (JCL-B18). A proposal, a bulk confirmation, a built case and a reach declaration move no case to `tune` and change no recorded reviewer (JCL-B11, record `calibration-cases-split-tune-and-holdout`).
- The bar is not lowered (JCL-B16, record `judges-accepted-on-labelled-error-rates`).
- No text of a request, an account, a person's feedback or a review leaves the state root (SEC-B9, FBK-B15, LIF-AC5).
- No accepted record's body is edited: a pointer line or a superseding record only.

## Meanwhile, by hand (owner, 2026-12-04)

The owner calibrates `independent_review` first (5 criteria per case, 48 real visits): neutral rewrites are prepared by a sub-agent on a side branch as a tracked hand change (`HAND-CHANGES.md`, rule 17), the owner confirms the labels from the review sheet and runs the label commands himself, then the gate is scored under a 12 USD cap. `code` waits for this tooling.
