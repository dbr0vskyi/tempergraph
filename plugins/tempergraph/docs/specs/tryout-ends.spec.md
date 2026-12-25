# How a tryout ends

## Purpose

A tryout (`real-run-tryouts.spec.md`) ends by itself. This spec owns what is counted over its runs, when the counts restart, the ends and their reasons, what a kept change gets (offered only, or also in use), the verbs that end, drop and list tryouts, the loop report's funnel and the spend a tryout adds. Everything is decided from records with no model, and runs graded by different graders are never added together. A judged pass alone never counts as better: where a judge grades the cause, a change is kept only with further evidence that no judge gave, and that evidence is only as good as the checks behind it, so a prompt that learns to satisfy a weak judge can still pass them. Most tryouts end with no difference shown, which is recorded and is no failure. The person who owns the workflow and the loop depend on it.

## Depends on

- `real-run-tryouts.spec.md`: the switch a setting turns off and why a starting run has no group (TRY-B10, TRY-B25)
- `cause-rates-by-version.spec.md`: how a cause is counted (CRV-B3, CRV-B4)
- `self-improvement.spec.md`: final exits and the daily cap (SIL-B9, SIL-B20)
- `run-outcome.spec.md`: outcomes and escapes (OUT-B19, OUT-B26)
- `observability-and-cost.spec.md`: gate escapes and run cost (OBS-B15)
- `supervision-metrics.spec.md`: undesigned touches (SUP-B10)
- `feedback-and-judge-reliability.spec.md`: labels (FBK-B9)
- `improvement-proposals.spec.md`: the draft pull request, the proposal's state and its request's state (PRP-B8, PRP-B13, PRP-B26)
- `trial-comparability.spec.md`: the trial that bars a draft pull request (TCO-B2)
- `step-level-trials.spec.md`: the step trial that bars one (STT-B25)
- `improvement-data.spec.md`: parameters and the funnel (IMD-B22, IMD-B23)
- `durability-and-resume.spec.md`: the engine build of a process (DUR-B11)
- `engine-cli.spec.md`: the caller a verb records (CLI-B16)
- `security.spec.md`: the publish boundary (SEC-B9)

## Does not own

- Which proposals are tried, which runs take part and what they read: `real-run-tryouts.spec.md`
- Trials on kept cases and their decision rule: `improvement-proposals.spec.md`
- A cause rate per version: `cause-rates-by-version.spec.md`

## Behaviours

### TRE-B1 Which runs are counted

WHEN a comparison is made THE engine SHALL count in the groups `with` and `without` only the runs of them that have a final exit ([SIL-B9](self-improvement.spec.md)), reached the cause's unit ([CRV-B4](cause-rates-by-version.spec.md)), were not moved to other content and ran on the current ground (TRE-B11).

- GIVEN a `with` run that paused and has no final exit WHEN a comparison is made THEN it is left out as `no_final_exit`
- GIVEN runs short of the unit, one moved with `--use-registered` and one on an earlier ground WHEN compared THEN they are left out as `not_reached`, `moved` and `other_ground`

### TRE-B2 The cause is counted as cause rates are

WHEN a comparison counts the cause a change was proposed for THE engine SHALL count it in each group's counted runs as a version's cause is counted: a judge block over judgements ([CRV-B3](cause-rates-by-version.spec.md)), any other cause over runs ([CRV-B4](cause-rates-by-version.spec.md)).

- GIVEN a judge block on a criterion and a group of 20 runs holding 26 judgements with a status of it, 8 of them blocked on it, WHEN counted THEN the group's rate is 8 of 26

### TRE-B3 The guards on cost, pauses and touches

WHEN a comparison is made THE engine SHALL figure per group the median cost per counted run, and the mean `pause` records and mean `undesigned` touches ([SUP-B10](supervision-metrics.spec.md)) per run of the group on the current ground that reached the unit, ended or not.

- GIVEN a `with` run paused and unanswered WHEN a comparison is made THEN its pauses and touches are in the group's means

### TRE-B4 The guards on passes, outcomes and later evidence

WHEN a comparison is made THE engine SHALL figure per group the mean, over its counted runs, of a run's share of gates passed on the first attempt, the raw met rate ([OUT-B19](run-outcome.spec.md)), the share of runs holding an escape ([OUT-B26](run-outcome.spec.md)) and the share holding a contradicted judged pass, one that a gate escape ([OBS-B15](observability-and-cost.spec.md)) or a `disagree` label ([FBK-B9](feedback-and-judge-reliability.spec.md)) names.

- GIVEN a `with` run graded `met` and rerun later WHEN the next comparison is made THEN it holds an escape
- GIVEN a judged pass a person labelled `disagree` WHEN compared THEN the run holds a contradicted pass

### TRE-B5 The margin of each guard

WHEN a guard is judged THE engine SHALL take as its margin `tryout.guard_cost` (0.15 of the `without` median), `tryout.guard_pauses` and `tryout.guard_touches` (0.25 a run), `tryout.guard_first_try` and `tryout.guard_met` (0.10), `tryout.guard_defect` (0.05, for escapes) and `tryout.guard_contradiction` (0.05, for contradicted passes).

- GIVEN a `without` median cost of 1.00 USD WHEN the `with` median is 1.15 THEN it is within the margin, and at 1.16 past it
- GIVEN no escape in the `without` group WHEN the `with` share of escapes is 0.05 THEN it is within the margin, and at 0.10 past it

### TRE-B6 A broken guard reverts at once

WHEN a final exit or later record shows a guard worse with the change by more than its margin, over at least `tryout.guard_min_runs` (8) runs a group and at p ≤ `tryout.guard_alpha` (0.01) in a one-sided rank-sum test, THE engine SHALL end as `reverted`, with `guard_` and the guard's name, a tryout that is `live` or `kept`.

- GIVEN 8 counted runs a group, each `with` run paused once and no `without` run paused, WHEN the eighth is counted THEN it is `reverted` with `guard_pauses`
- GIVEN the same figures with 7 runs in one group WHEN they are compared THEN it stays `live`
- GIVEN a `kept` tryout WHEN a later label breaks the contradiction guard THEN it is `reverted` with `guard_contradiction`

### TRE-B7 A tryout is looked at twice at most

WHEN the smaller group first holds `tryout.first_look` (20) counted runs, or first holds `tryout.max_runs` (40), THE engine SHALL take a look at the tryout for that size, each size once in its whole life, restarts included.

- GIVEN about 5 counted final exits a day split by `tryout.share` 0.5 WHEN the tryout runs THEN the first look comes after about 8 days and the second after about 16
- GIVEN a tryout restarted after its look at 20 WHEN its smaller group holds 20 on the new ground THEN no look is taken until 40

### TRE-B8 When a change is kept

WHEN a look finds the cause's rate lower with the change, a one-sided Fisher exact test on each group's count of runs holding an occurrence giving p ≤ `tryout.alpha` (0.05) / 2, every guard within its margin and, of the runs that had the group `with` or refused it, at most `tryout.max_refused_share` (0.2) having refused it, THE engine SHALL end the tryout `kept`.

- GIVEN 40 counted runs per group, 20 of the `without` ones with an occurrence, WHEN the look at 40 is taken THEN 10 `with` runs with one is `kept` and 11 is not
- GIVEN 5 of 40 `without` runs with an occurrence and none of 40 `with` WHEN that look is taken THEN it is not `kept`
- GIVEN two groups that read the same content and no refusal WHEN many tryouts run to their ends THEN at most 5 in 100 end `kept` by this rule, a simulation of it giving 1 to 2 in 100 for a cause in 10 to 60 percent of runs

### TRE-B9 A judged cause needs evidence past the judge

WHEN the cause is a judge block, or a criterion a judge grades left unmet, THE engine SHALL end a tryout `kept` only where, besides TRE-B8, at least `tryout.min_confirmed` (10) `with` runs hold a confirmed pass and the share of judged-pass runs confirmed is not lower with the change than without it by more than `tryout.guard_confirmed` (0.10).

- GIVEN a judge block cut from 20 of 40 to 4 of 40 and 6 `with` runs confirmed WHEN the look is taken THEN it is not `kept`
- GIVEN the same figures, 14 runs confirmed and the confirmed share no lower WHEN the look is taken THEN it is `kept`
- GIVEN the same figures, 14 runs confirmed and the confirmed share 0.11 lower with the change WHEN the look is taken THEN it is not `kept`
- GIVEN a judge that is not `reliable` and `accepted` ([PRP-B20](improvement-proposals.spec.md)) and the same figures with 14 confirmed WHEN the look is taken THEN it is `kept`, though a trial of that change is refused for that judge, the evidence being no judge's

### TRE-B10 What confirms a judged pass

WHEN a judged pass of the cause's criterion is followed in its run by a passing check of a later gate or an outcome criterion met by a check or a person, or gets a person's `agree` label, and its run holds no escape and no gate escape or `disagree` label names the pass, THE engine SHALL count the pass confirmed.

- GIVEN a judged pass and a later unit whose check passes WHEN counted THEN it is confirmed
- GIVEN a judged pass followed by nothing but judges' verdicts, an audit's `agree` among them, WHEN counted THEN it is not confirmed

### TRE-B11 Only runs on one ground are compared

WHEN the ground of a `live` tryout changes, ground being the registered content versions, the engine build ([DUR-B11](durability-and-resume.spec.md) `engine_digest`) and the judges' executors, models and efforts as the declaration and settings files give them, and its change still applies THE engine SHALL restart its counts on the new ground and record `tryout_restarted` with each of `content`, `engine` and `judge` that changed, and SHALL leave out as `other_ground`, restarting nothing, a run whose own options name another executor, model or effort for a step or a judge.

- GIVEN 12 counted runs WHEN a criterion is reworded and registered THEN they are left out as `other_ground` and the restart says `content`
- GIVEN 12 counted runs WHEN another engine build runs the next one THEN the restart says `engine`
- GIVEN 12 counted runs WHEN one run starts with `--judge-model` or `--model` naming another model THEN that run is left out as `other_ground` and no restart is recorded

### TRE-B12 A tryout that cannot run stops

WHEN the registered content holds a `live` or `waiting` tryout's change; applying it to registered content without it fails or gives a package that fails to load or `validate`; its pull request is closed without a merge ([PRP-B26](improvement-proposals.spec.md)); or that content lacks a unit or criterion that its cluster names, THE engine SHALL end it `stopped` with `in_source`, `does_not_apply`, `declined` or `cause_gone`, the first that applies.

- GIVEN a registration that rewrote the change's lines WHEN a final exit is recorded THEN it is `stopped` with `does_not_apply`
- GIVEN a registration that holds the change WHEN a final exit is recorded THEN it is `stopped` with `in_source`
- GIVEN a registration that takes the change and then fails `validate` WHEN a final exit is recorded THEN it is `stopped` with `does_not_apply`

### TRE-B13 One setting stops every tryout

WHEN a start or a final exit finds `loop_tryout: off` ([TRY-B10](real-run-tryouts.spec.md)) in a user or project override file THE engine SHALL end every `live` and `waiting` tryout it covers `stopped`, and at `use` every `kept` one it covers `lapsed`, with `switched_off`, recording the file and the caller of that start or exit, once a starting run has recorded why it has no group ([TRY-B25](real-run-tryouts.spec.md)).

- GIVEN a live and a waiting tryout and that line in the user's file WHEN a person starts a run THEN it records `refused_setting` for the live one, reads no tried change, and both are then `stopped`
- GIVEN a live tryout WHEN one run starts with `--no-tryout` THEN no tryout ends

### TRE-B14 A person can stop a tryout

WHEN `improve tryout stop <id>` names a `live` or `waiting` tryout THE engine SHALL end it at once `stopped` with `person`, needing no code host and recording the caller ([CLI-B16](engine-cli.spec.md)).

- GIVEN a live tryout and no `gh` WHEN an agent stops it THEN the record holds the agent and the next run reads no change
- GIVEN an ended tryout WHEN the verb names it THEN it exits 2 and writes nothing

### TRE-B15 A tryout with no difference shown ends

WHEN a `live` tryout has had its look at `tryout.max_runs` without ending, or `tryout.max_days` (45) days have passed since it went `live`, THE engine SHALL end it `no_difference` with `max_runs` or `max_days`, filing nothing.

- GIVEN a cause in half the runs that the change halves WHEN tryouts run to the end THEN by the cause rule alone about 6 in 10 are `kept`, and of changes from 50 % to 35 % only about 1 in 4, of a 30 % cause halved about 1 in 3 and of a 10 % cause halved about 1 in 16, the guards lowering each of them by an amount no data gives
- GIVEN 45 days and 12 counted runs per group WHEN the next exit is recorded THEN it is `no_difference` with `max_days`

### TRE-B16 A kept change is offered, and used only at `use`

WHEN a tryout ends `kept` THE engine SHALL apply its change, at `tryout.kept_use` `offer` (the working default), to the content of no run started after it, and at `use` to the runs [TRY-B29](real-run-tryouts.spec.md) names.

- GIVEN a `kept` tryout at `offer` and no `live` one WHEN a run of any caller starts THEN it reads the registered content
- GIVEN a `kept` tryout at `use` WHEN a run starts THEN it reads the change and records `in_use`

### TRE-B18 A kept change is offered to the source

WHEN a tryout ends `kept` at effective autonomy `propose` or `trial` THE engine SHALL offer its change to the source, save as TRE-B32 says, in a draft pull request opened as `improve open` does ([PRP-B8](improvement-proposals.spec.md)) or as a comment on the open one, whatever a trial of the proposal decided, leaving the proposal `opened` ([PRP-B13](improvement-proposals.spec.md)) and merging nothing.

- GIVEN a never-opened proposal whose trial decided `not_shown` WHEN its tryout ends `kept` at autonomy `propose` THEN one draft pull request opens, the proposal is `opened` and nothing is merged
- GIVEN autonomy `file` WHEN a tryout ends `kept` THEN nothing is pushed and the proposal keeps its state

### TRE-B32 A trial can hold back the offer

WHEN the last trial of a `kept` tryout's proposal bars a draft pull request ([TCO-B2](trial-comparability.spec.md), [STT-B25](step-level-trials.spec.md)) THE engine SHALL open none for the tryout, which stays `kept`.

- GIVEN a never-opened proposal whose last trial ended `not_comparable` WHEN its tryout ends `kept` at autonomy `trial` THEN no pull request opens and `tryout_skipped` says `barred_by_trial`
- GIVEN that proposal trialled anew and decided `not_shown` WHEN the next final exit is recorded THEN the draft pull request opens

### TRE-B33 An offer carries the figures

WHEN the engine or `improve open` opens a draft pull request, or the engine comments on one, for the proposal of a `kept` tryout THE engine SHALL give in it the figures of TRE-B24 and no text of a run ([SEC-B9](security.spec.md)).

- GIVEN a kept tryout at autonomy `file` WHEN a person runs `improve open` THEN the body holds the rule sentence, the runs per group and each guard's figure
- GIVEN a kept tryout whose proposal has an open pull request WHEN it ends at autonomy `propose` THEN one comment on it holds the same figures

### TRE-B19 A kept tryout can lapse

WHEN a `kept` tryout's pull request is closed without a merge; the registered content holds its change; applying it to registered content without it fails or gives a package that fails to load or `validate`; or a registration or settings file changes what grades a unit it edits (check, brief, criteria, judge executor, model or effort, or outcome file), THE engine SHALL end it `lapsed` with `declined`, `in_source`, `does_not_apply` or `ground_changed`, the first that applies, also where its change is in use (TRE-B34).

- GIVEN a `kept` tryout WHEN the merged package is registered THEN it is `lapsed` with `in_source`
- GIVEN the same WHEN a criterion of an edited unit is reworded and registered THEN it is `lapsed` with `ground_changed`
- GIVEN a `kept` tryout WHEN a registration changes only another unit's template THEN it stays `kept`
- GIVEN a `kept` tryout in use WHEN another engine build runs THEN it stays `kept` and in use

### TRE-B20 A person can drop a kept change

WHEN `improve tryout drop <id>` names a `kept` tryout THE engine SHALL end it at once `lapsed` with `dropped`, needing no code host and recording the caller ([CLI-B16](engine-cli.spec.md)).

- GIVEN a `kept` tryout not yet offered for want of a code host WHEN it is dropped THEN no later final exit offers it
- GIVEN a `live` tryout WHEN `drop` names it THEN it exits 2 naming `stop`

### TRE-B21 A reverted change is noted on its request

WHEN a tryout ends `reverted` while its proposal's pull request is open THE engine SHALL comment the guard's name and figures on it and close nothing.

- GIVEN an `opened` proposal WHEN its tryout ends `reverted` THEN one comment names the guard and its figures and the request stays open

### TRE-B22 A tryout's extra cost is loop spend

WHEN the engine figures a UTC day's loop spend against `daily_cap_usd` ([SIL-B20](self-improvement.spec.md)) THE engine SHALL add, for each `with` or `in_use` run that ended that day, its cost above the median cost of its tryout's counted `without` runs, never below zero.

- GIVEN a `with` run of 1.50 USD against a median of 1.00 WHEN the day's spend is figured THEN it adds 0.50
- GIVEN a `with` run cheaper than that median WHEN the spend is figured THEN it adds nothing

### TRE-B23 The daily limit stops drawing

WHEN a UTC day's loop spend, with what TRE-B22 adds, reaches the limit of [SIL-B20](self-improvement.spec.md) THE engine SHALL draw no further run into a group that day and give no `in_use` run its change, recording `daily_cap`.

- GIVEN the day's spend at a limit in force (a person's `daily_cap_usd`, or stable mode's default) WHEN a run starts THEN it reads no tried change and records `daily_cap`

### TRE-B24 Each comparison is a record

WHEN a final exit or a later record about a run of a `live` or `kept` tryout is written THE engine SHALL record `tryout_compared` with, per group, the runs counted and left out by reason, the cause's occurrences and denominator and each guard's figure.

- GIVEN a `with` run's final exit WHEN the record is read THEN it holds both groups' counts and figures
- GIVEN a live tryout WHEN a dry run exits THEN no comparison is recorded

### TRE-B25 Every end carries one reason

WHEN a tryout becomes `kept`, `reverted`, `no_difference`, `stopped` or `lapsed` THE engine SHALL record that state with one reason of it: `rule_met`, a `guard_` name, `max_runs`, `max_days`, `person`, `switched_off`, `does_not_apply`, `in_source`, `declined`, `cause_gone`, `dropped` or `ground_changed`.

- GIVEN a tryout kept by TRE-B8 WHEN its record is read THEN it holds `kept` and `rule_met`
- GIVEN a tryout reverted by a cost guard WHEN its record is read THEN it holds `reverted` and `guard_cost`

### TRE-B26 A step that cannot be done is counted

WHEN a comparison or an offer cannot be made THE engine SHALL record `tryout_skipped` with `unreadable`, `no_code_host` or `barred_by_trial` and try it at the next final exit, leaving the run's exit code as it was.

- GIVEN a `kept` tryout and a code host that cannot be reached WHEN it ends THEN `tryout_skipped` says `no_code_host` and a later exit offers it

### TRE-B27 One verb lists every tryout

WHEN `improve tryout list [<workflow>] [--json]` runs THE engine SHALL print, read-only, every tryout with its state and reason, runs per group and started `in_use`, the cause's figures, each guard's figure against its margin, the looks taken, each parameter with its provenance and, for a `kept` one not yet offered, the `improve open` call that offers it, or `barred_by_trial` where TRE-B32 holds it back.

- GIVEN a live and two ended tryouts WHEN the verb runs THEN all three are listed, the ended ones with their end and reason
- GIVEN a `kept` tryout at autonomy `file` WHEN the verb runs THEN its row names `improve open` with the proposal id

### TRE-B28 The loop report counts tryouts

WHEN `report --loop` prints a workflow's funnel ([IMD-B22](improvement-data.spec.md)) THE engine SHALL add the number of tryouts `live` in the window as tried, the numbers that became `kept`, `reverted`, `no_difference` and `stopped` in it, and the runs left out and steps skipped by reason.

- GIVEN two `kept`, one `reverted` and one `no_difference` tryout in the window WHEN `report --loop --json` runs THEN tried is 4, kept 2, reverted 1, no difference 1 and stopped 0

### TRE-B29 Equal groups check the rule

WHEN `improve tryout aa <workflow> <cluster_id>` runs THE engine SHALL take a tryout of no change, both of whose groups read the registered content, compare and end it by these rules, and offer nothing from it.

- GIVEN an equal-groups tryout WHEN a run of each group starts THEN both read the registered content
- GIVEN an equal-groups tryout WHEN it ends `kept` THEN no pull request is opened and no later run changes

### TRE-B30 Thresholds are parameters

WHEN a tryout rule uses a threshold THE engine SHALL read it from a parameter record ([IMD-B23](improvement-data.spec.md)) under the name the rule gives, with the default given there and provenance `default_no_data`.

- GIVEN `tryout.max_runs` changed to 60 by a configuration change WHEN a live tryout is compared THEN the second look is at 60
- GIVEN no change WHEN `improve tryout list --json` runs THEN each parameter holds `default_no_data`

### TRE-B31 No model decides

WHEN a tryout is compared, ended or offered THE engine SHALL decide it from records alone, starting no model session.

- GIVEN a tryout compared, kept and offered WHEN the logs are read THEN none holds a session started for it

### TRE-B34 A kept change in use is a tryout still

WHEN a tryout is `kept` and in use ([TRY-B29](real-run-tryouts.spec.md)) THE engine SHALL leave every `in_use` run out of every comparison, record each as `tryout_run` with the group `in_use`, end the use at once by the revert of TRE-B6, the setting of TRE-B13, the lapses of TRE-B19 or `improve tryout drop` (TRE-B20), and leave the package's source as TRY-B20 says; no guard sees an `in_use` run, so a harm after the keep is seen by the labels of TRE-B6 and by a person only.

- GIVEN a `kept` tryout in use and 12 runs started under it WHEN a comparison is made THEN none of the 12 is counted and `improve tryout list` shows 12 started `in_use`
- GIVEN that tryout WHEN `improve tryout drop` runs THEN the next run reads the registered content and the record holds `dropped` and the caller
- GIVEN that tryout and `loop_tryout: off` in the user's file WHEN a run starts THEN it reads no change and records `refused_setting`, and the tryout is `lapsed` with `switched_off`
- GIVEN that tryout WHEN the pull request of its change is merged and registered THEN it is `lapsed` with `in_source` and the next run reads the registered content, which holds the change

## Acceptance criteria

- TRE-AC1 (TRE-B1): A comparison over fixture runs, some without a final exit, one short of the unit, one moved and one on an earlier ground, counts only the rest and names each other's reason
- TRE-AC2 (TRE-B2): For a judge-block fixture and another cause the group figures equal what CRV-B3 and CRV-B4 give over the same runs
- TRE-AC3 (TRE-B3, TRE-B4): Over fixture records each group's guard figures equal hand-figured values, a paused unanswered run counting in pauses and touches only
- TRE-AC4 (TRE-B5, TRE-B6): A figure past its margin with p ≤ 0.01 and 8 runs a group breaks its guard, and one with 7 runs, a larger p or a difference inside the margin does not
- TRE-AC5 (TRE-B6): A live tryout and a kept one become `reverted` with the guard's name at the exit or label that breaks the guard
- TRE-AC6 (TRE-B7): Looks are taken at 20 and 40 counted runs of the smaller group, once each in a tryout's life with a restart between them
- TRE-AC7 (TRE-B8): Over groups of 40, a cause in 20 without is kept at 10 with and not at 11, one in 5 without is not kept at 0, and a figure past a margin or a refused share above 0.2 blocks `kept`
- TRE-AC8 (TRE-B8): Of 10,000 simulated equal-groups tryouts run by these rules at most 500 end `kept`
- TRE-AC9 (TRE-B9, TRE-B10): A judge-block tryout whose cause falls with fewer than 10 confirmed `with` runs is not kept, with 14 it is unless the confirmed share is 0.11 lower with the change, and a pass followed only by judges' verdicts is not confirmed
- TRE-AC10 (TRE-B11): A reworded criterion, another engine build and another judge model in a settings file each restart the counts with their word, one run with `--judge-model` is left out and restarts none, and no figure adds runs of two grounds
- TRE-AC11 (TRE-B12, TRE-B13): Each loss of TRE-B12 and a `loop_tryout: off` line in a file end a tryout `stopped` with its reason, the line's end recording the file and the caller, and `--no-tryout` on a run ends none
- TRE-AC12 (TRE-B14, TRE-B20): `stop` ends a live tryout and `drop` a kept one with no `gh`, each recording the caller, and each exits 2 writing nothing for another state
- TRE-AC13 (TRE-B15): A tryout with no keep after its second look, or at 45 days, ends `no_difference` and files nothing
- TRE-AC14 (TRE-B16): At `offer`, after `kept` with no `live` tryout, a run of every caller kind, a scheduled one included, reads the registered content
- TRE-AC15 (TRE-B18, TRE-B21): Against a fake code host a kept tryout, one of a `not_shown` trial included, opens or comments one draft pull request with no text of a run, leaves its proposal `opened` and merges nothing, at autonomy `file` opens none, and a reverted opened one gains one comment and stays open
- TRE-AC16 (TRE-B19): A kept tryout lapses with `declined`, `in_source`, `does_not_apply` and `ground_changed` at each cause, and a change of another unit's template leaves it `kept`
- TRE-AC17 (TRE-B22, TRE-B23): Under `daily_cap_usd` the day's spend holds each `with` run's cost above the `without` median, and once at the limit a start records `daily_cap`
- TRE-AC18 (TRE-B24, TRE-B25, TRE-B26): Each comparison, end and skipped step of a fixture tryout is a record with its figures and a listed reason, none holding text of a run
- TRE-AC19 (TRE-B27): `improve tryout list --json` over a live, a waiting and two ended tryouts holds all four with states, reasons, counts, figures, looks and parameters, names the `improve open` call for a kept one not yet offered, and writes nothing
- TRE-AC20 (TRE-B28): `report --loop --json` over fixture tryouts holds the five counts and the reasons of runs left out and steps skipped
- TRE-AC21 (TRE-B29): Runs of both groups of an equal-groups tryout read the registered content, it is compared and ended by the same rules, and at its end no pull request is opened and no later run reads a change
- TRE-AC22 (TRE-B30, TRE-B31): A changed `tryout.max_runs` moves the second look, each parameter prints `default_no_data`, and no session starts to compare, end or offer
- TRE-AC23 (TRE-B32, TRE-B26, TRE-B27): Against a fake code host, a kept tryout whose proposal's last step trial ended `not_comparable` or `aborted` opens no pull request at autonomy `trial`, records `barred_by_trial`, stays `kept` and is listed with it, and opens one at the next final exit after a new trial decides `not_shown`
- TRE-AC24 (TRE-B33): Against a fake code host, the pull request that the engine or `improve open` writes for a `kept` tryout's proposal, and the comment on an open one, hold the figures of TRE-B24 and no text of a run
- TRE-AC25 (TRE-B16, TRE-B34, TRE-B13): At `use` a `kept` tryout's runs are `in_use` and counted in no comparison, and `drop`, a merged registration, a revert and a `loop_tryout: off` line each end the use with their reason, while at `offer` no later run reads the change
