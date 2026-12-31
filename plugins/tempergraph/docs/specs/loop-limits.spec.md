# Limits of the loop's work

## Purpose

The self-improvement loop has no built-in limit on how much it reviews, analyses, drafts or tries ([ADR `the-loop-has-no-built-in-limit-on-its-work`](../adr/the-loop-has-no-built-in-limit-on-its-work.adr.md)). Each money or count cap that could bound that work is a run setting with no value of its own: a person or a package may give one, and nothing else does. This spec states which caps there are, how one is given and shown, how what the loop spent is shown by kind of work, and how a printed parameter says whether it is a cap or a threshold. What each cap bounds is stated by the spec of the work it bounds. The thresholds that decide what counts as evidence, and the size bound of one model session's input, are not caps: each has a value of its own.

## Depends on

- `cause-analysis.spec.md`: the work the analysis cap bounds (CAN-B26)
- `cause-prebinding.spec.md`: the work the count of related items bounds (PBD-B7)
- `improvement-data.spec.md`: a parameter and its provenance (IMD-B23); the report's loop spend (IMD-B28)
- `improvement-proposals.spec.md`: the work the trial caps bound (PRP-B7)
- `loop-issue-cap.spec.md`: the issue cap, which has no default either (ICAP-B16, ICAP-B18, ICAP-B20)
- `loop-own-proposals.spec.md`: the work the daily limit bounds in proposals and trials (LOP-B1)
- `loop-summary-and-review-retries.spec.md`: the summary's spend and the exit's output (SIL-B66, SIL-B67)
- `run-settings-and-overrides.spec.md`: the layers (RST-B22); the config verb (RST-B31); refusals before spend (RST-B32)
- `self-improvement.spec.md`: the work the daily limit bounds in the judges (SIL-B20)
- `session-review.spec.md`: the work the review caps bound (SRV-B21)

## Does not own

- What the daily limit does to proposals and trials: `loop-own-proposals.spec.md`
- What the daily limit does to the loop's judges: `self-improvement.spec.md`
- What the review caps do to a plan of reviews: `session-review.spec.md`
- What the analysis cap and a spent analysis cap do: `cause-analysis.spec.md`
- What the trial caps do to a trial: `improvement-proposals.spec.md`
- The list of related items on a new issue: `cause-prebinding.spec.md`
- The issue cap, its range and its word `none`: `loop-issue-cap.spec.md`
- The order of the layers: `run-settings-and-overrides.spec.md`

## Behaviours

### LLIM-B1 The loop's caps are run settings

WHEN the settings catalog is read THE engine SHALL hold at scope `run`, with no default, `daily_cap_usd`, `loop_min_room_usd`, `analysis_cap_usd`, `trial_cap_usd`, `monthly_trial_cap_usd` and `review_run_cap_usd` (each at least 0), `review_run_share` (0 to 1), `review_max_sessions` and `loop_related_max` (whole numbers from 0), each given as every run key is ([RST-B22](run-settings-and-overrides.spec.md)); `daily_cap_usd` is also a field of the workflow, which a flag or a file wins over.

A given 0 is a value, not none given, and means for each key:

- `daily_cap_usd` 0: the day has no room, so a proposal does not start and a trial of the loop is held to what the day leaves, in any mode, and, in `stable` mode, the judges and reviews are skipped ([LOP-B1](loop-own-proposals.spec.md), [SIL-B20](self-improvement.spec.md))
- `loop_min_room_usd` 0: the same as none given, a proposal is skipped only when the day leaves no more than 0
- `analysis_cap_usd` 0: `improve analyse` is refused and starts no session ([CAN-B26](cause-analysis.spec.md))
- `trial_cap_usd` 0: a trial starts no case; `monthly_trial_cap_usd` 0: a trial is refused ([PRP-B7](improvement-proposals.spec.md))
- `review_run_cap_usd` 0 and `review_run_share` 0: a cap of 0 that is lifted to one review ([SRV-B33](session-review.spec.md))
- `review_max_sessions` 0: no session is reviewed and each is skipped as `budget`
- `loop_related_max` 0: a new issue lists no related candidate ([PBD-B7](cause-prebinding.spec.md))

- GIVEN `--set run.review_run_cap_usd=3` WHEN `config show` runs ([RST-B31](run-settings-and-overrides.spec.md)) THEN the row shows 3 with the layer `flag`
- GIVEN a settings file that sets `run.loop_related_max` to 0 WHEN `config show` runs THEN the row shows 0 and the layer of that file's entry
- GIVEN `--set run.review_run_share=1.5` WHEN `run --check` is given it THEN it is refused as `setting_value` before any spend ([RST-B32](run-settings-and-overrides.spec.md))

### LLIM-B2 A package may declare a cap

WHEN a package's `tempergraph.json` declares in its `improvement` object a key of LLIM-B1 other than `daily_cap_usd`, by that key's own name, THE engine SHALL take the value as the key's value for the package's workflow on the rank `package`, below every layer that a flag, a profile or a settings file sets, as [ICAP-B16](loop-issue-cap.spec.md) does for the issue cap.

- GIVEN a package that declares `improvement.trial_cap_usd` 50 and no layer above it sets the key WHEN `config show` runs THEN the row shows 50 with the layer `package` and `improvement.trial_cap_usd` as its `ref`
- GIVEN that package and a settings file whose `defaults` set `run.trial_cap_usd` to 80 WHEN `config show` runs THEN the row shows 80 from that file and the package's 50 as shadowed

### LLIM-B3 A declaration that is no cap is reported

WHEN a package's `improvement` object holds a key of LLIM-B1 other than `daily_cap_usd` with a value that LLIM-B1 does not allow for that key THE engine SHALL report the warning `manifest-field-invalid`, naming the field and saying the package declares no such cap, and read no cap from it, as [ICAP-B20](loop-issue-cap.spec.md) does for the issue cap.

- GIVEN a package that declares `improvement.review_run_share` 1.5 WHEN the package is validated THEN the findings hold the warning and the package's workflow has no cap from it
- GIVEN a package that declares `improvement.review_max_sessions` 0 WHEN the package is validated THEN the findings hold no such warning

### LLIM-B4 No cap has a value of its own

WHEN no layer gives a cap ([RST-B22](run-settings-and-overrides.spec.md)) THE loop SHALL skip, refuse or cut nothing of the work that cap bounds, in `dev` mode and in `stable` mode alike.

- GIVEN no layer gives any cap and 500 USD of loop spend that day WHEN a final exit that files a new issue is handled in `dev` mode and in `stable` mode at autonomy `trial` THEN none of the work that [SIL-B20](self-improvement.spec.md), [LOP-B1](loop-own-proposals.spec.md), [SRV-B21](session-review.spec.md), [PRP-B7](improvement-proposals.spec.md) and [PBD-B7](cause-prebinding.spec.md) each bound is skipped, refused or cut, and no record of it holds `daily_cap`, `skipped: budget` or `cap_reached`
- GIVEN a settings file that gives `trial_cap_usd` and no other cap WHEN the same exit is handled in either mode THEN its trial is held to that cap as [PRP-B7](improvement-proposals.spec.md) says, and none of the work of another cap is skipped, refused or cut
- GIVEN no layer gives `analysis_cap_usd` WHEN `improve analyse` is about to start a session in either mode THEN the session is neither refused nor given a spend limit, as [CAN-B26](cause-analysis.spec.md) says

### LLIM-B5 A printed parameter says its kind and why

WHEN `report --loop` prints a parameter THE engine SHALL print with its name its `kind`, `cap` (a bound on money or count) or `threshold` (what decides whether something counts as evidence, or the size bound of one session's input), and its `why`, in the text and under `params` in `--json`.

- GIVEN a fixture state root WHEN `report --loop --json` runs THEN every entry of `params` holds a `kind` of `cap` or `threshold` and a `why` that is not empty
- GIVEN the same state root WHEN `report --loop` runs THEN each line that prints a parameter names its kind

### LLIM-B6 `config show` says no cap in a word

WHEN `config show` ([RST-B31](run-settings-and-overrides.spec.md)) runs and no layer gives a key of LLIM-B1 THE engine SHALL add to the document the member of that key's name with the word `none`, beside the rows, leaving out a key that `--key` does not match, as [ICAP-B18](loop-issue-cap.spec.md) does for the issue cap.

- GIVEN no layer gives `run.trial_cap_usd` WHEN `config show` runs THEN the document holds `trial_cap_usd` `none` and no row for the key
- GIVEN a settings file that sets `run.trial_cap_usd` to 0 WHEN `config show` runs THEN the document holds the row with 0 and no `trial_cap_usd` member
- GIVEN no layer gives any cap and `--key run.analysis_cap_usd` WHEN `config show` runs THEN the document holds `analysis_cap_usd` `none` and no other cap member

### LLIM-B7 The loop's spend is shown by kind of work

WHEN `report --loop`, a `loop_summary` record or the output of an exit whose loop ran inline shows what the loop spent THE engine SHALL show it by kind of work: `judges` (the friction and outcome judges), `reviews` (session reviews and artifact reviews, retries included), `analyses`, `proposals` (each proposer session with its judge) or `trials`, the reported cost and the estimated cost apart.

- GIVEN a review that failed and was retried, each of its two sessions reporting 0.10 USD WHEN the child's `loop_summary` is read THEN `reviews` holds 0.20 USD reported
- GIVEN a proposer session that cost 0.40 USD and its judge session that cost 0.10 USD WHEN `report --loop --json` runs THEN `proposals` holds 0.50 USD and `judges` holds none of it
- GIVEN an analysis record whose one session reported 0.40 USD WHEN `report --loop --json` runs THEN `analyses` holds 0.40 USD reported and no other kind holds it

### LLIM-B8 A cap is printed with no value

WHEN `report --loop` prints a parameter whose `kind` is `cap` THE engine SHALL print it with no `value` and no `provenance`, whatever a person or a package has given for that cap (LLIM-B1).

- GIVEN a settings file that gives `trial_cap_usd` 50 WHEN `report --loop --json` runs THEN no entry of `params` whose `kind` is `cap` holds a `value` or a `provenance`
- GIVEN the same state root WHEN it runs THEN each entry whose `kind` is `threshold` holds a `value` and a `provenance` ([IMD-B23](improvement-data.spec.md))

### LLIM-B9 The suite fails a parameter with no kind and a cap with a value

WHEN the engine's suite checks the loop's parameters THE suite SHALL fail and name each parameter that has no `kind` or no `why` and each `cap` that holds a `value`.

- GIVEN a set of parameters in which one has no `why` WHEN the suite checks the set THEN the check fails and names that parameter
- GIVEN a set in which a `cap` holds a `value` WHEN the suite checks it THEN the check fails and names that cap
- GIVEN the engine's own parameters WHEN the suite checks them THEN the check passes

## Acceptance criteria

- LLIM-AC1 (LLIM-B1): On a fixture workflow, each of the nine keys has a row in `config show` with the layer `flag` for a `--set`, one with the layer of the entry for a settings file that sets it, one showing 0 for a file that sets 0, and is refused as `setting_value` in the same words by `run --check`, `run` and `resume`, before any file is created under the state root, for a value below 0, a `review_run_share` above 1 or a count that is not a whole number
- LLIM-AC2 (LLIM-B2): For a fixture package that declares `improvement.trial_cap_usd` 50, `config show` prints the key with the layer `package`, and a flag, a profile and a settings file each win over it and show it as shadowed
- LLIM-AC3 (LLIM-B3): For a fixture package that declares `improvement.review_run_share` 1.5, `improvement.review_max_sessions` -1, `true` or `"2"`, the manifest read and the validation each hold a `manifest-field-invalid` warning and no cap comes from it, and for 0 or no declaration neither does
- LLIM-AC4 (LLIM-B4): A fixture `dev` workflow and a fixture `stable` workflow, with no cap given and 500 USD of loop spend that day, run at a final exit with stand-in sessions every planned review and every case of one trial and record no `daily_cap`, `skipped: budget` or `cap_reached`, with only `trial_cap_usd` given the trial alone is held to it ([PRP-B7](improvement-proposals.spec.md)), and an `improve analyse` session that starts with no `analysis_cap_usd` given has no spend limit ([CAN-B26](cause-analysis.spec.md))
- LLIM-AC5 (LLIM-B5): `report --loop --json` on a fixture state root holds on every entry of `params` a `kind` of `cap` or `threshold` and a `why` that is not empty, and the text of the report names the kind on each line that prints a parameter
- LLIM-AC6 (LLIM-B6): On a fixture workflow, `config show` holds each of the nine keys as a member with `none` and no row when no layer gives it, holds the row and no member for a key a layer gives, also with `--key` naming it, and holds no member of a key that `--key` leaves out
- LLIM-AC7 (LLIM-B7): A fixture loop child whose judges, reviews, proposer and trial each report a cost, and a fixture analysis record, leave a cost under `judges`, `reviews`, `proposals`, `trials` and `analyses`, the reported and the estimated figures apart, in `report --loop` ([IMD-B28](improvement-data.spec.md)), in the child's `loop_summary` ([SIL-B66](loop-summary-and-review-retries.spec.md)) and in the output of an exit whose loop ran inline ([SIL-B67](loop-summary-and-review-retries.spec.md)), with a cap set and reached as with none
- LLIM-AC8 (LLIM-B8): `report --loop --json` on a fixture state root with a cap given by a settings file holds no `value` and no `provenance` on any entry of `params` whose `kind` is `cap`, and both on every entry whose `kind` is `threshold`
- LLIM-AC9 (LLIM-B9): The suite's check of a fixture set of parameters fails and names a parameter with no `kind`, one with no `why` and a `cap` that holds a `value`, and passes on the engine's own parameters
- LLIM-AC10 (LLIM-B1): On fixtures, a given 0 for `review_run_cap_usd` and `review_run_share` reviews the first target only and skips the rest as `budget`, for `review_max_sessions` reviews none and skips each as `budget`, for `loop_related_max` lists no candidate, for `loop_min_room_usd` skips no proposal that the day leaves 4 USD for, and for `daily_cap_usd`, `analysis_cap_usd`, `trial_cap_usd` and `monthly_trial_cap_usd` holds the work back as the list of LLIM-B1 says
