Umbrella, not a request to run: what the landing does by hand becomes part of the workflow (issues: #322, #402, #315, #313, #124)

Written 2026-12-04 from `HAND-CHANGES.md`. This file is not launched. Each slice is a request of 5 criteria or fewer with its own file; the slices are in the order that removes the most hand rows first.

## The need

After a run's outcome, three things are done by hand today, and each should be done by the workflow, with only the owner's own acts left outside:

1. An independent review on the real path finds defects every gate passed, and they are fixed by hand after the run has ended.
2. A reviewer or the outcome gate that meets a criterion the run cannot meet has no way to say "amend it or ask"; it sends the run back until the operator stops it.
3. The merge duties (run merges, versions, change-note ids, stamps, the queue folder) are done by a lander, commit by commit.

## Measured (`HAND-CHANGES.md`, 89 rows, 154 commits, 2026-12-01 to 2026-12-04)

| Group | Rows | Slice |
|---|---|---|
| the run's reviews did not see the defect; every gate and the independent review passed | 26 | (b) |
| a criterion the run cannot meet; a review that cannot say "fix at landing" (threads `f1b` 38.52 USD and `m4b` 40.13 USD, both stopped by the operator) | 11 | (a) |
| generated files and versions at merge | 15 | (c) |
| tests bypass the real path | 16 | `h1` (#418), and (b) for what a check cannot see |

52 of the 89 rows are in the three slices. #322 measured the same from the other side: 5.3 M tokens of landing sub-agents per run over 42 runs.

## Slices

| Slice | File | Issue | State | Removes |
|---|---|---|---|---|
| (a) A gate or a review ends a loop on an unmeetable criterion by asking; a recorded decision on the criterion holds for later gates | `tasks/h2a-unmeetable-criterion.md` | #402 | ready, 5 criteria | 11 rows and the two 40 USD loops; it is also what lets (b) say "fix at landing" |
| (b) A landing review inside the run that exercises the public entry points; a defect goes back to the code step with its reproduction | `drafts/h2b-landing-review-unit.md` | #322 (second sentence), #124, #206 | DRAFT, 4 open questions | up to 26 rows |
| (c) The merge duties done by a declared step or verb; the owner's acts stay outside | `drafts/h2c-merge-duties.md` | #322 (first sentence), #313, #315 | DRAFT, 4 open questions | up to 11 of the 15 rows; 4 stay "assigned at merge" by rule and are scripted, not moved |

Why this order: (a) is the smallest, is ready, and stops the largest single costs; (b) removes the most rows and needs (a) for a finding the run should not chase; (c) removes commits more than decisions and waits on two owner answers.

## What stays outside by principle (13 rows, `conceptual: keep`)

The owner's acts (a release date, an accepted audit finding, triage labels); the merge of a stage pull request; joining `main` into the trunk; operator tools outside the repository; a test that fails only where two landings meet.

## Rules that hold meanwhile

Never hand-merge a stopped run without the review (rule 6; #315, #322). Every hand change gets its ledger row (rule 17).
