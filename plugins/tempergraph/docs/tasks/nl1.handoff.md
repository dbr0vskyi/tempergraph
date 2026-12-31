# Hand-off: nl1

## Problem

The self-improvement loop stops at nine built-in money and count caps that nobody chose: a stable-mode daily limit of 50 USD, the room a proposal needs, an analysis cap, a trial cap and a monthly trial cap, a review cap and a review share for each mode, a count of signal sessions and the five related items of a new issue. The owner decided on 2026-12-28 that the loop has no limits, including by default: each cap stays an optional setting that a person or a package gives, the loop's spend is shown by kind of work, and the evidence thresholds and size bounds keep their values. Discovery wrote the specs and the record that say it; the plan and the code step build it.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/loop-limits.spec.md` (LLIM-B1, LLIM-B4) states that no cap has a value of its own and that the work a cap bounds runs with no bound in `dev` and `stable` mode alike; each spec of that work says it without the default, in place: `plugins/tempergraph/docs/specs/loop-own-proposals.spec.md` (LOP-B1, LOP-B5, LOP-AC2, LOP-AC4), `plugins/tempergraph/docs/specs/self-improvement.spec.md` (SIL-B20), `plugins/tempergraph/docs/specs/session-review.spec.md` (SRV-B15, SRV-B21, SRV-B23, SRV-B25, SRV-B33, SRV-AC20), `plugins/tempergraph/docs/specs/cause-analysis.spec.md` (CAN-B26, CAN-B28, CAN-B31, CAN-AC2, CAN-AC13), `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (PRP-B7, PRP-AC4), `plugins/tempergraph/docs/specs/cause-prebinding.spec.md` (PBD-B7, PBD-AC12), `plugins/tempergraph/docs/specs/tryout-ends.spec.md` (a scenario of TRE-B23)
- G2: `plugins/tempergraph/docs/specs/loop-limits.spec.md` (LLIM-B5: a printed parameter says its kind and why; LLIM-B8: a cap prints no value and no provenance; LLIM-B9: the suite fails a parameter with no kind or no why and a cap that holds a value), read by `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B28, IMD-B23). The triage note named IMD-B23 as owner; that spec holds about 900 bytes under its 30,720, too few for three behaviours and their criteria, so the rules sit beside the other rules of the caps and IMD-B28 says that a parameter that decides a figure is printed as they say
- G3: `plugins/tempergraph/docs/specs/loop-limits.spec.md` (LLIM-B7 names the kinds), `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B28, the report) and `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md` (SIL-B66, the summary; SIL-B67, the exit output). The owner the triage note assumed, LRF-B15 of `plugins/tempergraph/docs/specs/loop-report-fields.spec.md`, states the cost of the run and of a report's units in a filed report and not what the loop spent, so that spec is untouched
- G4: `plugins/tempergraph/docs/specs/loop-limits.spec.md` (LLIM-B1, LLIM-B2, LLIM-B3, LLIM-B6), modelled on ICAP-B16, ICAP-B18 and ICAP-B20 of `plugins/tempergraph/docs/specs/loop-issue-cap.spec.md`; `plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md` (RST-B20 without its `daily_cap_usd` item, and a `Does not own` row naming the owner), because that spec, the owner the triage note named, has about 30 bytes left under 30,720 and cannot hold nine keys and their rules
- G5: `plugins/tempergraph/docs/adr/the-loop-has-no-built-in-limit-on-its-work.adr.md` replaces `plugins/tempergraph/docs/adr/the-loop-proposes-for-each-cause-it-finds-in-every-mode.adr.md` whole (see Decisions)

## Uncertainties closed

- U1: Assumed: the kinds of spend are `judges`, `reviews`, `analyses`, `proposals` and `trials` (LLIM-B7). The code splits spend differently: `report --loop` counts `children` (a child's judges and reviews together), `proposer` and `trials` and holds no analysis spend (`plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py`, lines 132-144); a child sums its judges, its session reviews and its artifact reviews into one cost (`plugins/tempergraph/engine/src/tempergraph/improve/child.py`, lines 562-567, 705-710 and 719-722) that it writes to one ledger row (same file, lines 896-898), and a proposal's spend counts its proposer session and its judge sessions together (`plugins/tempergraph/engine/src/tempergraph/improve/proposals.py`, lines 1129-1135 and 1211-1221); LRF-B15 holds no spend of the loop (`plugins/tempergraph/docs/specs/loop-report-fields.spec.md`, line 146). If wrong: LLIM-B7, IMD-B28, SIL-B66, SIL-B67 and their criteria are redrawn over the other split and the plan's rows for the per-kind spend change; no cap or setting changes
- U2: Answered: only `loop_issue_cap` has a word for none, which `config show` adds when no layer gives it (`plugins/tempergraph/engine/src/tempergraph/cli/main.py`, lines 1718-1724); every other cap is a parameter record whose `value` is required (`plugins/tempergraph/engine/src/tempergraph/improve/params.py`, lines 9-19), and the dry run prints the plan's `cap_usd` (`plugins/tempergraph/engine/src/tempergraph/cli/improve_review.py`, lines 47-48). So LLIM-B6 adds the same word for the nine keys, SRV-B15 gives the plan's `cap_usd` as null when no cap is given, SRV-B23 prints `no cap`, and LLIM-B8 gives a cap no value and no provenance, so no reader meets the provenance `default_no_data` for a cap
- U3: Answered: with no review cap a plan drops nothing and every planned review is a target (SRV-B21), a review starts whenever no cap is given (SRV-B25), the lift of the cap to one review has nothing to lift (SRV-B33; `plugins/tempergraph/engine/src/tempergraph/improve/review.py`, lines 429-430 already return on no cap), and the signal sessions are unbounded without `review_max_sessions` (`plugins/tempergraph/engine/src/tempergraph/improve/review.py`, line 355; `plugins/tempergraph/engine/src/tempergraph/improve/params.py`, lines 71-75)

## Changed documents

- `plugins/tempergraph/docs/specs/loop-limits.spec.md`: new (LLIM-B1 to LLIM-B9, LLIM-AC1 to LLIM-AC9)
- `plugins/tempergraph/docs/adr/the-loop-has-no-built-in-limit-on-its-work.adr.md`: new; replaces `the-loop-proposes-for-each-cause-it-finds-in-every-mode` whole, restating every part of its decision that still holds, and stands beside five records
- `plugins/tempergraph/docs/adr/the-loop-proposes-for-each-cause-it-finds-in-every-mode.adr.md`: one pointer line (replaced by the new record), nothing else
- `plugins/tempergraph/docs/adr/the-loop-tries-a-prompt-or-lessons-change-on-real-runs.adr.md`: one pointer line (stands beside the new record), nothing else
- `plugins/tempergraph/docs/adr/step-level-trials-run-beside-whole-run-trials-with-a-stated-strength.adr.md`: one pointer line (stands beside the new record), nothing else
- `plugins/tempergraph/docs/adr/first-release-is-simple-trusted-workflows-on-one-machine.adr.md`: one pointer line (stands beside the new record), nothing else
- `plugins/tempergraph/docs/adr/the-loop-judges-the-findings-of-earlier-pauses-at-every-final-exit.adr.md`: one pointer line (stands beside the new record), nothing else
- `plugins/tempergraph/docs/adr/review-depth-follows-mode-and-signals-outside-eval-trials.adr.md`: one pointer line (stands beside the new record), nothing else
- `plugins/tempergraph/docs/specs/improvement-data.spec.md`: IMD-B28 reworded (the thresholds that decide a figure print with their provenance; every parameter prints as LLIM-B5 and LLIM-B8 say); a `Depends on` row
- `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md`: SIL-B66, SIL-B67, SIL-AC78 and SIL-AC79 new; a `Depends on` row
- `plugins/tempergraph/docs/specs/loop-own-proposals.spec.md`: LOP-B1, LOP-B5, LOP-AC2 and LOP-AC4 reworded; the Purpose names the new record; a `Depends on` row
- `plugins/tempergraph/docs/specs/self-improvement.spec.md`: SIL-B20 reworded (it links LLIM-B1 and no longer RST-B20, which no longer holds the daily cap); a `Depends on` row
- `plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md`: RST-B20 loses its `daily_cap_usd` item (LLIM-B1 holds the key) and so gains a `Depends on` row for each of the six specs it links; a `Does not own` row for the caps' keys; collateral, to stay under 30,720 bytes: the Purpose loses its list of users
- `plugins/tempergraph/docs/specs/session-review.spec.md`: SRV-B15, SRV-B21, SRV-B23, SRV-B25, SRV-B33 and SRV-AC20 reworded; they name the daily limit in words, as they did, and link no id of the self-improvement spec, so no `Depends on` row is needed
- `plugins/tempergraph/docs/specs/cause-analysis.spec.md`: CAN-B26, CAN-B28, CAN-B31, CAN-AC2 and CAN-AC13 reworded; a `Depends on` row for the new spec, and the row for `improvement-data.spec.md` dropped because nothing links it
- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md`: PRP-B7 and PRP-AC4 reworded; the Purpose names the new record; a `Depends on` row
- `plugins/tempergraph/docs/specs/cause-prebinding.spec.md`: PBD-B7 and PBD-AC12 reworded; a `Depends on` row
- `plugins/tempergraph/docs/specs/tryout-ends.spec.md`: one scenario of TRE-B23 reworded

## Decisions

- G5: answered a, the owner's answer to the pause: follow the criterion and replace the record whole. The new record restates every part of the earlier decision that still holds (a proposal for each open cause in every mode, none repeated without new evidence, the ladder of levels with `file` as the default, a person merges, the publishing rule) and removes the default of 50 USD with every other built-in cap value; the earlier record gained one pointer line and its body is as accepted
- The owner's ruling of 2026-12-28 ("including by default") is applied to every accepted record that states or relies on one of these defaults: five records gained one pointer line each (`the-loop-tries-a-prompt-or-lessons-change-on-real-runs`, `step-level-trials-run-beside-whole-run-trials-with-a-stated-strength`, `first-release-is-simple-trusted-workflows-on-one-machine`, `the-loop-judges-the-findings-of-earlier-pauses-at-every-final-exit`, `review-depth-follows-mode-and-signals-outside-eval-trials`) and no body was edited; every spec that named the replaced record by path names the new one (`loop-own-proposals.spec.md`, `improvement-proposals.spec.md`). Criterion 7's "a new proposed record beside it" is read as this replacement
- Two records that another record already replaces, `step-level-trials-run-beside-whole-run-trials` and `a-thread-that-ends-without-a-final-exit-is-handed-to-the-loop`, gain no pointer line: a replaced record is read as the reason for an earlier decision and never as a requirement (`decision.rule.md`), and the second is in an older form that the form check refuses once it is touched
- The nine caps stay settings with no value of their own (criterion 1). Their keys are in LLIM-B1; a package declares eight of them under `improvement` by the same name (LLIM-B2); `daily_cap_usd` stays a workflow field
- The keys, the rule of no limit and the printed kind of a parameter sit in a new spec, `loop-limits.spec.md`; each spec of the work a cap bounds keeps what the cap does to that work, and its `Does not own` rows say so. LLIM-B4 states the one rule that holds for every cap (nothing of the work is skipped, refused or cut when no layer gives the cap) and its scenarios point at the behaviours that own each kind of work (SIL-B20, LOP-B1, SRV-B21, PRP-B7, PBD-B7, CAN-B26) without restating their results
- The analysis cap bounds the sessions of `improve analyse`, which a person starts (CAN-B1); a final exit starts no analysis, and the proposer only reads the newest recorded one (`plugins/tempergraph/engine/src/tempergraph/cli/improve.py`, line 817; `plugins/tempergraph/engine/src/tempergraph/improve/proposer_brief.py`, lines 60-70). LLIM-B4 therefore states the analysis case in a scenario of its own and not in the scenario of a final exit
- Spend is counted by the five kinds of LLIM-B7 in the report (IMD-B28), the summary (SIL-B66) and the exit output of an inline loop (SIL-B67), with a cap set or not
- A value that is given is honoured as given, and what a given 0 means stays what each owner spec says today (CAN-B28 refuses an analysis cap of 0, triage A2); a settings file that holds 50 keeps it as a given value (triage A4)
- A given `daily_cap_usd` bounds the loop's proposals and trials in any mode and its judges and reviews in `stable` mode only, as today (SIL-B20, LOP-B1); the specs now say "in stable mode only" where they bound judges and reviews (SRV-B21, SRV-B25, SRV-B33)
- The thresholds and the size bound of one session's input keep their values; a parameter says whether it is a cap or a threshold and why, a cap prints no value (LLIM-B5, LLIM-B8), and the suite fails a parameter with none and a cap with a value (LLIM-B9)
- A new issue lists every candidate unless `loop_related_max` is given; the issue's own record holds all of them either way (PBD-B7)

## Architectural behaviours

- EWB-B2: met. The new spec and the new record name no workflow and no identifier a package declares; the keys are the engine's own settings and examples use placeholders
- EWB-B4: met. No setting name that a package declares is copied (no package under `plugins/` declares one of the nine keys); the `improvement` fields of LLIM-B2 are stated as a general capability of the manifest, and LLIM-B9 is a suite behaviour of the engine's own parameters

## Inferred behaviours

- LLIM-B2: the key's own name is its name under `improvement`; read in `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` (lines 255-256), where a package already declares the two trial caps by their own names, and in ICAP-B16 of `plugins/tempergraph/docs/specs/loop-issue-cap.spec.md`
- LLIM-B3: read in ICAP-B20 of `plugins/tempergraph/docs/specs/loop-issue-cap.spec.md`; a declaration outside a key's range is a warning and gives no cap, as for the issue cap
- LLIM-B5: the criterion asks that a parameter record say its kind and why; the place a person sees a record is `report --loop`, text and `--json` `params`, read in `plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py` (lines 236 and 298)
- LLIM-B6: the word `none` for an unset cap, read in ICAP-B18 and `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (lines 1718-1724)
- LLIM-B8: a cap holds no value and no provenance; read in `plugins/tempergraph/engine/src/tempergraph/improve/params.py` (lines 9-19), where `value` is required, so a cap with no default has no value to record and a provenance of `default_no_data` has nothing to qualify
- LLIM-B9: the criterion asks for a test; stated as a behaviour of the suite, in the manner of EWB-B4 of `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`, so that a criterion can name it
- IMD-B28: the report prints the thresholds that decide a figure with their provenance, read in `plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py` (lines 22-23, 181-193)
- SIL-B67: a detached loop's exit names no spend, because the loop has not spent yet when the exit prints; read in `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (lines 648-739) and SIL-B64
- SRV-B15 and SRV-B23: the plan's `cap_usd` is null and the dry run says `no cap`; read in `plugins/tempergraph/engine/src/tempergraph/cli/improve_review.py` (lines 47-48)
- SRV-B21, SRV-B25, SRV-B33: with no review cap nothing is dropped, lifted or skipped; read in `plugins/tempergraph/engine/src/tempergraph/improve/review.py` (lines 355, 400-436); the daily limit bounds a review in `stable` mode only, read in `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` (lines 95-100)
- LOP-B1: with no `loop_min_room_usd` the proposer starts whenever the day leaves anything; read in `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` (lines 198-203)
- LOP-B5: a trial of the loop is capped at the lower of its trial cap and the day's room, each where given; read in `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` (line 327)
- PRP-B7: with neither trial cap given no case is held back; read in `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` (lines 253-257)
- LLIM-B1: each pair of per-mode review caps becomes one setting (`review_run_cap_usd`, `review_run_share`), because with no default there is nothing to differ by mode (open question 3)

## Open questions

- The names of the settings. LLIM-B1 names the eight new keys after their parameters (`loop_min_room_usd`, `analysis_cap_usd`, `trial_cap_usd`, `monthly_trial_cap_usd`, `review_run_cap_usd`, `review_run_share`, `review_max_sessions`, `loop_related_max`) and keeps `daily_cap_usd`. Options: a) these names; b) one family with the prefix `loop_` for every key. A name is hard to change once people use it. Until answered: a
- The step trial cap. `trial.step_cap_usd` is also a built-in cap on the loop's work (`plugins/tempergraph/docs/specs/step-level-trials.spec.md`, STT-B14) and is not in the task's table. Options: a) leave it as the table does; b) give it no default in a follow-up change of STT-B14. Until answered: a
- One setting or one for each mode. The review cap and the review share had a value for `dev` and one for `stable`; LLIM-B1 holds one setting each. Options: a) one setting each; b) keep a setting for each mode. Until answered: a
- The exit line of a loop that runs after the exit. SIL-B67 names the spend of an inline loop only: a detached loop, the default, has spent nothing when the line prints, so the line holds no spend, and what it spent shows in its `loop_summary` and in `report --loop` once it ends (SIL-B66, IMD-B28). Options: a) as SIL-B67 says; b) the line also names what the thread's earlier loop children spent, read from their summaries. Until answered: a

## Left to the plan

- U4: how the guide's one-machine cost is produced from the store: a figure written by hand at write time from the store's records (triage A3), pinned in no test; the guide already holds one such figure (`plugins/tempergraph/docs/guides/improving-workflows.guide.md`, line 17)
- The guide (criterion 5): lines 15, 17 and 181 state the 50 USD default, `daily_cap_usd` as the way to bound cost and `analysis.cap_usd`; the plan writes in one place that the loop has no limit unless one is set, how to set one (the keys of LLIM-B1, the `improvement` fields, `--set`) and what it costs on one machine, and searches the guide for any other line that names a cap
- The change note (an id and one line of at most 25 words and 200 characters) and the rows of `plugins/tempergraph/docs/adr/README.md` for the new record; the index is generated, never edited by hand
- What a given 0 means for each cap stays what the owner spec and the code say today: an analysis cap of 0 refuses before any session (CAN-B28; `plugins/tempergraph/engine/src/tempergraph/improve/analysis.py`, lines 515-517), a `daily_cap_usd` of 0 leaves the day no room (`plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py`, lines 51-56), and a trial cap of 0 is read as not given (`plugins/tempergraph/engine/src/tempergraph/improve/trials.py`, lines 253-257); the plan keeps each and says in its rows where a given 0 and an unset cap differ
- A new issue that lists every candidate can pass the code host's limit on the size of an issue body; no criterion asks, and the plan decides what the filing does when the host refuses the create (the outbox already keeps a refused create, guide line 48)
- Fixtures and tests that pin a default today (a daily limit of 50, review caps of 5 and 2, shares of 0.25 and 0.1, three signal sessions, a trial cap of 200, a month of 500, an analysis cap of 5, five related items) are found by search and changed; criterion 4's before and after fixtures of the threshold rules are written beside them
- The sentences of LOP-B1 and RST-B20 are over 500 characters, as they were before this change, and stay so; splitting each into behaviours is a later cleanup that this task does not ask for
- Whether `status` or `attention` shows the newest summary's spend (`plugins/tempergraph/engine/src/tempergraph/durability/status.py`, lines 221-226 reads that summary); nothing asks for it

## Reach

- `plugins/tempergraph/engine/src/tempergraph/improve/params.py` (lines 9-19, 59-108): the parameter record gains `kind` and `why` and loses `value` for a cap; the nine values and `max_sessions` go
- `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` (lines 51-56, 78-106, 198-203, 327): the daily limit, what the day counts, the room a proposal needs and a trial's cap read the values
- `plugins/tempergraph/engine/src/tempergraph/improve/review.py` (lines 355-436, 819): the review plan reads the run share, the run cap and the signal count
- `plugins/tempergraph/engine/src/tempergraph/improve/analysis.py` (lines 515-517): reads the analysis cap and refuses at 0
- `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` (lines 743, 817): the one caller that starts an analysis session (`ana.analyse`); no final exit does
- `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` (lines 253-257): reads the trial caps and treats a given 0 as unset
- `plugins/tempergraph/engine/src/tempergraph/improve/prebinding.py` (lines 25, 39, 221): `RELATED_MAX` cuts the related list at five
- `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (line 1363): the second read of the related limit
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py` (lines 22-23, 132-144, 181-193, 236, 248-250, 298): the figure parameters, the spend by children, proposer and trials, and the printed parameter
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_summary.py` (lines 64-101): the summary holds no spend
- `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (lines 562-567, 705-722, 887-898): where a child's cost is summed and written, and where the summary is built
- `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (lines 1129-1135, 1211-1221): a proposal's spend counts its proposer session and its judge sessions together
- `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (lines 648-739, 1713-1726): the exit output of a loop and the `none` word of `config show`
- `plugins/tempergraph/engine/src/tempergraph/settings.py` (lines 233-240, 699-719, 780): the run keys, the package layer and the daily cap
- `plugins/tempergraph/engine/src/tempergraph/package/manifest.py` (lines 166-181): reads and validates the `improvement` fields
- `plugins/tempergraph/engine/src/tempergraph/cli/improve_review.py` (lines 47-48): the dry run prints the plan's cap

## Reading list

- `plugins/tempergraph/docs/specs/loop-limits.spec.md` (LLIM-B1 to LLIM-B9, LLIM-AC1 to LLIM-AC9): the nine keys, the rule of no limit, the printed kind of a parameter and the spend kinds the plan implements
- `plugins/tempergraph/docs/adr/the-loop-has-no-built-in-limit-on-its-work.adr.md` (Decision, Consequences, Risks): the decision and what it gives up
- `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B23, IMD-B28): the parameter record and the report's spend
- `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md` (SIL-B63, SIL-B64, SIL-B66, SIL-B67, SIL-AC78, SIL-AC79): the summary's spend and the exit output
- `plugins/tempergraph/docs/specs/loop-own-proposals.spec.md` (LOP-B1, LOP-B5, LOP-AC2, LOP-AC4): the daily limit and a trial that fits the day
- `plugins/tempergraph/docs/specs/self-improvement.spec.md` (SIL-B20): the daily cap on the judges
- `plugins/tempergraph/docs/specs/session-review.spec.md` (SRV-B15, SRV-B21, SRV-B23, SRV-B25, SRV-B33, SRV-AC20): the review plan with no cap
- `plugins/tempergraph/docs/specs/cause-analysis.spec.md` (CAN-B26, CAN-B28, CAN-B31, CAN-AC2, CAN-AC13): the analysis cap
- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (PRP-B7, PRP-AC4): the trial caps
- `plugins/tempergraph/docs/specs/cause-prebinding.spec.md` (PBD-B7, PBD-AC12): the related list of a new issue
- `plugins/tempergraph/docs/specs/loop-issue-cap.spec.md` (ICAP-B1, ICAP-B16, ICAP-B18, ICAP-B20): the model of a cap with no default
- `plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md` (RST-B20, RST-B22, RST-B31, RST-B32): how a key is given, shown and refused
- `plugins/tempergraph/docs/specs/tryout-ends.spec.md` (TRE-B23): the scenario that names a given daily limit
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md` (EWB-B2, EWB-B4): the suite check that the new keys and LLIM-B9's check must not break
- `plugins/tempergraph/docs/guides/improving-workflows.guide.md` (lines 15, 17, 181): the guide the plan rewrites
- `plugins/tempergraph/engine/src/tempergraph/improve/params.py` (lines 1-128): the parameter record and its table
- `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` (lines 40-110, 190-210, 320-330): the daily limit, the room and the trial's cap
- `plugins/tempergraph/engine/src/tempergraph/improve/review.py` (lines 350-440): the review budget and the lift of the cap
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py` (lines 15-30, 125-150, 230-300): the figure parameters, the spend and the printed parameter
- `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (lines 556-570, 700-725, 884-899): where a child's cost is summed and written
- `plugins/tempergraph/engine/src/tempergraph/settings.py` (lines 225-245, 695-725): the catalog of run keys and the package layer
