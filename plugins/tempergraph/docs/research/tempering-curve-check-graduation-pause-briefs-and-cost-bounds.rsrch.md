# How would a tempering curve, check graduation, a decision brief at each pause and a worst-case cost line fit the engine, and what would each bring?

## Problem statement

An outside analysis of the project (Gemini, shared by the owner on 2026-11-29) was checked against the specs on `main` (commit 472d1d43), the run records on the `dbr0vskyi/stats` branch and web sources. Five of its suggestions were found worth taking. The owner asked for research on each: how it fits the existing design, how it could be built, what it would look like and what it would bring. Four are engine capabilities and are answered here:

1. A **tempering curve**: interventions and cost per run over time, the headline proof that a workflow gets better.
2. **Check graduation**: the improvement loop proposes a deterministic check where a judge keeps failing the same criterion.
3. A short **decision brief** at each pause.
4. A **worst-case cost** line in `run --check`.

The fifth (a workflow-side check that code a run touched does not break specs it did not edit) belongs to one workflow package and is answered in that package's [research `specs-of-the-code-a-run-touched`](../../../temperspec-tgraph/docs/research/specs-of-the-code-a-run-touched.rsrch.md).

This note proposes; it builds nothing and changes no spec. Each section ends with the issue it would become.

## Sources consulted

| # | Source | Type | Where |
|---|---|---|---|
| S1 | Supervision record, levels, aggregates, promotion criteria | docs | [SUP-B9 to SUP-B17](../specs/supervision-metrics.spec.md) |
| S2 | Stats rows, `stats --by`, `stats --projection` | docs | [CST](../specs/central-run-stats.spec.md) (the `stats` verb and `--projection` behaviours) |
| S3 | Promotion check and its window | docs | [PRO-B8, PRO-B9](../specs/promotion-check.spec.md) |
| S4 | Workflow version id `<version>+<digest>` that runs record | docs | [VER-B14, VER-B15](../specs/version-metadata.spec.md) |
| S5 | What the run writes as `workflow_version` | code | `engine/src/tempergraph/run/runner.py` lines 435, 520, 629, 1446 |
| S6 | Change classes, the proposer brief and its judge | docs, code | [PRP-B14](../specs/improvement-proposals.spec.md); `engine/src/tempergraph/improve/proposals.py` (`LADDER` line 38, `PROPOSER_BRIEF` line 572) |
| S7 | The verifier ladder and its evidence bar | docs | [OUT-B20, OUT-B21](../specs/run-outcome.spec.md); [ADR `outcome-revisions-are-grader-changes-and-verifiers-climb-a-ladder`](../adr/outcome-revisions-are-grader-changes-and-verifiers-climb-a-ladder.adr.md) |
| S8 | `evals replay` | code | `engine/src/tempergraph/improve/harvest.py` (`replay`, line 106) |
| S9 | Pause payload, decisions, intervention row, resume line | docs | [HUM-B2, HUM-B12, HUM-B19, HUM-B20](../specs/gate-and-human.spec.md) |
| S10 | Next commands after exit 3 and 5 | code | `engine/src/tempergraph/cli/main.py` (`next_commands`, line 471; `_report`, line 482) |
| S11 | `run --check` document | docs, code | [CLI-B1](../specs/engine-cli.spec.md); `cli/main.py` lines 541 to 590 |
| S12 | Budgets, reservations, per-session caps | docs, code | [BUD](../specs/budgets-and-failures.spec.md) (reservation behaviours); `engine/src/tempergraph/run/reserve.py` (`session_amount`, line 28) |
| S13 | Run and session rows of 30 real runs (21 on a Raspberry Pi 5, 9 on a laptop, 25 to 27 Nov 2026) | data | `dbr0vskyi/stats` branch: `machines/*/.tempergraph/stats/2026-11.jsonl`, `stats/sessions/2026-11.jsonl`, the state roots' `ledger.jsonl` (70 `intervention` rows) |
| S14 | Issues on pause answers and operator commands | issue | #255, #257 |
| S15 | Code assertions before judges | other | H. Husain, "Your AI Product Needs Evals", https://hamel.dev/blog/posts/evals/ ; interview in The Pragmatic Engineer, https://newsletter.pragmaticengineer.com/p/evals |
| S16 | Assertions mined from prompt history (SPADE) | other | Shankar et al., PVLDB 17(12), 2024, https://arxiv.org/abs/2401.03038 |
| S17 | Criteria turned into assertion code, picked by agreement with human grades (EvalGen) | other | Shankar et al., UIST 2024, https://arxiv.org/abs/2404.12272 |

Figures from S13 are computed by the author of this note from the raw rows: a run's cost is the sum over its segments of the reported cost, or the estimate where no reported cost exists; only rows with `repo` `tempergraph` and a real thread are counted. Over the 30 runs this gives 506.11 USD in all, a median of 14.96 USD, a 90th percentile of 30.55 USD and a maximum of 52.07 USD per run.

## Key findings

### Tempering curve

#### F1 Every figure a curve needs is already recorded per run `confirmed`

The run row carries `ended_at`, `workflow_version`, `units_run`, `gate_verdicts`, `repeats`, `touches_undesigned`, `touches_by_decider`, `level`, `agent_own_rescues`, `person_wait_s` and reported and estimated cost (S2, S13). The supervision aggregates and the promotion criteria already define the measures a curve would plot: undesigned touches per run, the unattended rate, supervision share (S1, S3). Nothing new has to be recorded; the gap is a reader that orders the runs in time and groups them by version.

#### F2 Runs record the version string, not the version id, so a curve cannot be cut by workflow change `confirmed`

VER-B14 says runs record `workflow_version` as `<version>+<first 12 hex of content_digest>` (S4). The runner writes `spec.version` (the plain semver) into `run_segment` ledger rows and into the run row's source event, and keeps the digest apart as `content_version` (S5, lines 435 and 520). In S13 every one of the 105 run rows reads `0.1.0`, although the workflow changed many times in those three days; the registry on the same machine shows `0.1.0+aa2fa1bddfdf`-style ids. `stats --by version` therefore pools every revision. This is a defect against VER-B14, independent of the curve, and the curve needs it fixed first.

#### F3 Over the 30 real runs the curve is flat, and raw cost per run is confounded by task size `supported`

Grouped by machine and day (S13):

| Batch | Runs | Median cost | Undesigned touches per run | First-pass share of gate verdicts | Exit 0 |
|---|---|---|---|---|---|
| laptop, 25 Nov | 9 | 11.10 USD | 5.1 | 0.79 | 6 |
| Pi, 25 Nov | 1 | 4.70 USD | 3.0 | 0.80 | 1 |
| Pi, 26 Nov | 16 | 17.20 USD | 5.8 | 0.72 | 9 |
| Pi, 27 Nov | 4 | 20.80 USD | 8.2 | 0.78 | 2 |

Costs rose because later tasks were larger (more units run, more phases), not because the workflow got worse; a raw curve would read as regression. 98% of undesigned touches were by an agent operator, so the curve must show deciders apart, as SUP-B1 already requires for every figure. A useful curve divides cost by a size the row already holds (`units_run`) or, better, plots the paired trial and A/A runs on a fixed case set (PRP-B17, PRP-B21), where the request does not change.

#### F4 A curve fits as a view of `stats`, not as a new store `inferred`

`stats` is read-only, model-free and already groups by `version`, `level` and `decider` (S2). A curve is the same rows ordered by `ended_at` in a rolling window, with a marker where `workflow_version` changes and where a loop proposal merged (the proposal record holds `base_version` and the merged state, PRP-B13, PRP-B27). The post-release watch of PRP-B9 already compares the runs after a merge with those before; the curve shows that comparison over the workflow's whole life.

### Check graduation

#### F5 The ladder from judge to check exists and has an evidence bar; nothing aims for it `confirmed`

OUT-B20 classes a verifier moved `judge → check` as strengthening and accepts it only with the check's must-pass and must-fail fixtures and agreement with the judge's past statuses on at least 10 recorded runs (`evals replay`) (S7, S8). The class check knows the ladder (`LADDER`, S6) and `check` is a grader class (PRP-B14). But `outcome candidates` (OUT-B21) lists only `person → judge` moves, never `judge → check`, and the proposer brief offers "the judge brief, a criterion or a check" as equals with no reason to prefer a check (S6, `PROPOSER_BRIEF`). No cluster kind names a criterion that a judge fails repeatedly.

#### F6 Many judged criteria have a mechanical half that a check can decide `inferred`

In one workflow package with 126 criteria, 100 are already checks and 26 judges (count from its `outcome.json`). Of the judged criteria that blocked runs in the November loop logs, several mix a mechanical part with a reading part: "each task row's change is in the file the row names" (whether the named file is in the diff is mechanical; whether the change is the row's is not), "each test that carries a criterion id asserts what that criterion states" (whether such a test exists and runs is mechanical and already a check; whether it asserts the right thing is not). Graduation is therefore more often a split (a check in front, serving the criterion, and the judge kept for the rest) than a replacement.

#### F7 Public practice puts code assertions first and selects them by agreement with human grades `confirmed`

Husain recommends fast code assertions for deterministic failures and a judge only for what needs judgement, validated against human labels by true positive and true negative rates (S15). SPADE derives candidate assertions from how developers changed their prompts and keeps a minimal set that covers the failures with few false failures (S16). EvalGen turns stated criteria into candidate assertion code and picks the implementations that agree best with a person's grades (S17). The engine's replay-agreement bar of OUT-B20 is the same selection rule, with the judge's accepted statuses in place of fresh human grades.

#### F8 A judge session is the costlier and less stable verifier `supported`

In S13 a judge session of a code-writing unit cost a median of 0.23 USD and a 90th percentile of 0.33 USD; a judge-sent retry of the same unit a median of 0.29 USD. Judges were 13% of spend in the 21-run Pi batch (validation write-up). A check costs nothing per run, has no flip rate, needs no calibration (JCL), and fails before the judge is started, so a step that fails it is retried without a judge session in between.

### Decision brief at each pause

#### F9 The facts a brief needs are on the pause and on the intervention rows, but nothing joins them for the reader `confirmed`

The pause payload holds `kind`, `unit`, `item`, `reason`, artifacts, `rubric`, allowed `decisions` and `resume_command` (HUM-B2); after exit 3 the CLI adds two read commands (`next_commands`, S10). HUM-B19 puts on each intervention row what the decision answered: the last check result and its failing criteria, and the last judgement's blockers, gap flag, guard and claim. The ledger holds every earlier answer with its `cause`, `decision` and `wait_s`. A person or agent at a pause has to run `status --detail --unit`, read the log and recall the history to decide; no single output says what failed, what was tried and what was decided before at the same place.

#### F10 Pauses are frequent, and the answers repeat `supported`

S13 holds 70 `intervention` rows over the 30 runs: causes `unresolved_gap` 14, `retry_budget` 11, `blocked` 9, `environmental` 8, `no_change` 5, `tool_access` 5, others 18. Decisions were `proceed` 38 times and `retry` 24 times. The median wait was 58 s (agents answering) and the total wait 3.7 hours. The same unit and cause were answered the same way again and again (for example, an escalation at a phase unit answered `proceed` 11 times), which a brief can show as history.

#### F11 A brief can be built model-free, and must be `inferred`

Every element is a lookup: the cause code and its fixed remedy (`improve/causes.py`), failing criterion ids and their one-line findings (HUM-B16 already numbers them for a trip back), attempts used and budgets left (BUD), spend so far and the projection, and the earlier answers from the ledger. A model-written summary would add spend at every pause and could misstate a fact the engine knows exactly; the readers of pause facts are model-free by rule (OVR-B15). Issue #255 makes the answer itself a finding and #257 makes the operator commands findable; the brief is the read side of the same loop.

### Worst-case cost in `run --check`

#### F12 `run --check` reports no cost at all today `confirmed`

The check document carries `status`, `task_id`, `thread_id`, refusals, warnings, authoring warnings, judges and the settings digest (S11). Spend appears only after a run, in `stats --projection` (median and 90th percentile per workflow, `thin` under 5 runs, S2) and in the reservation records during a run (S12).

#### F13 The bound can be computed from the structure; it is finite only where caps are declared `inferred`

Every unit's session count is bounded without a person: the step's first attempt plus `retry_budget` retries, a judge session per attempt where the gate has a judge, and `loop_budget` trips back that re-run the target and what follows it (BUD; HUM-B17). Two things are not bounded by structure: the items of a map or the slots of a contest, known only at run time, and a person's decisions (a `retry` resets the retry budget, HUM-B12). Each session's cost is bounded by its per-session cost cap where declared; otherwise only a projection from past sessions exists, and `reserve.py` notes that the stats hold no per-unit projection yet (S12, line 29). A run cost cap, where set, bounds everything.

#### F14 The observed spread is wide enough that a typical figure alone misleads `supported`

Over the 30 runs (S13), the median run cost 14.96 USD and the most expensive 52.07 USD, 3.5 times as much; the 90th percentile was 30.55 USD. The discovery step alone had sessions from under 1 USD to 9.00 USD. Since 15 June 2026 headless sessions draw from a monthly credit pool (validation write-up), so one run that spends four times the median can use up a month.

## Conclusions

1. **Tempering curve.** Fix the version id first: runs and stats rows record `workflow_version` as VER-B14 defines it, the `<version>+<digest>` id (F2). Then add a read-only view `stats --curve [workflow] [--window <n>] [--by decider]` that orders finished runs by `ended_at` and prints, per window of n runs and per version, undesigned touches per run by decider, the unattended rate with its Wilson lower bound, first-pass share of gate verdicts, and median cost per run and per unit run, with markers where a version or a merged proposal starts (F1, F4). Show the fixed-case-set trials beside it as the clean line (F3). The monitor home view can draw the same series. The curve is the promotion check's evidence drawn over time, so it adds no new criterion.

   What it looks like, with the real figures of the 30 runs of S13 (unattended: no undesigned touch; lower bound: one-sided 95% Wilson; cost per unit run uses `units_run`):

   ```
   $ tempergraph stats --curve temperspec --window 5
   temperspec, 30 finished runs, 2026-11-25 to 2026-11-27, window 5, deciders apart
   window  version   touches/run    unattended   first pass  cost/run   cost/unit run
                     person  agent  (lower b.)               median     median
   1-5     0.1.0     0.0     1.4    0.60 (0.27)  0.80        9.69 USD   1.62 USD
   6-10    0.1.0     0.0     8.4    0.40 (0.14)  0.79        12.09 USD  1.30 USD
   11-15   0.1.0     0.0     3.6    0.20 (0.05)  0.68        9.49 USD   1.58 USD
   16-20   0.1.0     0.0     8.4    0.20 (0.05)  0.76        15.52 USD  2.06 USD
   21-25   0.1.0     0.0     4.8    0.00 (0.00)  0.73        23.05 USD  2.10 USD
   26-30   0.1.0     0.0     8.2    0.00 (0.00)  0.75        22.83 USD  2.69 USD
   warning: every run records version 0.1.0 with no digest; revisions are pooled (F2)
   ◆ marks a window where a version or a merged proposal starts (none recorded here)
   trials on case set <set>: shown beside the windows when trials exist (none yet)
   ```

   Read honestly, this curve shows no tempering yet: agent touches stay between 1.4 and 8.4 per run, the unattended share falls to zero and cost per unit run rises. That is the point of drawing it: it is the measure a proposal or a release has to move, and it shows the three days of runs did not improve the workflow by this measure.

   Benefit: one picture answers "is the workflow getting better and cheaper", per version and with agent babysitting visible, which is the project's central claim (lifecycle vision; ADR `supervision-is-a-promotion-and-improvement-measure`). It also gives proposals and releases an honest before and after.

2. **Check graduation.** Add a candidate and a proposer aim, keeping the existing evidence bar (F5, F7):
   - `outcome candidates` also lists, model-free, a `judge` criterion that blocked or was sent back on at least 3 runs of 3 requests in the window as a **check candidate**, with its failing count, the judge and retry spend it caused, and the past statuses available for replay.
   - The loop forms a cluster per such criterion; its score adds the judge and retry spend the criterion caused (PRP-B12's `repeat_cost_usd`).
   - For that cluster the proposer is told to prefer a check: write a check that decides the mechanical part, serving the judged criterion (a split, F6) or replacing its judge (a move), with must-pass and must-fail fixtures drawn from past attempts the judge graded met and unmet.
   - The class check accepts it only under OUT-B20's bar (fixtures plus agreement on at least 10 replayed runs); a split keeps the judge, so it weakens nothing.

   What it looks like (illustrative output; the ids and figures are made up for the example):

   ```
   $ tempergraph outcome candidates temperspec --window 30
   check candidates (judge → check)
     ts-code-change  code gate  blocked 4 runs / 4 requests  judge+retry spend 2.31 USD
       replayable statuses: 11 (7 met, 4 unmet)   suggested: split, a check serving the criterion
   $ tempergraph improve propose c-7a1d
   proposal p-90c3  classes: check, criterion  side: grader
     check tgwf_…:row_files_changed serves ts-code-change   fixtures: 2 must-pass, 2 must-fail
     replay agreement: 11 of 11 runs (bar 10)   trial target: label_agreement(code)
   ```

   Benefit: cheaper and steadier gates; the "less human-in-the-loop over time" lifecycle gains its last rung, where judgement that turned out mechanical becomes code (F8).

3. **Decision brief.** Add a `brief` block to the pause payload and print it first on exit 3, in `attention` and in `status --detail`, all model-free (F9, F11):
   - what paused: kind, unit and item, cause code and its fixed remedy;
   - what failed: the failing criterion ids with the one-line finding each (HUM-B16 lines), the check result and whether the check failed the same at the run's base (`environmental`);
   - what was tried: attempts used and budgets left, trips back used;
   - what it cost: spend so far and the projected rest;
   - what was decided before at this unit and cause in this workflow: counts by decision from the ledger;
   - the decisions with one line each of what happens next, and the resume line with `--reason`.

   What it looks like (illustrative output; the ids and figures are made up for the example):

   ```
   temperspec/i204: paused at code (escalation, cause retry_budget)
     failed   ts-code-tests: "test_events_resume asserts the exit code, not the payload EVT-AC9 states"
              check PASS; judge blocker ts-code-tests; not environmental
     tried    3 of 3 attempts, retry budget spent; 0 of 1 trips back
     spent    24.60 USD so far; rest projected 3.10 USD (p90 5.40)
     before   this unit and cause, last 30 days: proceed 9, retry 4, stop 2
     choose   retry       the step runs again with a fresh budget and your feedback
              proceed     accept the code as it is; the outcome gate still grades it
              back:plan   the plan is written again with your feedback as its reason
     tempergraph resume temperspec temperspec/i204 --decision <retry|proceed|back:plan> --reason <engine_defect|judge_error|environment|plan|request|other>
   ```

   Benefit: a pause is answered from one screen instead of three reads; the history line makes repeated answers visible, and those are the answers issue #255 turns into findings. With 70 pauses in 30 runs (F10) the saving is per pause, and the operator's reason is asked where the facts are.

4. **Worst-case cost.** Add a `cost` block to the `run --check` document (F12, F13):
   - `typical_usd` and `p90_usd` from `stats --projection` for the workflow's current version, with the sample size and `thin` under 5 runs;
   - `worst_case_usd` without a person's answer: the sum over units of the bounded session count times each session's bound (its per-session cap, else the 90th percentile of that unit's past sessions from a new per-unit projection);
   - `unbounded`, naming what the bound leaves out (map items or contest slots, assumed at their past 90th percentile, and person decisions);
   - the run cost cap when set, and `worst_case_usd` read as the smaller of the two, marked `capped`.

   What it looks like (illustrative output; the ids and figures are made up for the example):

   ```
   $ tempergraph run temperspec --check "Add a --since option to stats"
   ok  temperspec/i231
   cost  typical 14.96 USD, p90 30.55 USD (30 runs at this version)
         worst case without a person: 88.40 USD (map items at their p90 of 8; no session caps declared)
         no run cost cap: add --set run.run_cost_cap_usd=45 to stop near the p90 plus half
   ```

   Benefit: the person sees the risk before spend, at the moment they can still cap it; the figure costs nothing to compute and uses the same projection the orchestrator reads. A per-unit projection also lets reservations use the `projection` source that `reserve.py` has a slot for but never produces (S12).

5. **Order.** The version-id fix is a defect and comes first (it blocks the curve and makes `stats --by version` true). The brief and the cost line are small read-side additions with no new records. Check graduation depends on the loop and the replay bar and is the largest. Proposed issues, each `area: engine`: (a) `fix`: runs record the version id with its digest (F2); (b) `stats --curve` (conclusion 1); (c) the pause brief (conclusion 3, related to #255 and #257); (d) the `cost` block in `run --check` and a per-unit projection (conclusion 4); (e) check candidates and the proposer aim (conclusion 2).

## Open questions

- Which size to divide cost by on the curve: `units_run` is in every row, but a better size (criteria graded, lines changed) needs a workflow-declared measure. Until answered: `units_run`.
- How many runs of 3 requests make a check candidate: 3 is the threshold OUT-B21 uses for rulings, a default with no data behind it.
- Whether the brief's "before" line should be per workflow version or across versions; across versions shows more history but mixes revisions (OUT-B7 keeps measures per revision).
- Whether the worst case should assume a person's `retry` once per pause; today it assumes no person, which understates a supervised run.
