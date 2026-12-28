# Limits of the loop's work

## Purpose

The self-improvement loop has no built-in limit on how much it reviews, analyses, drafts or tries ([ADR `the-loop-has-no-built-in-limit-on-its-work`](../adr/the-loop-has-no-built-in-limit-on-its-work.adr.md)). Each money or count cap that could bound that work is a run setting with no value of its own: a person or a package may give one, and nothing else does. This spec states which caps there are, how one is given and shown, what a given value means, and how what the loop spent is counted by kind of work. What each cap bounds is stated by the spec of the work it bounds. The thresholds that decide what counts as evidence, and the size bound of one model session's input, are not caps and keep their values.

## Depends on

- `cause-analysis.spec.md`: a zero analysis cap refuses first (CAN-B28)
- `cause-prebinding.spec.md`: the related items a new issue lists (PBD-B7)
- `improvement-data.spec.md`: the report's loop spend (IMD-B28)
- `loop-issue-cap.spec.md`: the issue cap, which has no default either (ICAP-B16, ICAP-B18, ICAP-B20)
- `loop-own-proposals.spec.md`: the daily limit (LOP-B1)
- `loop-summary-and-review-retries.spec.md`: the summary's spend and the exit's output (SIL-B66, SIL-B67)
- `run-settings-and-overrides.spec.md`: the layers (RST-B22); the config verb (RST-B31); refusals before spend (RST-B32)
- `session-review.spec.md`: the review's budget (SRV-B21, SRV-B25)

## Does not own

- What the daily limit does to proposals, trials and judges: `loop-own-proposals.spec.md`
- What the review caps do to a plan of reviews: `session-review.spec.md`
- What the analysis cap and a spent analysis cap do: `cause-analysis.spec.md`
- What the trial caps do to a trial: `improvement-proposals.spec.md`
- The list of related items on a new issue: `cause-prebinding.spec.md`
- The issue cap, its range and its word `none`: `loop-issue-cap.spec.md`
- The order of the layers: `run-settings-and-overrides.spec.md`

## Behaviours

### LLIM-B1 The loop's caps are run settings

WHEN the settings catalog is read THE engine SHALL hold at scope `run`, with no default, `daily_cap_usd`, `loop_min_room_usd`, `analysis_cap_usd`, `trial_cap_usd`, `monthly_trial_cap_usd` and `review_run_cap_usd` (each at least 0), `review_run_share` (0 to 1), `review_max_sessions` and `loop_related_max` (whole numbers from 0), each given as every run key is ([RST-B22](run-settings-and-overrides.spec.md)).

- GIVEN `--set run.review_run_cap_usd=3` WHEN `config show` runs ([RST-B31](run-settings-and-overrides.spec.md)) THEN the row shows 3 with the layer `flag`
- GIVEN a settings file that sets `run.loop_related_max` to 0 WHEN `config show` runs THEN the row shows 0 and the layer of that file's entry
- GIVEN `--set run.review_run_share=1.5` WHEN `run --check` is given it THEN it is refused as `setting_value` before any spend ([RST-B32](run-settings-and-overrides.spec.md))

### LLIM-B2 A package may declare a cap

WHEN a package's `tempergraph.json` declares in its `improvement` object a key of LLIM-B1 other than `daily_cap_usd`, by that key's own name, THE engine SHALL take the value as the key's value for the package's workflow on the rank `package`, below every layer that a flag, a profile or a settings file sets, as [ICAP-B16](loop-issue-cap.spec.md) does for the issue cap.

- GIVEN a package that declares `improvement.trial_cap_usd` 50 and no layer above it sets the key WHEN `config show` runs THEN the row shows 50 with the layer `package` and `improvement.trial_cap_usd` as its `ref`
- GIVEN that package and a settings file whose `defaults` set `run.trial_cap_usd` to 80 WHEN `config show` runs THEN the row shows 80 from that file and the package's 50 as shadowed
- GIVEN a workflow that declares `daily_cap_usd` 20 WHEN `config show` runs THEN the row shows 20 with the layer of the workflow's declaration

### LLIM-B3 A declaration that is no cap is reported

WHEN a package's `improvement` object holds a key of LLIM-B1 with a value outside that key's range THE engine SHALL report the warning `manifest-field-invalid`, naming the field and saying the package declares no such cap, and read no cap from it, as [ICAP-B20](loop-issue-cap.spec.md) does for the issue cap.

- GIVEN a package that declares `improvement.review_run_share` 1.5 WHEN the package is validated THEN the findings hold the warning and the package's workflow has no cap from it
- GIVEN a package that declares `improvement.review_max_sessions` 0 WHEN the package is validated THEN the findings hold no such warning

### LLIM-B4 No cap has a value of its own

WHEN no flag, profile, settings file or package declaration gives a cap THE loop SHALL do the work that cap bounds with no money or count bound, in `dev` mode and in `stable` mode alike, and skip, refuse or cut nothing because of a cap.

- GIVEN a `stable` workflow with no `daily_cap_usd` and 500 USD spent that day WHEN a final exit with a workflow-side finding is handled at autonomy `propose` THEN the proposer runs with no cost cap ([LOP-B1](loop-own-proposals.spec.md))
- GIVEN no review cap and a run whose planned reviews would cost 8 USD together WHEN its reviews are planned THEN every planned review is a target and none is `skipped: budget` ([SRV-B21](session-review.spec.md))
- GIVEN no `analysis_cap_usd`, `trial_cap_usd` or `monthly_trial_cap_usd` WHEN `improve analyse` and `improve trial` run THEN each starts its sessions with no spend limit and neither refuses for a cap

### LLIM-B5 A given cap bounds the work by that value alone

WHEN a layer gives a cap THE loop SHALL bound the work that cap bounds by that value alone, a value of 0 allowing none of that work.

- GIVEN `review_run_cap_usd` 1.00 and no other review cap WHEN reviews that would cost 3.00 USD together are planned THEN the plan's `cap_usd` is 1.00 and the targets that do not fit are `skipped: budget` ([SRV-B25](session-review.spec.md))
- GIVEN `analysis_cap_usd` 0 WHEN `improve analyse` runs on a listed cluster THEN it exits 2 before any session ([CAN-B28](cause-analysis.spec.md))
- GIVEN `loop_related_max` 2 and four candidates for a new issue WHEN it is made THEN it lists two under `## Possibly related` and its `issue_filed` record holds all four ([PBD-B7](cause-prebinding.spec.md))

### LLIM-B6 `config show` says no cap in a word

WHEN `config show` ([RST-B31](run-settings-and-overrides.spec.md)) runs and no layer gives a key of LLIM-B1 THE engine SHALL add to the document the member of that key's name with the word `none`, beside the rows, leaving out a key that `--key` does not match, as [ICAP-B18](loop-issue-cap.spec.md) does for the issue cap.

- GIVEN no layer gives `run.trial_cap_usd` WHEN `config show` runs THEN the document holds `trial_cap_usd` `none` and no row for the key
- GIVEN a settings file that sets `run.trial_cap_usd` to 0 WHEN `config show` runs THEN the document holds the row with 0 and no `trial_cap_usd` member
- GIVEN no layer gives any cap and `--key run.analysis_cap_usd` WHEN `config show` runs THEN the document holds `analysis_cap_usd` `none` and no other cap member

### LLIM-B7 The loop's spend is counted by kind of work

WHEN the loop's work costs money THE loop SHALL count the cost under the kind of work that spent it, `judges` (the friction and outcome judges), `reviews` (session reviews and artifact reviews, retries included), `analyses`, `proposals` (each proposer session with its judge) or `trials`, the reported cost and the estimated cost apart.

- GIVEN a loop child whose friction judge reported 0.50 USD, whose reviews reported 1.00 USD and whose one review without a report is estimated at 0.20 USD WHEN its spend is counted THEN `judges` holds 0.50 reported, and `reviews` holds 1.00 reported and 0.20 estimated
- GIVEN an analysis record that reports 0.40 USD WHEN spend is counted THEN `analyses` holds 0.40 reported and no other kind holds it

## Acceptance criteria

- LLIM-AC1 (LLIM-B1): On a fixture workflow, each of the nine keys has a row in `config show` with the layer `flag` for a `--set`, one with the layer of the entry for a settings file that sets it, one showing 0 for a file that sets 0, and is refused as `setting_value` in the same words by `run --check`, `run` and `resume`, before any file is created under the state root, for a value below 0, a `review_run_share` above 1 or a count that is not a whole number
- LLIM-AC2 (LLIM-B2): For a fixture package that declares `improvement.trial_cap_usd` 50, `config show` prints the key with the layer `package`, and a flag, a profile and a settings file each win over it and show it as shadowed, and a workflow that declares `daily_cap_usd` shows the layer of its declaration
- LLIM-AC3 (LLIM-B3): For a fixture package that declares `improvement.review_run_share` 1.5, `improvement.review_max_sessions` -1, `true` or `"2"`, the manifest read and the validation each hold a `manifest-field-invalid` warning and no cap comes from it, and for 0 or no declaration neither does
- LLIM-AC4 (LLIM-B4): A fixture run whose planned reviews would cost 8 USD together, reviewed with no review cap set in `dev` and in `stable` mode, runs every planned review and records none `skipped: budget`, and a `signals` plan of five sessions with no `review_max_sessions` targets all five
- LLIM-AC5 (LLIM-B4): A fixture `stable` workflow at autonomy `propose` with no `daily_cap_usd` and 500 USD spent that day runs the proposer with no cost cap, an analysis with no `analysis_cap_usd` starts its session with no spend limit, and a trial with no `trial_cap_usd` and no `monthly_trial_cap_usd` holds back no case and is refused for no month's spend
- LLIM-AC6 (LLIM-B5): The same fixtures with a cap given, a review cap of 1.00 USD against reviews of 3.00 USD, an `analysis_cap_usd` of 0 and a `loop_related_max` of 2 against four candidates, hold the work to that value, the analysis exits 2 before any session, and the issue's `related` holds all four
- LLIM-AC7 (LLIM-B6): On a fixture workflow, `config show` holds each of the nine keys as a member with `none` and no row when no layer gives it, holds the row and no member for a key a layer gives, also with `--key` naming it, and holds no member of a key that `--key` leaves out
- LLIM-AC8 (LLIM-B7): A fixture loop child whose judges, reviews, proposer and trial each report a cost, and a fixture analysis record, leave a cost counted under `judges`, `reviews`, `proposals`, `trials` and `analyses`, the reported and the estimated figures apart, in `report --loop` ([IMD-B28](improvement-data.spec.md)), in the child's `loop_summary` ([SIL-B66](loop-summary-and-review-retries.spec.md)) and in the output of an exit whose loop ran inline ([SIL-B67](loop-summary-and-review-retries.spec.md)), with a cap set and reached as with none
