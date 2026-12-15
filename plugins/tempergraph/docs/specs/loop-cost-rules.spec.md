# Loop cost rules

## Purpose

The cost lens of the self-improvement loop ([SIL-B10](self-improvement.spec.md)) as the loop child applies it after a run: on the lens's turn the child reads the ledger and the run logs of the workflow version with no model, applies the cost rules, records each rule's finding in the thread's findings and files it through the loop's own filing path. Three rules look at what goes well and costs a lot, where the other lenses see only faults: a unit whose first attempts take a large share of the runs' cost, a judge that passes nearly every verdict at a large share of its step's cost, and a check that fails on the first try in most visits. Workflow authors who read the loop's issues, its summary and `report --loop` depend on it.

## Depends on

- `self-improvement.spec.md`: the cost lens's turn and the hand-off ticket (SIL-B10, SIL-B1)
- `loop-report-fields.spec.md`: the types a figure's name, arm and value pass (LRF-B1, LRF-B3, LRF-B4)
- `loop-issues.spec.md`: one issue per cause, the "seen again" comment and the mute (ISS-B7, ISS-B13, ISS-B3)
- `loop-filing-state.spec.md`: a dry run and a hold (LFS-B2, LFS-B4, LFS-B6)
- `loop-held-findings.spec.md`: a finding that one run saw and no rule names is held (HLF-B1)

## Does not own

- The audit rule `cost-lens-rules` that renders the cost lens over the audit's window: `audit-rule-catalog.spec.md`
- The daily cap on new issues: `loop-issue-cap.spec.md`

## Behaviours

### LCR-B1 The cost lens's turn hands a ticket to the loop child

WHEN a final exit is the cost lens's turn ([SIL-B10](self-improvement.spec.md), every `cost.every_n_exits`-th final exit of a version) THE engine SHALL write the hand-off ticket of [SIL-B1](self-improvement.spec.md) naming the cost lens, even when no other lens fires and no session review is planned, and the loop child SHALL apply the cost rules with no model session and write one `loop_lens` record with the lens `cost`, the runs read and the number of findings of each rule.

- GIVEN nine clean final exits of a version WHEN the tenth exits THEN its ticket names the cost lens and its loop log holds one `loop_lens` record for the cost lens
- GIVEN the third clean final exit of a version and no other lens or review WHEN it exits THEN no ticket is written

### LCR-B2 A unit whose first attempts take a large share of the runs' cost

WHEN the cost rules read the last `cost.recent_runs` (20) final runs of a version THE loop SHALL report each unit's first-attempt share, the cost of its sessions of kind `step` over the cost of every session of those runs, and make a `first_attempt_share` finding for each unit whose share is above `cost.first_attempt_share` (0.3), which files when the unit's first attempts cost at least `cost.first_attempt_min_usd` (1 USD) per run.

- GIVEN ten runs in which one unit's first attempts take 90 percent of the cost at 2 USD a run WHEN the rules run THEN that unit has a `first_attempt_share` finding that files, with the share, the runs and the cost per run
- GIVEN ten runs whose four sessions cost the same WHEN the rules run THEN every unit's share is reported and no unit has the finding
- GIVEN the same large share at 0.5 USD a run WHEN the rules run THEN the finding is recorded and does not file

### LCR-B3 A judge that passes nearly always at a large share of its step's cost

WHEN a unit's judge has given at least `cost.min_verdicts` (10) verdicts in the last `cost.recent_runs` runs of a version, the gate passed on at least `cost.quiet_judge_pass_rate` (0.9) of them, and its judge sessions cost more than `cost.quiet_judge_share` (0.25) of the cost of the unit's step sessions THE loop SHALL make a `quiet_judge` finding that names the unit and gives the verdicts, the pass rate, the judge's cost and its share, files when the judge's cost over the month reaches `cost.min_monthly_usd`, and whose remedy says that the judge may be right to pass and asks for a measurement and not a removal.

- GIVEN ten verdicts that all passed and a judge that costs ten times its step WHEN the rules run THEN the unit has a `quiet_judge` finding with the rate 1.0 and the judge's cost
- GIVEN ten verdicts that all passed and a judge at a tenth of its step's cost WHEN the rules run THEN no `quiet_judge` finding is made
- GIVEN a judge whose first verdict in each of ten runs blocked WHEN the rules run THEN its unit has no `quiet_judge` finding

### LCR-B4 A check that fails on the first try in most visits

WHEN a unit's check ran in at least `cost.min_visits` (10) visits of the last `cost.recent_runs` runs of a version and its first check of the visit failed in at least `cost.first_try_fail_share` (0.5) of them THE loop SHALL make a `first_try_check_fail` finding on that unit, with the visits and the share, that files whatever its retries cost.

- GIVEN ten visits whose first check failed and whose retries cost 0.1 USD in all WHEN the rules run THEN the unit has a `first_try_check_fail` finding that files
- GIVEN nine such visits WHEN the rules run THEN no finding is made

### LCR-B5 A cost finding names its rule, unit and figures

WHEN the cost rules make a finding THE loop SHALL record it in the thread's findings with the lens `cost`, the cause `cost_<rule>` (`cost_recurring_blocker:<criterion id>` for a recurring blocker), the unit, the class `fault` and the side `workflow` (an unpriced gate the class `designed`), the cause's fixed remedy (kept on the finding; the issue's remedy line follows [LRR-B1](loop-remedy-rules.spec.md)) and its figures as names and numbers only, and its issue body SHALL list those figures, each name a word of the closed list of the figures and each arm an id that [LRF-B3](loop-report-fields.spec.md) admits, each value a number.

- GIVEN a `first_attempt_share` finding on unit `a` WHEN it is recorded THEN the thread's findings hold `cost_first_attempt_share` on `a` with its share and cost per run, and no text of the run
- GIVEN a figure whose name no closed list holds, or an arm no declaration or record names WHEN the issue body is built THEN the figure is in no line of the report

### LCR-B6 A cost finding files through the loop's filing path

WHEN a finding of the cost rules is decided THE loop SHALL file it when its rule says it files and record it with the reason `below_floor` when it does not, with no judge, and send it through the same path as every other finding: one issue per cause and a "seen again" comment on the open issue ([ISS-B7, ISS-B13](loop-issues.spec.md)), the daily issue cap, the dry run and the hold ([LFS-B2](loop-filing-state.spec.md)) and the mute of a closed issue ([ISS-B3](loop-issues.spec.md)).

- GIVEN a finding that files and a code host with no issue of its cause WHEN the loop child ends THEN one issue is opened, and at the lens's next turn the open issue gets a comment and no second issue is opened
- GIVEN a dry run or the autonomy `record` WHEN the loop child ends THEN the code host holds no new issue and no comment
- GIVEN a cost finding whose figures the report does not show WHEN the loop child ends THEN it is held `one_run` ([HLF-B1](loop-held-findings.spec.md)) and no issue or comment is made

### LCR-B7 The summary and the loop report list the rules' findings

WHEN a loop child applied the cost rules THE loop SHALL list in its `loop_summary` record, under `rules`, each finding the rules made with its rule, its unit and what the filing did, and `report --loop` SHALL list each rule's finding of the window per workflow with its unit, its figures and whether it files.

- GIVEN a loop child that filed a `first_attempt_share` finding on `a` WHEN its summary is read THEN `rules` holds the rule, `a` and `filed`, and `report --loop` lists the rule with its figures

## Acceptance criteria

- LCR-AC1 (LCR-B1, LCR-B5, LCR-B6): Against a fake code host, the tenth of ten fixture runs of one version writes a ticket naming the cost lens and its loop child writes one `loop_lens` record for it, records a `cost_first_attempt_share` finding with its figures and opens one issue whose body lists them; a second ticket of the lens comments on that issue and opens none; the third exit writes no ticket; and a dry run and the autonomy `record` leave the host with no issue and no comment
- LCR-AC2 (LCR-B2): Ten fixture runs whose first unit's step costs 2 USD give that unit a `first_attempt_share` finding that files, ten whose sessions cost the same give none, and ten at 0.5 USD give one that does not file; every unit's share is reported
- LCR-AC3 (LCR-B3): Ten fixture runs whose judges pass every verdict at ten times their step's cost give a `quiet_judge` finding with the verdicts, the rate and the cost, whose remedy says the judge may be right to pass and asks for a measurement; a judge at a tenth of its step's cost, or one that blocks half its verdicts, gives none
- LCR-AC4 (LCR-B4): Ten fixture runs whose check fails at the first attempt of every visit give a `first_try_check_fail` finding that files although the retries cost 0.1 USD in all, and nine give none
- LCR-AC5 (LCR-B2, LCR-B3, LCR-B4): Every threshold of the three rules is a parameter with provenance `default_no_data` and is printed with the lens's result
- LCR-AC6 (LCR-B7): The loop summary of the child of LCR-AC1 lists the filed finding under `rules`, and `report --loop` and its JSON list the rule with its unit and figures
- LCR-AC7 (LCR-B5): A fixture cost finding whose figures hold a name no closed list holds and an arm no declaration names has an issue body that lists the figures of admitted names and arms and holds neither of the others
