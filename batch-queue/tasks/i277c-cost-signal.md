The loop records a finding when a unit's cost or time in a run stands out against runs of the same route, or when one retry or trip back alone costs more than a set amount; `facts` shows each unit beside its usual figure, and a report compares the routes with each other (issue: #277)

Owner decisions of 2026-12-01 (recorded on #277): a run is compared with runs of the same route; separately, the routes are compared with each other as a window figure, never as a finding of one run; both money and time; one retry or trip back over 2 USD or 30 minutes is a finding, and a unit over 3 times its usual figure on the same route is a finding; the share rule is not built; the minimum sample is 5; the findings feed the backlog rank of `i280` and file nothing while the filing hold stands. No decision is open.

A slice of the self-improvement track #277 (measures 2 and 3: cost and run time). Engine only (`plugins/tempergraph`); the engine names no workflow (spec `engine-workflow-boundary`). Related: #280 (the backlog ranks on four measures, request `i280`), #278 (cause analysis), #99 (run closure record), #95 (share report).

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

The need: the loop notices where a run's cost or time stands out compared with runs of the same route and says which unit and which event account for it, and an operator can see how the routes compare with each other. Today neither exists: the loop knows the run's total and a 30-day rule set per version, and no finding of a run carries money or time.

## Measured, trunk at `b02c34c8`, 2026-12-01 (paths under `plugins/tempergraph`)

Where the figures are:

- Per session: an `agent_run` record of the run log holds `unit`, `session_kind` (`step`, `retry`, `judge`, …), `attempt`, `usage.reported_cost_usd`, `usage.estimated_cost_usd` and `duration_s` (OBS-B4). Per unit: the detail document's `units[]` holds `cost` (`reported`, `estimated`, `figure`, `completeness`), `duration_s` and `share` (`engine/src/tempergraph/observe/detail.py:405-420`, `:535-540`).
- The route a run took: one `route` record per pick of a route or switch unit, with `unit`, `arm`, `target`, `chosen_by`, and `zone` for a complexity switch (OBS-B8, CXR-B13; written at `run/nodes.py:2137-2144`). A trip back: a `gate` record with verdict `BACK`, then `unit_entered` with `visit` over 1 and `entered_from`.
- The stats `run` row (CST-B9, `observe/rows.py:161-243`) holds the run's cost, `wall_s`, `agent_s` and `repeats`, and no unit and no arm. `session` rows (per unit) are built for sinks; the home stats files of this machine hold 326 rows, all of kind `run`. Like-run history per unit is therefore read from the run logs of the state root, which the retention rule keeps at least 400 days (LOS-B16).

What the loop does with them today:

- `improve/causes.py:29-135`: 56 cause codes; none reads a cost or a duration. A cause is `{unit, cause, count}` built by `derive` (`:258-416`) from the records of one segment, written by `improve/record.py:262-300`. A new cause is one entry of `CAUSES` (class, side, remedy, optional `rate`) plus a branch in `derive`, a behaviour and a criterion in `friction-causes.spec.md` (FRC-B1 to FRC-B18; FRC-AC16 compares the marked causes with the catalog).
- `trip_back:<unit>` (FRC-B1) and `check_fail:<unit>` (FRC-B17) exist and carry a count of sessions, no money and no time.
- The cost lens (SIL-B21, `improve/lenses.py:128-200`): six rules per unit over 30 days of one version with at least 5 runs (`cost.window_days` 30, `cost.min_runs` 5, `cost.repeat_share` 0.3), due every 10th final exit (`cost.every_n_exits`, `lenses.py:91`). It sums a window; it compares no run with another. No record of it is in the loop logs or findings of the 44 runs read here.
- Stable mode's friction lens fires on "cost above the version's p90" (SIL-B10, `stable.cost_percentile` 0.9): the run's total only.
- `facts <thread>` prints the status row's `cost` block: one total (`cli/main.py:932-940`). `report 30d` prints cost per unit summed over all threads, first visits against repeats by cause (OBS-B15), and no per-run comparison. `report --switch` compares arms and marks a cell under 5 runs `too few to compare` (CXR-B13).
- The backlog (`improve/proposals.py:151-215`): a cluster is fault findings grouped by cause and unit; `score` is `repeat_cost_usd` (the unit's sessions after the first attempt, 30 days) plus the label term. Request `i280` adds time, touches and outcome. A cost finding per unit would become a cluster of that unit and take the unit's repeat cost as every other cluster of the unit does; nothing in `i280` reads a figure from a finding.
- Minimum-sample precedents: 5 runs (`cost.min_runs`, CXR-B13, audit history rules), 3 runs and 3 distinct requests (pattern rule, SIL-B3), 6 threads (`base_rate.min_threads`). Decision record `history-findings-need-a-minimum-sample` (status proposed): below the minimum no finding, listed as skipped with `n`.
- Spec room (cap 30,720 bytes): `self-improvement.spec.md` 30,648, `engine-cli.spec.md` 29,453, `friction-causes.spec.md` 26,121, `run-detail-document.spec.md` 21,453, `observability-and-cost.spec.md` 14,598.

The case that started this (run `i306a` of one workflow on this machine): total 24.15 USD, 1.12 times the median of the 44 finished runs (21.52 USD) and 1.06 times the median of the 34 runs that took the same switch arm (22.88 USD). Inside it one unit cost 10.78 USD in 3 sessions, of which one retry after a failed deterministic check cost 4.01 USD, and a trip back from the last gate cost 2.30 USD. Its findings document holds 39 lines of 12 causes; none carries money or time.

History read: 44 finished runs of one workflow, 2026-11-25 to 2026-11-30, 935.31 USD and 145.2 hours of session time. Grouped by the arm taken at the workflow's two lane-deciding picks: 1, 9 and 34 runs (medians 2.89, 10.36 and 22.88 USD; 10, 47 and 223 minutes).

Per unit, runs of the largest group (n = 34) and of the middle group (n = 9); cost in USD, time in minutes of session time:

| Unit (as recorded) | n=34: runs | cost median | cost p90 | time median | time p90 | share median | n=9: runs | cost median | cost p90 | time median | time p90 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `discovery` | 33 | 9.19 | 16.83 | 34.5 | 57.9 | 40% | 9 | 6.08 | 9.44 | 23.5 | 37.3 |
| `phase` | 34 | 4.27 | 7.06 | 21.8 | 53.7 | 21% | 0 | | | | |
| `read_gap` | 33 | 2.88 | 4.93 | 9.0 | 14.0 | 12% | 8 | 1.22 | 2.16 | 3.8 | 6.9 |
| `code` | 34 | 1.52 | 4.45 | 150.0 | 270.2 | 7% | 9 | 1.79 | 2.80 | 14.6 | 108.3 |
| `expand` | 34 | 1.31 | 2.31 | 3.9 | 6.5 | 6% | 0 | | | | |
| `plan` | 34 | 1.30 | 2.48 | 4.3 | 7.3 | 6% | 9 | 1.10 | 1.42 | 3.9 | 5.3 |
| `independent_review` | 22 | 0.98 | 2.57 | 2.9 | 8.9 | 6% | 4 | 0.86 | 2.35 | 2.9 | 7.2 |
| `triage` | 34 | 0.42 | 0.63 | 1.4 | 2.2 | 2% | 9 | 0.31 | 0.59 | 1.1 | 1.8 |
| `outcome` | 15 | 0.15 | 0.30 | 0.5 | 0.8 | 1% | 8 | 0.13 | 0.31 | 0.4 | 0.9 |

Candidate rules, replayed in time order (each run compared with the runs before it, at most the last 20 in which the unit ran). With a minimum of 5 earlier runs, 33 of the 44 runs can be compared by route and 39 against all runs.

Rule A, the unit's cost is over k times the unit's median and at least `floor` USD over it. "With event": a recorded retry or trip back in that unit covers at least half of the excess.

| Base | k | floor | Findings | Runs | With event |
|---|---|---|---|---|---|
| same route | 1.5 | 0 | 58 | 25 | 41 |
| same route | 1.5 | 1 | 38 | 18 | 27 |
| same route | 2 | 0 | 25 | 17 | 18 |
| same route | 2 | 1 | 22 | 15 | 16 |
| same route | 2 | 2 | 13 | 8 | 10 |
| same route | 3 | 1 | 7 | 5 | 7 |
| all runs | 2 | 1 | 21 | 14 | 17 |
| all runs | 3 | 1 | 5 | 4 | 5 |

With a minimum of 8 earlier runs in place of 5: 17 findings in 13 runs (same route, k 2, floor 1) and 5 in 4 (k 3).

Rule A on time (session time of the unit over k times its median and at least `floor` seconds over it; same route, minimum 5): k 2: 29 findings in 17 runs with no floor, 18 in 12 with 600 s; k 3: 7 in 6 with no floor, 5 in 5 with 600 s.

Rule B, the unit's share of the run's cost is over its median share plus d (minimum 5): same route d 0.10: 12 findings in 11 runs (6 with event); d 0.15: 3 in 3; d 0.25: 0. All runs d 0.10: 19 in 16; d 0.15: 5 in 5; d 0.25: 1.

Rule C, one event alone costs over x USD. The 44 runs hold 301 retry sessions (146.75 USD, median 0.18 USD, 40.3 hours) and 41 trips back (149.46 USD, median 2.30 USD, 35.9 hours).

| x | Retry findings | Runs | USD | Trip-back findings | Runs | USD | Runs with either |
|---|---|---|---|---|---|---|---|
| 1 | 27 | 17 | 87.89 | 34 | 21 | 144.19 | 30 |
| 2 | 22 | 16 | 81.23 | 25 | 18 | 131.79 | 27 |
| 3 | 15 | 12 | 62.89 | 18 | 14 | 115.56 | 22 |
| 4 | 8 | 7 | 37.61 | 14 | 12 | 101.91 | 17 |

A rule on the run's total (over k times the median of earlier runs): k 1.5: 6 runs by route, 5 against all; k 2: 2 and 2.

What the replay shows:

- The ratio rules do not see the case above. The unit that cost 10.78 USD stood at 1.17 times its median, because the median already holds the usual retry: 25 of the 27 retries over 1 USD are in that one unit, in 17 of 44 runs. Rule A at k 2 flags another unit of that run (2.03 USD against 0.98), Rule B flags nothing, and only Rule C names the 4.01 USD retry and the 2.30 USD trip back.
- A quiet rule here is Rule A at k 3 by route with a floor of 1 USD: 7 findings in 5 of 33 comparable runs, every one with a recorded event behind it. Those 5 runs are all among the 17 that Rule C flags at x 4.
- Rule C at any x is not quiet (17 to 30 of 44 runs) and every finding is real money with a named event; at x 2 its retry findings are all one unit (22 findings, 81.23 USD). As a finding per run it would be a `rate` cause in the sense of FRC-B16; as a window figure it is the cost lens's `retry_after_check` made per event.
- Rule B adds nothing Rule A lacks at these sizes.
- Time for money: the 301 retry sessions and 41 trips back hold 296.21 USD and 76.2 hours of session time, 15.4 minutes per USD (16.5 for retries, 14.4 for trips back). The time that goes with 2 USD is 31 minutes; the amount is set at 30 minutes (1,800 s) of session time.

## Acceptance criteria

1. When a run ends, a unit whose cost or whose session time is over the set ratio of the same unit's usual figure in runs of the same route, and over it by at least the set floor, gets one recorded finding that holds the unit, the measure (money or time), the figure, the usual figure, the ratio, the window and the sample size, in ids, enums and numbers only. With the defaults (ratio 3; floor 1 USD for money, 600 s for time) a fixture proves one finding for money and one for time.
2. The finding names the event that accounts for the excess when one is recorded (a retry with what sent it back, a trip back with the gate's unit, a visit after a pause) with that event's own figure; when none is recorded it says so.
3. One retry or one trip back that alone costs more than the set amount of money (default 2 USD) or of session time (default 1,800 s) gets a finding that names the unit, the event, its figure and its share of the run, whatever the unit's usual figure is. An event over both amounts gets one finding that holds both figures.
4. "Runs of the same route" is stated without a workflow's words: runs of the same workflow that took the same arms at the route and switch units, as their `route` records hold them. A run is never compared with runs of another route under criterion 1.
5. No finding of criterion 1 is made when the runs of the same route are fewer than the minimum sample (default 5): the run's record lists the comparison as skipped with `n` and the minimum. A unit with an unmeasured session is compared only on what was measured and marked so, never as zero (OBS-B10). Criterion 3 needs no sample.
6. The routes are compared with each other in a report over a window, and in no finding of a run: for each route of a workflow the report shows the number of runs, the usual cost and session time of a run and of each unit, and the retries and trips back over the amounts of criterion 3 with their sums; a route under the minimum sample is shown as `too few to compare`. `--json` holds the same fields. The report writes nothing.
7. `facts <thread>` shows for a finished or paused run one line per unit that ran: its cost and time, the usual figure on the run's route, the ratio and the sample size, with `too few to compare` under the minimum; `--json` holds the same fields. The thresholds are parameters with provenance (IMD-B23), printed beside the figures they decide (IMD-B4).
8. The findings reach the backlog: a cluster that holds one carries the money and the time of its findings as figures the rank of request `i280` can read. They file no issue and no comment while the filing hold stands (SIL-B6); they are in the findings document, the loop summary and `improve review show`.
9. An engine fixture workflow with made-up unit and arm names proves: a unit over the ratio with a retry behind it; a single costly trip back in a run whose unit ratio is under the threshold; a run whose route has too few runs (no finding, the skip listed); two routes whose usual figures differ, so a unit that is usual on one route is not flagged by the other's figure; the report of criterion 6 for those two routes. No model call in the test.
10. The behaviours are in a spec within its byte budget and name no workflow; each new test carries the id of the criterion it proves; the engine suite, `ruff check src tests` and `mypy` pass. The engine's version follows the repository's version rules; ids and version numbers are assigned at merge.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; no criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

## Proposed design (not binding)

Checked: specs `engine-workflow-boundary`, `friction-causes` (FRC-B1, FRC-B16, FRC-B17, FRC-B18), `self-improvement` (SIL-B6, SIL-B10, SIL-B12, SIL-B21, SIL-B46), `friction-filing-decisions` (FFD-B10), `observability-and-cost` (OBS-B4, OBS-B8, OBS-B10, OBS-B15), `run-detail-document` (RDD-B9), `central-run-stats` (CST-B9), `local-observability-store` (LOS-B16), `complexity-routing` (CXR-B13), `improvement-data` (IMD-B4, IMD-B12, IMD-B23), `improvement-proposals` (PRP-B12); decision records `the-engine-names-no-workflow` and `history-findings-need-a-minimum-sample` (proposed). Discovery may choose otherwise and says why.

- A new spec, for example `run-cost-signal.spec.md`: `self-improvement.spec.md` has 72 bytes left. FRC keeps its catalog line for the new codes.
- Two new causes, for example `unit_cost_outlier` and `costly_repeat:<retry|trip_back>`, built at a final exit from the thread's whole log and the logs of the same route's runs in the state root (`scope: local`, IMD-B12). The finding carries figures as numbers beside `count` (`measure`, `usd`, `usual_usd`, `seconds`, `usual_seconds`, `ratio`, `n`, `event`), as the answer causes carry `decisions` (FRC-B13).
- The route: a workflow declares nothing new. The comparison key is the set of `(unit, arm)` of the run's first pick at each route or switch unit whose pick differs between runs of the window. There is no fall-back to all runs: under the minimum the comparison is skipped (criterion 5).
- The window: the last 20 runs of the route in which the unit ran, as replayed; time is session time (`duration_s` of the sessions), not wall time.
- The report of criterion 6: a form of `report` beside `report --switch` (CXR-B13 already marks a cell under 5 runs), reading the same logs.
- Class: `fault`, side `workflow`, marked `rate` for the repeat cause (FFD-B10: 27 of 44 runs hold one at 2 USD), so that when the hold is lifted it is held to a share of threads.
- The backlog: the cluster's record gains the sums of its findings' figures; `i280` reads them when it lands (this request runs after it).
- `facts` gains a `units` block read from the detail document's unit figures and the same comparison.
- Parameters in `improve/params.py`, each with the provenance the replay above gives it: the ratio (3), the floors (1 USD, 600 s), the event amounts (2 USD, 1,800 s), the window in runs (20), the minimum sample (5).
- Expected volume from the replay: criterion 1 for money 7 findings in 5 of 33 comparable runs, for time 5 in 5; criterion 3 for money 47 findings in 27 of 44 runs.

## Out of scope

- The backlog's score and figures (`i280`), the closure record (#99), the share report (#95), any sink row or stats-branch field.
- A budget, a cap or a stop from the comparison: the finding is recorded, the run is never changed.
- Rule B (a unit's share of the run): not built, by the owner's decision.
- Filing these findings as issues or comments, now or after the hold.
- Fitting the thresholds from data; a cause analysis of a flagged unit (#278).
- Any file of a workflow package; any change to how a route is recorded.

## Likely files

`engine/src/tempergraph/improve/causes.py`, `improve/record.py`, `improve/params.py`, `improve/loop_summary.py`, a new module beside `improve/lenses.py`, `cli/main.py` (`cmd_facts`), `docs/specs/` (one new spec; changed lines in `friction-causes.spec.md` and `engine-cli.spec.md`), tests beside `tests/test_friction_causes.py` with a fixture workflow, the version files and one change note.

## Order

After `i280` (the findings feed its rank). Not beside a run that edits `improve/causes.py` or `friction-causes.spec.md` (`i211a`, `i228a`, `i255b`), `improve/record.py`, `improve/params.py` (`i280`), `improve/loop_summary.py` (`i228a`, `i196c`) or `cli/main.py` (`i295b`).
