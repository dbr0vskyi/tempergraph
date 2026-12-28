# Improvement data requirements

## Purpose

What the self-improvement loop ([SIL](self-improvement.spec.md), [PRP](improvement-proposals.spec.md), [FBK](feedback-and-judge-reliability.spec.md), [LSN](workflow-lessons.spec.md)) needs to read, stated as requirements on the run data store that the observability design owns: the per-repository state under `.tempergraph/` and the cross-machine aggregate, which in this release is the directory sink of [CST](central-run-stats.spec.md). This spec designs no store of its own ([ADR `improvement-data-is-a-requirement-on-the-run-store`](../adr/improvement-data-is-a-requirement-on-the-run-store.adr.md)): it lists the records and fields the loop reads, which may leave the machine and which may not, the events the loop emits, the parameters whose values must carry provenance, and the figures that measure the loop itself. The requirements add to what [OBS](observability-and-cost.spec.md) records; where it names a field differently, its name wins. Pseudonymous machine ids and keyed request digests are the smallest identity that makes cross-machine pattern counting work without sending text. The analysis behind it is [research `self-improvement-gap-analysis`](../research/self-improvement-gap-analysis.rsrch.md) F2. The loop, its reports and the monitor depend on it.

## Depends on

- `caller-provenance.spec.md`: caller provenance
- `central-run-stats.spec.md`: identity and privacy (CST-B11)
- `feedback-and-judge-reliability.spec.md`: label record (FBK-B8)
- `filed-finding-recurrence.spec.md`: the fix record, the findings filed, the runs since a fix and the sightings after it (FFR-B1, FFR-B7, FFR-B11, FFR-B12)
- `improvement-proposals.spec.md`: clusters and the ranked backlog (PRP-B12)
- `lifecycle-hooks.spec.md`: lifecycle hooks
- `local-observability-store.spec.md`: the files of a run folder (LOS-B8)
- `loop-limits.spec.md`: LLIM-B1, LLIM-B7
- `loop-own-proposals.spec.md`: the record of a run with no proposal (LOP-B6)
- `loop-summary-and-review-retries.spec.md`: the loop's summary, one for each pass (SIL-B22)
- `overview.spec.md`: observability never changes a run (OVR-B4); secrets scrubbed (OVR-B11)
- `reruns-and-feedback.spec.md`: reruns, rewinds and feedback
- `run-events.spec.md`: in-process observers (EVT-B23)
- `run-settings-and-overrides.spec.md`: run settings and overrides
- `security.spec.md`: the publish boundary is a file boundary (SEC-B9)
- `self-improvement.spec.md`: self-improvement loop
- `supervision-cost.spec.md`: supervision cost
- `supervision-metrics.spec.md`: supervision metrics

## Behaviours

### IMD-B5 Join keys

WHEN a record the loop reads is written THE engine SHALL give it `run_id` (`<thread>#<segment>`), `thread`, `workflow`, `workflow_version`, `machine` (the stable pseudonymous machine id, not a host name) and `repo` (the first 16 hex of the SHA-256 of the normalized origin URL, null without an origin, locally; keyed with the sink key in a sink row), so records join across runs, machines and repositories.

- GIVEN a ledger `run_segment` row and a `label` row of one segment WHEN joined THEN they share `run_id`, `machine` and `repo`

### IMD-B6 Digests of what the model saw

WHEN an `agent_run` is recorded THE engine SHALL carry the digests of its rendered template, its lessons block and, for a judge, its brief, stance and criteria set, so a version comparison splits by what the model saw.

- GIVEN a judge's `agent_run` WHEN read THEN it carries brief, stance and criteria digests

### IMD-B7 Gate records keep the criteria

WHEN a `gate` record is kept THE engine SHALL keep the per-criterion list (id, status, `defect_in`, `no_change`), confidence with its source and the judge binding ([FBK-B8](feedback-and-judge-reliability.spec.md)), for reliability, the quality lens and gate escapes.

- GIVEN a judged gate WHEN its records are read THEN each criterion's id and status is there

### IMD-B8 Loop records have their own kinds

WHEN labels, clusters, proposals and trials are stored THE engine SHALL store each as its own record kind with `schema_version`, since they outlive the run that produced them.

- GIVEN a proposal WHEN stored THEN it is a record of kind `proposal` with `schema_version`

### IMD-B9 Issue and pull-request state

WHEN a loop-filed issue or a proposal's pull request changes state THE store SHALL keep its state `filed`, `commented`, `fixed` (closed by a merged change), `noise` (closed as not planned) or `stale` (open 60 days) with timestamps, for the loop's own metrics.

- GIVEN an issue closed as not planned WHEN read THEN its state is `noise`

### IMD-B10 Evidence stays on its machine

WHEN records cross a machine boundary THE engine SHALL keep the local evidence file (request, outputs, feedback text) on the machine that made it and send only what IMD-B20 allows (OVR-B11, [SEC-B9](security.spec.md)).

- GIVEN a run on machine A WHEN its records are synced THEN no evidence file leaves A

### IMD-B11 Window queries in one call

WHEN the loop asks the aggregate a window query THE aggregate SHALL answer in one call the counts of runs, distinct request digests and machines per cluster in the window, the repeat cost per cluster, and the labels per gate binding.

- GIVEN a 30-day window WHEN the loop queries THEN one call returns runs, requests and machines per cluster

### IMD-B12 Local fallback

WHEN no aggregate is configured or it cannot be reached THE engine SHALL answer every query from the local records with `scope: local` in its result, never blocking a run, and otherwise answer with `scope: aggregate`.

- GIVEN an unreachable aggregate WHEN queried THEN the result says `scope: local`

### IMD-B13 Append-only

WHEN a loop record is corrected THE engine SHALL append a new record that names the one it replaces, so trials and grades are reproducible from history.

- GIVEN a corrected label WHEN read THEN both records exist and the newer names the older

### IMD-B14 Retention

WHEN the loop's records are kept THE engine SHALL keep metadata records at least 400 days and evidence files 90 days by default (operator-configurable), a deleted evidence file leaving its records readable.

- GIVEN an evidence file pruned after 90 days WHEN its records are read THEN they still read

### IMD-B15 Loop events reach observers

WHEN the loop emits events THE store SHALL put them on the engine's event surface, lifecycle hooks ([HOK](lifecycle-hooks.spec.md)) and the observer interface ([EVT-B23](run-events.spec.md)).

- GIVEN a registered observer WHEN an issue is filed THEN it gets `issue_filed`

### IMD-B16 Keyed request digests

WHEN a request digest is made THE engine SHALL key the hash with a per-installation key (the sink key, [CST-B11](central-run-stats.spec.md)), so equal requests match across one team's machines and cannot be looked up from outside, and count distinct requests per key, warning `mixed_digest_keys` when one aggregate holds two keys.

- GIVEN two installations with different keys in one aggregate WHEN reported THEN distinct-request counts are per key with `mixed_digest_keys`

### IMD-B17 Settings on every record

WHEN a run line, `agent_run`, ledger or finding record is written THE engine SHALL carry `settings_digest` and `overridden_keys`, and a rerun's records `rerun_of` ([RST](run-settings-and-overrides.spec.md), [RRN](reruns-and-feedback.spec.md)), so lenses compare runs with like settings, do not file an operator's override as a workflow fault, and join a rerun to its source.

- GIVEN a run with an operator override WHEN its finding is recorded THEN it carries `overridden_keys`

### IMD-B18 Grants counted

WHEN a tool grant or allowed command takes effect THE engine SHALL write a `grant` run-log record and an entry of the ledger row's `grants[]` (names, classes, `via`, used or not, outcome after, never the session's text), and the aggregate SHALL count grants per workflow, unit and capability across runs and machines ([SIL](self-improvement.spec.md), [RST](run-settings-and-overrides.spec.md)).

- GIVEN a grant used in three runs WHEN aggregated THEN its workflow, unit and capability counts 3

### IMD-B19 Supervision on every intervention

WHEN an intervention is recorded THE engine SHALL carry its caller ([PRV](caller-provenance.spec.md)), put `supervision{}` on the ledger row ([SUP](supervision-metrics.spec.md)) and, once closed, a `supervision` line with the supervising sessions' cost ([SCO](supervision-cost.spec.md)), and the aggregate SHALL count touches by class, decider and pause cause per workflow and unit across runs and machines.

- GIVEN an agent rescue WHEN aggregated THEN it counts under its class and decider

### IMD-B20 What may leave the machine

WHEN records reach the aggregate THE engine SHALL let cross, of run lines, `agent_run` and `gate`, only names, enums, counts, costs, durations, digests, criterion ids and statuses (no evidence text, tool inputs or paths outside the package); of caller blocks and supervision records only kinds, deciders, relay values, touch counts, levels, token counts, costs and hashed host sessions (no host session id in the clear, prompt text or command); of findings and clusters only cause codes, counts and sides (no rationale text); of labels every field but the typed reason; of proposals ids, classes, side, state, the rule sentence and the patch digest (never the patch); of trials pairs as values and outcomes, metrics, spend and decision (no case request); and parameters whole; and SHALL read a record without `machine` or `repo` locally only, counted under `unkeyed`; labels do not cross to a sink in this release.

- GIVEN a record without `repo` WHEN aggregated THEN it is excluded and counted under `unkeyed`

### IMD-B2 Evidence stays home

WHEN records of a run on machine A reach the aggregate THE engine SHALL keep the canary string planted in its request out of every aggregated record.

- GIVEN a planted canary WHEN synced THEN no aggregated record holds it

### IMD-B1 Pattern across machines

WHEN the pattern rule runs on an outcome gap seen once each on three machines with three distinct request digests in 30 days THE engine SHALL count three runs, three requests and three machines and file with the aggregate reachable, and count one with `scope: local` when it is not.

- GIVEN the aggregate unreachable WHEN the rule runs THEN it counts one and records `scope: local`

### IMD-B21 Loop events

WHEN the loop records findings, files or comments on an issue THE engine SHALL emit `finding_recorded` (run, causes, sides, with the labels and binding shifts the exit added), `issue_filed` and `issue_commented` (cluster, issue URL, side), ids and enums only; `label_recorded`, `proposal_state`, `trial_progress` and `binding_shift` are read from their records until a release adds them.

- GIVEN an exit that adds two labels WHEN `finding_recorded` is read THEN it carries both

### IMD-B22 Loop metrics

WHEN `report --loop` runs THE engine SHALL print per workflow and for the engine side over the window, read-only, the funnel (findings, clusters, issues filed, proposals and how many the loop made, trials, `shown_better`, opened, merged, held after release), issue precision (IMD-B3), the effect of fixes (IMD-B25) and time to fix (IMD-B26), printing a figure that needs code-host state (held after release, estimated saving) as not derived with that reason, never as zero.

- GIVEN no code-host state read WHEN `report --loop` runs THEN held after release and estimated saving print as not derived with their reason
- GIVEN a window with two proposals of which the loop made one WHEN `report --loop` runs THEN the funnel holds `proposals 2 (1 by the loop)`

### IMD-B33 The report counts why the loop proposed nothing

WHEN `report --loop` runs THE engine SHALL print per workflow, over the window, how many records of the loop's proposal step ([LOP-B6](loop-own-proposals.spec.md)) hold each reason, in its text and as `proposal_skips` in its `--json`.

- GIVEN a window with two such records of `nothing_new`, one of `level` and a judges' `loop_skipped` of `daily_cap` WHEN `report --loop` runs THEN it counts `nothing_new` 2 and `level` 1 and no `daily_cap`
- GIVEN no such record in the window WHEN `report --loop --json` runs THEN the workflow's entry holds an empty `proposal_skips`

### IMD-B34 The report shows the volume of the loop's proposals

WHEN `report --loop` runs THE engine SHALL print per workflow, over the window, how many causes were seen, how many proposals were drafted, how many were refused for each reason word, how many were opened, merged and closed without a merge, and what the loop's children, proposals and trials cost, in total and for each run, in its text and as `proposal_volume` in its `--json`; with the skips of IMD-B33 it shows how much the loop proposes, so that a person can change its approach where it is too much.

- GIVEN a window with proposals refused `judge_not_met`, one merged and one closed without a merge WHEN `report --loop --json` runs THEN `proposal_volume` counts each and its cost per run is the total over the runs the loop handled
- GIVEN no proposal in the window WHEN it runs THEN every count is 0 and the cost per run is null when no run was handled

### IMD-B3 Loop precision is computed

WHEN `report --loop` runs and a workflow has a finding filed inside the window that has a fix recorded THE engine SHALL show that workflow's issue precision as the findings filed inside the window that have a fix recorded over the findings filed inside it, rounded to three places, and name both counts, a finding filed being a fingerprint with an `issue_filed` row inside the window ([FFR-B1, FFR-B7](filed-finding-recurrence.spec.md)).

- GIVEN 10 findings filed inside the window, 6 of them with a fix recorded WHEN `report --loop --json` runs THEN `issue_precision` holds `value` 0.6, `with_fix` 6 and `filed` 10
- GIVEN a fingerprint with two `issue_filed` rows inside the window WHEN reported THEN it counts once
- GIVEN a fingerprint filed before the window and a fix recorded for it inside the window WHEN reported THEN it is in neither count

### IMD-B25 The effect of fixes is the share not seen again

WHEN `report --loop` runs THE engine SHALL show per workflow the effect of fixes as the share, among the fixes of the findings filed inside the window with at least `effect.window_runs` (10, IMD-B23) runs since ([FFR-B11](filed-finding-recurrence.spec.md)), that have no sighting after the fix ([FFR-B12](filed-finding-recurrence.spec.md)) in their first `effect.window_runs` runs since, in the order they finished, naming the fixes counted, those not seen again and those waiting for runs.

- GIVEN 4 fixes that each have 10 runs since, the parameter at 10 and a sighting of one fingerprint in the third run after its fix WHEN `report --loop --json` runs THEN `fix_effect` holds `value` 0.75, `fixes` 4, `not_seen_again` 3 and `waiting` 0
- GIVEN a fix whose fingerprint has its first sighting after the fix in the 11th run since it WHEN reported THEN the fix counts as not seen again
- GIVEN a fix with 9 runs since WHEN reported THEN it is in neither count and is counted as waiting

### IMD-B26 Time to fix is the median days from the filing to the fix

WHEN `report --loop` runs THE engine SHALL show per workflow time to fix as the median, in days to one decimal place, of the time from the first filing of each finding filed inside the window to the time its fix was recorded, over the fixes recorded at or after that filing, the mean of the two middle values when their number is even, and name the number of fixes it is over.

- GIVEN three findings whose fixes were recorded 2, 4 and 9 days after their first filing WHEN `report --loop --json` runs THEN `time_to_fix_days` holds `value` 4.0 and `fixes` 3
- GIVEN two fixes recorded 2 and 3 days after their first filing WHEN reported THEN time to fix is 2.5 over 2 fixes
- GIVEN a fix recorded before the first filing of its finding WHEN reported THEN it is not among the fixes counted

### IMD-B27 A figure with nothing to state says not enough runs

WHEN issue precision has no finding filed, time to fix has no fix, or the effect of fixes has no fix with `effect.window_runs` runs since THE engine SHALL print `not enough runs` and the counts it has in place of the figure, give its `value` null and its `not_derived` `not enough runs` in JSON, and never print the figure as zero.

- GIVEN three fixes with 4, 6 and 9 runs since and the parameter at 10 WHEN `report --loop --json` runs THEN `fix_effect` holds `value` null, `not_derived` `not enough runs`, `fixes` 0 and `waiting` 3
- GIVEN findings filed and no fix recorded WHEN reported THEN time to fix prints `not enough runs` over 0 fixes
- GIVEN no finding filed inside the window WHEN reported THEN issue precision prints `not enough runs` over 0 findings

### IMD-B31 Findings filed and none fixed say no fix recorded yet

WHEN `report --loop` runs and a workflow has findings filed inside the window and none of them has a fix recorded THE engine SHALL print its issue precision as `no fix recorded yet` with the number filed, in place of a percentage, and in JSON give `issue_precision` `value` null, `with_fix` 0, `filed` that number and `not_derived` `no fix recorded yet`.

- GIVEN 2 findings filed inside the window and no fix recorded WHEN `report --loop` runs THEN its precision line reads `precision: no fix recorded yet (2 filed)` with no percentage, and `--json` holds `value` null, `with_fix` 0, `filed` 2 and `not_derived` `no fix recorded yet`
- GIVEN the same findings and a fix recorded for one of them WHEN `report --loop` runs THEN its precision line reads `precision: 50% (1 with a fix of 2 filed)` as IMD-B3 gives
- GIVEN a finding filed before the window with a fix recorded and one finding filed inside the window with none WHEN `report --loop` runs THEN its precision line reads `precision: no fix recorded yet (1 filed)`

### IMD-B28 Loop spend, saving, label coverage and parameters

WHEN `report --loop` runs THE engine SHALL also print per workflow loop spend by the kinds of [LLIM-B7](loop-limits.spec.md), reported and estimated apart, a trial's total shown as estimated, capped or not, estimated saving (repeat cost per run before and after the merge times runs since, with its run counts, never one headline figure), label coverage (share of gates whose binding is `reliable`, `unmeasured` or `unreliable`) and the thresholds that decide a figure with their provenance.

- GIVEN a trial whose spend is one total of 4.0 WHEN `report --loop --json` runs THEN `loop_spend` shows 4.0 under `trials` as estimated and none as reported
- GIVEN two judged gates graded `reliable` and `unmeasured` WHEN `report --loop --json` runs THEN `label_coverage` is 0.5 for each of the two grades and 0.0 for `unreliable`

### IMD-B29 The report's JSON keeps its figure members

WHEN `report --loop --json` prints a workflow THE engine SHALL give its entry the members `issue_precision`, `time_to_fix_days`, `held_after_release`, `estimated_saving` and `fix_effect`, each with `value` and `not_derived` (null while the figure has a value), under the document's `schema_version` 1.

- GIVEN a fixture state root with one filed finding that has no fix WHEN `report --loop --json` runs THEN the document holds `schema_version` 1 and the workflow's entry holds the five members, each with `value` and `not_derived`
- GIVEN issue precision with the value 0.6 WHEN `report --loop --json` runs THEN its `not_derived` is null

### IMD-B30 The report asks no code host and prints no text of a run

WHEN `report --loop` runs THE engine SHALL make no request to a code host and print only ids, enums, cause codes, numbers, times and names, never a text of a run.

- GIVEN a fixture state root and a code host that raises on any call WHEN `report --loop` runs, with and without `--json`, THEN it prints the figures and the host received no call
- GIVEN a run whose request, feedback and notes each hold a canary word WHEN `report --loop` runs, with and without `--json`, THEN no canary is in any line of either output

### IMD-B32 The report opens each record file of a thread once

WHEN `report --loop` runs THE engine SHALL open the `findings.json`, the `run.jsonl` and the `loop.jsonl` of each thread of the state root ([LOS-B8](local-observability-store.spec.md)) at most once, whatever the number of workflows, clusters and fixes it reports and whatever the window.

- GIVEN a state root of several workflows, each with several threads that belong to more than one cluster, and fixes recorded WHEN `report --loop` runs THEN no `findings.json`, `run.jsonl` or `loop.jsonl` under it is opened twice
- GIVEN the same state root WHEN `report --loop 30d` and `report --loop all` each run THEN each run opens every one of those files at most once

### IMD-B23 Parameters with provenance

WHEN the loop uses a threshold THE engine SHALL read it from a named parameter record with `name` (such as `pattern_rule.min_distinct_requests`), `value`, `provenance` (`default_no_data`, `fitted`, `owner_decision`), `fitted_on` (`{window, n, query digest}` when fitted), `set_at` and `set_by`, print a parameter's provenance beside any figure it decides, and never change its own parameters, a change being a configuration change reviewed like any other.

- GIVEN a loop run WHEN its parameters are read after THEN none has changed

### IMD-B4 Provenance printed

WHEN a report row decided by `trial.guard.run_cost_pct = 15` with provenance `default_no_data` is printed THE engine SHALL show the parameter and its provenance on the row.

- GIVEN that parameter WHEN the row prints THEN it shows `trial.guard.run_cost_pct` and `default_no_data`

### IMD-B24 Store failures

WHEN a store write fails THE engine SHALL leave the run and its exit code unchanged (OVR-B4), the loop reading what exists.

- GIVEN a failing store write WHEN the run ends THEN its exit code is unchanged

### IMD-B35 The backlog opens each record file of a thread once

WHEN `improve backlog` runs THE engine SHALL open the `findings.json`, the `run.jsonl` and the `loop.jsonl` of each thread it reads at most once, whatever the number of clusters it lists ([PRP-B12](improvement-proposals.spec.md)).

- GIVEN a state root of several workflows with several threads each, whose findings fall into several clusters WHEN `improve backlog` runs THEN no `findings.json`, `run.jsonl` or `loop.jsonl` under it is opened twice
- GIVEN the same state root WHEN `improve backlog <workflow>` runs THEN it opens the files of that workflow's threads only, each at most once

### IMD-B36 A pass of the loop opens each record file of a thread once

WHEN the loop runs one pass, the run of a loop child that ends in one `loop_summary` record ([SIL-B22](loop-summary-and-review-retries.spec.md)), THE engine SHALL open the `findings.json`, the `run.jsonl` and the `loop.jsonl` of each thread at most once in the pass, whatever the number of its steps that ask for clusters, except where IMD-B38 asks for them again.

- GIVEN a pass whose proposing step weighs three proposals and whose filing step opens two issues WHEN the pass runs THEN no thread's `findings.json`, `run.jsonl` or `loop.jsonl` is opened twice in it
- GIVEN two passes WHEN each runs THEN each opens a thread's files at most once, and a file the first pass opened may be opened again by the second

### IMD-B37 A pass computes a workflow's clusters once

WHEN the steps of one pass ask for the clusters of the same workflow more than once THE engine SHALL compute them once and give each ask that result, except where IMD-B38 asks for them again.

- GIVEN a pass in which the proposing step asks three times and the filing step twice for the clusters of workflow `w` WHEN the pass runs THEN the clusters of `w` are computed once
- GIVEN a pass that asks for the clusters of workflows `w` and `x` WHEN it runs THEN the clusters of each are computed once

### IMD-B38 A kept list answers only an ask without a time, and a pass asks again for what it has written

WHEN the clusters of a workflow are asked for with a time THE engine SHALL compute them for that time and not answer from a list kept for a pass or a preview; WHEN a pass and a preview both keep clusters THE engine SHALL compute a workflow's clusters once for the two; AND WHEN a step of a pass has taken findings of other runs into the pass or has run a trial, whose child runs write findings, THE engine SHALL compute the clusters again for the asks that follow.

- GIVEN a kept list of a workflow's clusters WHEN the clusters are asked for with a time THEN they are computed for that time and the kept list is not used
- GIVEN a preview that keeps clusters and a holder made inside it WHEN the holder asks for a workflow's clusters twice THEN they are computed once
- GIVEN a pass that proposes for one cause and, while it does, a run that ended hands the pass its findings WHEN the pass asks for the next cause THEN the clusters it asks for hold those findings and the pass proposes for their cause

### IMD-B39 A parameter record says its kind and why

WHEN the engine holds a parameter THE engine SHALL give its record a `kind`, `cap` (a bound on money or count) or `threshold` (what decides whether something counts as evidence, or a size bound), and a `why` of one sentence, and refuse a record that lacks either.

- GIVEN a record built with a `kind` and no `why` WHEN it is built THEN it is refused

### IMD-B40 A cap record holds no value of its own

WHEN a parameter's `kind` is `cap` THE engine SHALL hold its record with no `value` and no `provenance` (the value is the run setting of [LLIM-B1](loop-limits.spec.md)) and refuse a cap record that holds either.

- GIVEN every record of `kind` `cap` WHEN read THEN none holds a `value` or a `provenance`

## Acceptance criteria

- IMD-AC1 (IMD-B20, IMD-B2, IMD-B10): Every record kind that crosses passes the canary test over the sink, the fleet copy, the outbox and label rows: no planted request, output or feedback text crosses to the aggregate
- IMD-AC2 (IMD-B12, IMD-B1, IMD-B11): Every loop query returns `scope: local` or `scope: aggregate`, and IMD-B1 holds in both
- IMD-AC3 (IMD-B23): Every threshold named in SIL, ISS, PRP, FBK and LSN exists as a parameter record with a provenance
- IMD-AC4 (IMD-B22, IMD-B3, IMD-B4, IMD-B28): `report --loop` reproduces a hand-computed fixture of every figure
- IMD-AC5 (IMD-B5, IMD-B6, IMD-B7, IMD-B8, IMD-B9, IMD-B13, IMD-B14, IMD-B15, IMD-B16, IMD-B17, IMD-B18, IMD-B19, IMD-B21, IMD-B24): A fixture run's records carry the join keys, digests, settings, grants and callers, loop records are append-only with their own kinds, and a failed store write leaves the exit code unchanged
- IMD-AC6 (IMD-B3, IMD-B25, IMD-B26, IMD-B29): `report --loop` on fixture findings, fix records and runs reproduces a hand-computed issue precision, effect of fixes and median days to fix, counts a fingerprint filed twice once, reads only the first `effect.window_runs` runs since a fix, leaves out a fix recorded before its finding's first filing, prints `effect.window_runs` with its provenance, and keeps `schema_version` 1 and each member of IMD-B29 with `value` and `not_derived`
- IMD-AC7 (IMD-B27): `report --loop` on fixtures with no finding filed (issue precision), with findings filed and no fix (time to fix), and with fixes that have fewer than `effect.window_runs` runs since (effect of fixes) prints `not enough runs` and the counts it has for that figure, in text and with a null `value` and `not_derived` `not enough runs` in JSON; issue precision with findings filed and no fix is IMD-B31 and IMD-AC9
- IMD-AC8 (IMD-B30): `report --loop` on a fixture state root, with a code host that raises on any call and a canary planted in a run's request, feedback and notes, makes no call to the host and prints no canary, in text and in JSON
- IMD-AC9 (IMD-B31, IMD-B3): `report --loop` on a fixture of findings filed inside the window and no fix recorded prints `precision: no fix recorded yet` with the number filed and no percentage, and with `--json` holds `issue_precision` with `value` null, `with_fix` 0, `filed` that number and `not_derived` `no fix recorded yet`; on a fixture with no finding filed it prints `not enough runs (0 filed)`; and on a fixture of two findings filed with a fix recorded for one it prints 50% with both counts
- IMD-AC10 (IMD-B32): `report --loop` on a fixture state root of several workflows with several threads each, clusters whose threads overlap and fixes recorded, counted by wrapping the open and read calls of the paths under the state root, opens each `findings.json`, `run.jsonl` and `loop.jsonl` at most once in one run, with and without a window, and prints the text and the JSON of a golden file built by hand or by the fixture, not by the report
- IMD-AC12 (IMD-B34): Over a fixture state root with proposals refused, merged and closed without a merge, `report --loop` shows each count, their cost and the cost per run, and an empty window shows zeros
- IMD-AC11 (IMD-B22, IMD-B33): Over a fixture state root, `report --loop` shows the proposals and how many of them the loop made, and counts each reason of the proposal step's records inside the window, in text and in `--json`, counting no judges' record and no record before the window
- IMD-AC13 (IMD-B35): `improve backlog` on a fixture state root of several workflows with several threads each and clusters whose threads overlap, counted by wrapping the open and read calls of the paths under the state root, opens each `findings.json`, `run.jsonl` and `loop.jsonl` at most once and lists the clusters of a golden file built by hand
- IMD-AC14 (IMD-B36, IMD-B37, IMD-B38): A fixture pass of the loop whose proposing and filing steps ask several times for the clusters of one workflow opens each thread's `findings.json`, `run.jsonl` and `loop.jsonl` at most once and computes that workflow's clusters once, counted by wrapping the open and read calls and the cluster computation, and a finding that arrives during the pass is proposed for (IMD-B38)
- IMD-AC15 (IMD-B39, IMD-B40): Every parameter record has a `kind` and a `why` of one sentence, a `cap` holds no `value` or `provenance`, a `threshold` holds both, and a record with no `kind`, no `why` or a cap that holds a value is refused

## Open questions

- Who reads pull-request and issue state for IMD-B9 on a team: each machine, or the aggregate's collector once? Until answered: the collector, to avoid N reads of the code host; release 1 reads none. Owner: owner, with the run-monitor design.
