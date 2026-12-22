# Why the improvement loop does not close here, and the shortest way to close it

Date: 2026-12-22. Read-only investigation. Repository ref read: the trunk branch of the project (commit 2c5ba04e3). Machine state read with the read verbs of the wrapper. Marked "(inference)" where I did not see the fact itself.

Short names: PRP = `improvement-proposals.spec.md`, TGT = `trial-targets.spec.md`, SIL = `self-improvement.spec.md`, AIM = `improvement-aims.spec.md`, CAN = `cause-analysis.spec.md`, EVS = `eval-suites.spec.md`, PCI = `proposal-case-isolation.spec.md`. All specs are under `plugins/tempergraph/docs/specs/`. Engine files are under `plugins/tempergraph/engine/src/tempergraph/`.

## 0. The answer in six lines

1. The loop never proposes because two switches are off, and either one is enough: the workflow runs in improvement mode `dev` (issue #647 environment block says "Improvement mode: dev"; `contracts.py:593` defaults to `dev`; no file of the temperspec package sets it), and its autonomy is the default `file` (`tempergraph.json` of the package has no `improvement.autonomy`; `proposals.py:78-92` defaults to `file`; a package test pins this, `plugins/temperspec-tgraph/tests/test_loop_filing.py:155-160`). The code that proposes exists and is built: `improve/autonomy.py:119-190`, line 134 returns at once unless autonomy is `propose` or `trial` AND mode is `stable`.
2. The loop has run 0 trials because it has proposed 0 times, and a trial started by a person would today be refused or be uninformative (section 2.4).
3. A trial today can only score three things: `run_cost` on whole runs, `first_pass_yield(unit)` on a unit whose gate has no judge, and `label_agreement(gate)` of a judge on labelled calibration cases. Every real problem cluster sits on a judged unit, so only `run_cost` is open. That is a proxy, not the workflow's value outcome.
4. The eval material that exists is large for model-free checks (170 cases) and almost empty for everything a trial reads (2 workflow cases, 0 step cases, 0 reviewed labels on any judged criterion).
5. Whole-run trials are out of reach by cost: a run costs about 19 to 37 USD and the default trial cap is 200 USD (section 2.4).
6. The smallest honest demonstration needs: a trial that runs one step (not a whole run), a target that reads first-try pass of that step's deterministic check, about 12 to 14 step cases for one unit, and the owner's decision on autonomy and mode. Section 5.

## 1. The designed loop, stage by stage

The design is in SIL (stages up to the issue) and PRP (stages after it), with ADRs `improvement-closes-through-measured-proposals` (status proposed, 2026-11-19), `paired-trial-on-a-fixed-case-set`, `steps-and-their-graders-change-apart`, `judges-accepted-on-labelled-error-rates`, `review-depth-follows-the-improvement-mode-and-named-signals`. All five ADRs have status "proposed" in the header I read for the first three; I did not read the status line of the other two (not checked).

Autonomy ladder (PRP-B11, line 27): `record` < `file` (default) < `propose` < `trial`. A machine may only lower it (`TEMPERGRAPH_AUTONOMY`), and the run setting `loop_autonomy` lowers it too (PRP-B31, line 236). No level merges. A person may start the proposer or a trial at any level with the verbs.

| Stage | Trigger | Input | Output | Who may start it | Cost |
|---|---|---|---|---|---|
| Finding | Every final exit (exit 0, 4, 5; SIL-B9). Lenses by mode (SIL-B10, line 44): in dev mode every flagged exit; in stable mode only on named signals. | Run record, session digests, outcome record, cost rows | Findings with a cause code, a unit and a side (SIL-B11, SIL-B12) | The loop child, detached, at every level including `record` | Friction judge session per exit on `loop_model` medium at max effort (SIL-B17); session review is a model call only on a plan (SRV). Capped per day only in stable mode (SIL-B20, 50 USD) |
| Cluster | Computed on read by `improve backlog` (PRP-B12) | Findings, ledger, labels | Ranked clusters: `repeat_cost_usd` plus `label_value` times `label_weight`; twin on the other side | Read-only verb, anyone | Free |
| Cause analysis | `improve analyse <workflow> <cluster>` (CAN-B1, line 31). In the spec only a person starts it. | One cluster | A read-only model session, a checked record with cause, place, remedy class, one to three candidates, every citation id checked without a model (CAN-B8) | A person or an agent with the verb. The loop does not start it: `autonomy.act` never calls it (checked: `improve/autonomy.py` has no analyse call). The proposer uses a recorded analysis if one exists (`proposals.py:896`) but does not need one. | One model session, capped (CAN-B26) |
| Remedy rule | At filing time (`loop-remedy-rules.spec.md`, LRR-B1) | The report's facts | A remedy line in the issue that names a rule or says it is not determined | The loop | Model-free |
| Issue | A finding files when attributed and either confidence at or above 0.75 or by the count (SIL-B18, line 147); within `loop_issue_cap` per day; one issue per cause (ISS-B7) | Finding with evidence | Issue, or a "seen again" comment (ISS-B13) | The loop at `file` and above | Free of model cost; code host call |
| Proposal | `improve propose` (PRP-B4, line 84), or the loop itself (PRP-B23, line 178) | One workflow-side cluster | A patch to one package on branch `improve/<id>`, classes computed by the engine, one side only (PRP-B1), weakening person-only (PRP-B2), no literals (PRP-B3), engine side refused (PRP-B10). Then an independent judge: refused `judge_not_met` if it does not address the cause with a general rule | Person or agent with the verb at any level. The loop only in stable mode at `propose` or `trial`, one per workflow per day, only on a cluster that this run's findings belong to, only with at least 5 USD of the day's room (`autonomy.py:134-148`, params `autonomy.min_room_usd`) | One proposer session plus one judge session. The five proposals here cost 0.43 to 2.23 USD each, 7.70 USD in total (loop report) |
| Trial | `improve trial <proposal>` (PRP-B18, line 102); the loop at autonomy `trial` | Proposal, reviewed case set `evals/cases.json` (PRP-B17), target | Record with arms A (base) and B (patched), each case run once per arm as a dry-run child run in a worktree at the case base; pairs; guards (cost +15 percent, outcome met minus 1 case, check pass rate minus 1 case, gate escapes plus 1); noise floor from an A/A run (PRP-B21) | Anyone with the verb (no caller gate in `cli/improve.py:763-790`). The loop at `trial`. | Both arms, per case, whole run. Per-trial cap 200 USD, monthly cap 500 USD (PRP-B7, lines 135-140; loop report params), per workflow `improvement.trial_cap_usd` and `improvement.monthly_trial_cap_usd` |
| Verdict | End of trial (PRP-B19, line 108) | Out-of-sample non-tied pairs | `shown_better` at the one-sided sign-test count with every guard holding; `regressed`; `not_shown` (reason `too_few_pairs` under 8 pairs); `aborted` at cap; `not_comparable` when a grader patch left cases unscorable (TCO-B1) | The engine | Free after the trial |
| Result comment | End of a trial at `file` and above (PRP-B25, line 162) | Trial record | One comment per cluster issue | The engine | Free |
| Pull request | `improve open`, or the loop on `shown_better` at `trial` (PRP-B8, line 147) | Proposal and trial | Draft pull request with the trial report, `Closes #n` (PRP-B24). Never merges. | A person, or the loop at `trial` | Code host call. Pushes the proposal branch only |
| Promotion | A merge, then 10 real final exits (PRP-B9, line 208); separately `promote-check --to local-stable/pipeline` (PRO-B1 to B12) | Final exits of the base version and the 10 after the merge | `regressed_after_release` (cost +15 percent, or first-try gate pass or met share down more than 5 points) reopens the cluster's issues (PRP-B29); `held_after_release` otherwise. Promotion stamps are separate and read yield, escapes, judge acceptance. | The engine reads the merge from the code host (PRP-B26/B27); a person stamps | Model-free |

Rules that reserve acts to people (quote for the owner):
- "offer no level that merges" (PRP-B11).
- "the loop closes through a person, never around one" (ADR `improvement-closes-through-measured-proposals`, assumption).
- A weakening of a gate "can only be authored by a person" (ADR `steps-and-their-graders-change-apart`, PRP-B2).
- A patch from any caller that is not a person is recorded as the proposer's (PCI-B7, line 163) and so is refused for edits to cases or labels.
- Labels come only from people and facts, "another judge never supplies one" (ADR `judges-accepted-on-labelled-error-rates`).
- `improve propose` and the loop's own proposal may only edit the package, never engine code (PRP-B10, PRP-B16).

## 2. State of each stage on this machine

### 2.1 Counts (from `report --loop all`, run once, finished within its limit)

For `temperspec`: findings 7314, clusters 323, issues 51 (+232 comments), proposals 5 (0 by the loop), trials 0, shown better 0, not comparable 0, opened 0, merged n/a. Children spend 451.07 USD reported, proposer 7.70 USD, trials 0.00 USD. Reviews 10452, days capped 0. Precision 4 percent (2 of 50 filed issues have a recorded fix). Time to fix: median 14.7 days over 2 fixes. Label coverage: reliable 0, unmeasured 100 percent. Effect of fixes: not enough runs. Other workflows (doc-refresh, podcast-prep, release-notes): all zero.

`improve filed`: 50 filed; sightings per issue are small (#647: 8 sightings in 7 threads; #645: 7 in 5). `improve held`: 3 held findings, all `never_filed`.

The three largest clusters by score are session-review observations (`context_bloat`, `idle_burn`, `review_repeat:*`) on the discovery unit, not gate failures. Every cluster row says "too few runs (3, needs 10)" for the current version, so the engine cannot yet say whether any cause rate fell after a version change (`rate.min_runs` 10).

### 2.2 Settings in force (read from the package manifest and `config show`)

- Improvement mode: `dev` (inference from the issue environment block and from the absence of any setting in the package; `config show` does not list it).
- Autonomy: `file` (default; none declared). No `TEMPERGRAPH_AUTONOMY` and no `loop_autonomy` in force that I could see (`config show` rows hold neither; environment of my shell holds none).
- Caps: trial 200 USD per trial, 500 USD per month, daily 50 USD in stable mode only, `autonomy.min_room_usd` 5 USD. All are `default_no_data` parameters (loop report). `config show` reports `loop_issue_cap: none` and no findings.
- `improvement.aims` in the package `tempergraph.json`: targets `cost_usd` 18.66, `wall_minutes` 211.5, `met_share` 0.86; unit cost shares discovery 0.324 and code 0.125.

`improvement.aims.targets.met_share` 0.86 (AIM-B1): the share of runs whose outcome is met, which the author wants. It gates nothing. It has two readers: `run --check` adds the warning `aims_target_stale` when the share of the last 30 days of runs that reached the outcome gate with a met verdict is under it (AIM-B9), and the cost lens reads only the cost and wall targets and the unit shares (AIM-B3, B4). No trial, promotion check or proposal reads `met_share` (checked in AIM and PRP; I did not grep the engine source for other readers).

### 2.3 Why proposals by the loop are 0 (exact gates, in the order they apply)

1. `autonomy.py:134`: level must be `propose` or `trial`. Here: `file`. Stops here.
2. `autonomy.py:134`: mode must be `stable`. Here: `dev` (PRP-B23 says "propose nothing in dev mode or at `record`"). Stops here too.
3. Not reached today, but each would stop it later: dry run or no package root (line 137), less than 5 USD of the day's room (line 140; only in stable mode), one proposal per workflow per day (line 143), no workflow-side cluster that this run's findings belong to and that has no live proposal (`pick`, line 105; line 146).
4. Changing mode to stable has side effects (inference from SIL-B10, `definition.py:288`, `promotion-check.spec.md` line 66): the friction lens narrows to named signals, so findings fall; the audit asks for a run cost cap; `docs_check` turns warnings into errors (`package/docs_check.py:67`); the stage becomes `local-stable`.

The five existing proposals (read from the state root, `improve/proposals/`) were made by the engine's proposer session at a person-started `improve propose` (author `proposer`, none by the loop; the files carry no `loop` author):
- 2026-11-29, cluster `code review_repeat:instruction_ignored`, class prompt, refused `literal`.
- 2026-11-30, same cluster, class prompt, `drafted`, judge verdict PROCEED. Never trialled, never opened. Its base digest has probably gone stale since (inference: the package changed in December; a trial refuses `stale_base`, `trials.py:359`).
- 2026-12-03, cluster `read_gap judge_blocked:ts-rdg-answers` (issue #382): refused `empty_patch`.
- 2026-12-03, cluster `phase judge_blocked:ts-phs-change` (issue #384), side grader, class brief: refused `judge_not_met` (verdict ESCALATE).
- 2026-12-05, same phase cluster, class prompt: refused `judge_not_met` (verdict RETRY; one of three checks only PARTIAL).

So: of five proposer attempts, one was drafted and none was tried. Refusals came from the engine's own guards working as designed. Three cause analyses exist (read_gap `ts-rdg-answers`, phase `ts-phs-change`, code `instruction_ignored`).

### 2.4 Why trials are 0, and what a trial needs

Nothing has been proposed that is draftable and fresh, and the loop is off. If a person started one now (`improve trial`, `cli/improve.py:763`), these gates apply in order (`trials.py:324-408`):

1. Proposal state must be `drafted` (or `not_shown`, `aborted`, `not_comparable`).
2. Target. With none given: side grader gives `label_agreement(unit)`; a producer proposal on a unit with a judge gives `run_cost` (TGT-B4, `trials.py:337-338`). Targets `gate_pass`, `criterion_met`, `outcome_met` are always treated as judge-graded (`trials.py:33`, even for a criterion verified by a check). `first_pass_yield(unit)` on a judged unit is also judge-graded. These need the gate's judge to be `reliable` (FBK) and `accepted` (JCL) (TGT-B1, PRP-B20, `trials.py:344-355`).
3. Judge state here: `evals bar temperspec`: 11 gates `unscored`, `independent_review` `stale` (brief, criteria and case-set digests changed; 200 labels read, 200 bulk-confirmed). `labels grades temperspec`: every gate `unmeasured` (n 0 below 20). So every judge-graded target is refused with exit 2 before spend.
4. Open targets (TGT-B3): `run_cost`, and `label_agreement(gate)` for a grader proposal. In the outcome file every unit has a judge on at least one criterion except `review_verdict` and `regeneration` (read from `outcome.json`; whether the engine counts these as "no judge" gates I did not run). Those two units are not where the clusters are. The decision of 2026-12-15 (the TGT spec) therefore leaves one usable default for producer proposals here: `run_cost`.
5. Monthly cap (500 USD) and stale base (`trials.py:357-359`).
6. Case set. `case_set` reads `evals/cases.json` (`trials.py:53`). Here: 2 cases (`missing-config`, `docs-only-idle-expiry`), each with `id` and `request` only, no `base`, no `origin`, no `reviewed_by`. The code accepts them as authored cases (only harvested cases need `reviewed_by`, `trials.py:73-74`), so the spec's "refuse before spend when no reviewed case exists" (PRP-B17) is looser in code than in the spec (inference: spec says reviewed, code says authored or reviewed-if-harvested). With 2 cases the decision is always `not_shown` with `too_few_pairs` (PRP-B19 needs 8 non-tied out-of-sample pairs).
7. Cost. Each case is a whole dry-run workflow run per arm (`ChildRuns`, `trials.py:278-298`), one at a time. The package's own target is 18.66 USD and 211.5 minutes per run (aims). A recent filed run cost 20.8 USD reported plus 16.9 USD estimated (issue #647 body). Fourteen cases times two arms is 28 runs, about 520 USD and about 100 hours sequential (inference from the aims figures). The trial cap of 200 USD stops it after about 10 runs, which is 5 pairs, so the verdict would be `aborted` with too few pairs. Pauses also count as ties (`trials.py:204-212`), and temperspec runs often pause for answers.
8. Measure. `run_cost` of a whole run: the noise between runs is large relative to any prompt change (inference; no A/A run exists, `improve aa` is untried, so the noise floor is `unknown`).

### 2.5 What "value outcome" is here, and what can be compared

`plugins/temperspec-tgraph/outcome.json`, revision 46:
- Statement: every acceptance criterion in the task's triage note is met on the run's own branch, by tested code that follows agreeing specs, or by those specs alone in a docs-only run.
- Deliverables: triage note, discovery hand-off, plan, code report, each a file on the run's branch.
- `final` criteria: 12 (10 blockers verified by checks, `ts-collateral` a warning check, `ts-spec-sync` and `ts-accepted` blockers verified by a judge). `intermediate`: 13 units, with a statement and criteria each; check-verified and judge-verified criteria mixed (for example `code` has 21).
- Outcome judge: model medium, stance says the task's criteria and the branch files are the truth.
- `outcome show`: trust profile 104 deterministic and 30 uncalibrated criteria. Coverage lists, per final criterion, which unit criteria serve it (many units are missing for most final criteria).

How the engine measures it (OUT-B19, `run-outcome.spec.md` line 148): outcome met rate per version and revision (runs `met` or `met_with_open` over runs that reached the gate, corrected by judge error for judge-graded criteria), escape rate (a `met` run later found wrong, for example by a changes-requested review), unverified share, upstream agreement, sign-off load. A measure with no records reads `unmeasured`, never 0. First-pass yield, cost and time come from the run records and the ledger (PRO-B9 P2, SIL-B5, cost lens).

Which of these a trial can compare between two package versions, today (`trials.py:167-202`): `first_pass_yield`, `gate_pass`, `criterion_met`, `run_cost`, `outcome_met` and `label_agreement` exist as code; for a producer trial the guards sum cost, outcome met, check pass and escapes per arm. Usable now without a judge: `run_cost` and the guard on cost. Everything that reads a verdict of a judge is refused. Escapes and the 10-exit after-release comparison are measured only after a merge (PRP-B9), never inside a trial (escapes inside a trial are only the within-run "back" count, `trials.py:187-197`). The outcome met rate is judge-graded for 2 of 12 final criteria and for most unit criteria; its trust profile says 30 uncalibrated criteria.

### 2.6 Eval material for temperspec (`plugins/temperspec-tgraph/evals/`)

- `checks/`: 170 model-free check cases over 15 unit folders (largest: review_verdict 51, triage 23, plan 15, code 13, discovery 13, expand 12, setup 9). `evals report temperspec`: the ten check suites listed (code, discovery, discovery_short, expand, independent_review, phase, plan, regeneration, setup, triage) are role regression, passed, pass@1 1.00 and pass^k 1.00. Check suites for read_gap (5 cases), read_component (2), outcome (6) are in the folder; the report did not list them (not checked why).
- `calibration/`: 124 judge cases, all `provenance: synthetic`. Only `independent_review` has labelled cases: 50 reviewed with 200 labels (175 MET, 25 UNMET). The labels are on four criteria (`ts-rev-blockers`, `ts-rev-commit`, `ts-rev-form`, `ts-rev-session`), not on the judged criterion `ts-rev-examined`, whose two cases are `candidate` with empty labels (sampled in the case files; inference that no labelled case tests that judge's criterion). All other gates: every case is `candidate` with no labels (code 29, discovery 8, plan 4, phase 4, and so on). The 200 labels were bulk-confirmed (`evals bar` line): a person confirmed them in one act, which is a weak guard against rubber-stamping (inference).
- `cases.json`: 2 workflow cases, described above.
- Step suites (`evals/steps/<unit>/...`, EVS-B10): none. Workflow suites beyond `cases.json` (EVS-B12): none. Bench suites (EVS-B19): none; and a bench compares setups (profile, model, effort), not two package versions (EVS-B19, line 127), so it does not replace a trial.
- Graders: checks are code. Judge cases need a person's labels (the eval skill never writes a gold label). The spec of trial arms (PRP-B18) does not use step cases or check cases at all, only whole-run cases and judge calibration cases (`trials.py:409-492`). No `check`-class patch can be trialled today: a grader trial scores a judge on labelled cases, not a check on its fixtures (inference from `trial_grader`, which calls `cal.score` only).

Could a trial of a small package change be scored now? A prompt change: only on `run_cost` over whole runs, which costs more than the cap allows. A brief change for a judge of `independent_review`: possibly `label_agreement(independent_review)` on 50 cases with real judge calls, but its labels do not cover the judged criterion (inference) so it would not see a change aimed at that criterion. A check change: no trial path; the 170 check cases can score it model-free by hand-run suites (`evals run`), and are regression guards, not a measure of improvement.

What a paired trial still needs: at least 8 non-tied out-of-sample pairs, so about 14 or more cases that exercise the unit; a measure that reads the target failure; a noise floor from `improve aa`; reviewed cases; a cost per arm the cap allows.

## 3. Which of the clusters can be scored

Candidate clusters named by the owner and what scores them:

| Cluster | Unit and kind | Sightings seen | Can eval material score a change? |
|---|---|---|---|
| Reading step, `read_gap judge_blocked:ts-rdg-answers` (issue #382, cluster `94a131ad0e05c795`, 68 runs) | Judge criterion | 1 of 31 judgements (rate row) | Judge-graded target: refused. No labels for the read_gap judge (4 candidate cases). |
| Reading step, `check_fail:read_gap` (issues #647 and #648, check `ts-rdg-cited`) | Deterministic check, same unit | #647: 8 sightings in 7 threads; verdicts show 8 RETRY and 7 PROCEED of 15 | Model-free to grade (a check). 5 check cases exist, but a trial of a prompt change cannot read them. No step cases. |
| `check_fail:expand` (issue #383, cluster `83cffc04c7d6ddce`, 77 runs) | Deterministic checks | Rate row: 2 of 3 runs on the current version | Model-free to grade; 12 check cases; no step cases. |
| `check_fail:phase`, `check_fail:plan`, `check_fail:code` | Deterministic checks | 69, 74, 109 runs | Same pattern. |
| Code judge issues (#432, #433, #434, #493, #518, #546) | Judge criteria in `code` | Several | Judge-graded: refused. 29 code calibration cases, none labelled. |
| `review_repeat:*`, `context_bloat`, `idle_burn` | Session-review observations | Largest scores | No eval can score them; they read agent behaviour inside a session (cost of tokens, turns). Only `run_cost` over whole runs would move (inference). |
| `judge_unread_pass` (independent_review 134 runs, code 46, phase 37) | Judge behaviour | Large | Needs labelled judge cases with a known-bad finding; none carry that label today. |

Best candidate: `check_fail:read_gap` (issues #647 and #648), on the reading step. Reasons:
- The failing criterion `ts-rdg-cited` is a deterministic check, so the target can be graded with no judge.
- The cause analysis on the neighbouring cluster `read_gap judge_blocked:ts-rdg-answers` (analysis recorded 2026-12-03) points at the same step prompt, so one producer prompt change may serve both (inference: I did not read the analysis text into this file; the id is `460817b2afa4`).
- The step is small. The reading step reads one gap and answers, so one step case should cost much less than a whole run (inference; no cost per read_gap session was read, so the per-case cost is unmeasured).
- Ten of the filed issues (#382, #405, #647, #648 and others) touch the reading step: a repeated class.
Second best: `check_fail:expand` (#383), the largest check cluster with a closed twin cluster for the same unit (77 runs), 12 check cases already written. It is a larger step, so each case costs more.

## 4. The gaps, named

Not built (built means code found at the trunk ref): nothing in the proposal and trial design is missing as code; `autonomy.act`, `trials.trial`, `trial_grader`, `open_pr`, `comment_result`, PR-state reads and the post-release comparison all exist (`improve/autonomy.py`, `improve/trials.py`, `cli/improve.py`). They have never run here (0 trials, 0 loop proposals), so they are untested against real use on this machine (inference). Whether they pass end to end I did not run.

Specified but not usable for temperspec:
- Trial targets that need no judge but read a check: `first_pass_yield(unit)` is open only for a unit with no judge. A first-try check pass of a judged unit (checks run before the judge) is model-free but not offered (inference from `trials.py:337-355`; `measures` already records `check_pass`, but only as a guard).
- Step-level trials. EVS-B10 specifies one step as its own workflow on a fixed input with `k` repetitions, but PRP-B18 arms run whole workflows.

Not specified at all (as far as I found; I grepped the proposals, trial-targets, eval-suites and cause-analysis specs):
- A trial arm that runs a step case suite on a patched package and reads the first-try check result.
- A trial or label route for a `check`-class patch (grader side) that uses check fixtures.
- The loop starting a cause analysis on its own before it proposes (CAN-B1 says a person starts it).
- Any measure of "judge read before it passed" that a trial can compare, though the loop files it as a finding (`judge_unread_pass`).

## 5. Smallest end-to-end demonstration

Goal: one cluster, turned by the loop into a proposal, tried on cases, with a verdict, no person writing the fix.

Cluster: `check_fail:read_gap` (issues #647, #648). Change class expected: `prompt` of the reading step (producer side). Target proposed: first-try pass of `ts-rdg-cited` on step cases of the read_gap unit.

Verbs, in order, with cost caps. Items marked NEW do not exist yet. No cost is a measurement unless said.
1. `improve backlog temperspec` (read-only; confirms the cluster id of `check_fail:read_gap`, autonomy and caps). Free.
2. `improve analyse temperspec <cluster> --executor <name>` (one read-only model session; spend capped by CAN-B26; the real cost of the three earlier analyses was not read). Expected: a recorded cause with one to three candidates, every citation checked.
3. NEW: write about 14 step cases for `read_gap` (inputs a fixed gap and a fixed workspace, assertion the check passes at attempt 1) under `evals/steps/read_gap/`, reviewed by a person. Prove their value first with `improve aa` on the NEW step runner: cost unmeasured, expected small.
4. `improve propose temperspec <cluster>` (one proposer session plus one judge session, 0.4 to 2.2 USD from the five earlier attempts). Expected: a drafted prompt-class proposal, or a refusal (`judge_not_met`, `literal`, `empty_patch` happened in 4 of 5).
5. NEW: `improve trial <proposal> --target check_first_try(read_gap) --cap <usd>` over step cases, both arms, k at least 1. Expected: pairs, a noise floor, a decision. Cap suggestion: a few tens of USD until per-case cost is measured (inference; no figure).
6. `improve open <proposal>` or the loop on `shown_better`: a draft pull request with `Closes #647` and `#648`. Person merges. After 10 real exits the engine records `held_after_release` or `regressed_after_release` (PRP-B9).
7. For "by itself": set mode `stable` and autonomy `trial` for the workflow so `autonomy.act` runs steps 4 to 6 after a run that touches the cluster (owner decision, section 6d).

Blockers, with size:
- Switch on: autonomy `trial` and mode `stable` (setting, S). Stable mode has the side effects of 2.3 item 4, so the owner should decide whether to switch mode for the whole workflow or to allow loop proposals in dev mode (the latter is a spec change to PRP-B23, M).
- Eval material: 14 reviewed step cases for read_gap with workspace fixtures and assertions (M, a person's review is the bottleneck); an A/A run to get the noise floor.
- Engine: a trial that runs step cases per arm (L: spec PRP-B18 variation plus use of EVS-B10 runner), and a target for first-try check pass (S to M, spec TGT plus `measures`).
- Not specified: none of the above has a spec for step arms; so a spec first.
- Cost of a cheaper alternative: run the full two-case `cases.json` on whole runs: refused for the reasons in 2.4.

## 6. Ordered work list

(a) Switch-on and operation
1. Run `improve aa` on whole runs for two cases to learn the noise floor and the per-run cost of an arm. Need: a real figure for cost and noise. Side: operation. Size S (about 40 USD, inference). Unblocks: every sizing below.
2. Re-run `improve analyse` on the top three check clusters (read_gap, expand, phase) and record the causes. Side: operation. S. Unblocks: proposer briefs (PBR) and the choice of candidate.
3. Re-run `improve propose` on the read_gap cluster once the package digest is current. Side: operation. S. Unblocks: a drafted proposal to try.
4. Declare `improvement.autonomy` (package `tempergraph.json`) and decide the mode. Side: package, owner decision. S. Unblocks: loop proposals.

(b) Eval material
5. Write and review about 14 step cases for `read_gap` (inputs, workspace, check assertion, covered true). Side: package. M. Unblocks: a cheap paired trial (item 9).
6. Write the same for `expand` (about 14 cases) after read_gap works. Side: package. M.
7. Label the judged criteria of one gate (20 known-bad findings needed per gate, ADR `judges-accepted-on-labelled-error-rates`) so one judge can reach `reliable` and `accepted`. Side: package and a person's time. L. Unblocks: judge-graded targets (first-pass yield on judged units, outcome met).
8. Extend `cases.json` to 14 or more reviewed whole-run cases with bases and answers. Side: package. L (each is run at 19 to 37 USD to validate; inference). Unblocks: whole-run trials and the outcome-level measure.

(c) Engine capabilities
9. Step-level trial arms (run EVS-B10 step cases for arm A and arm B, patched package copy) and a target `check_first_try(unit)`. Side: engine, spec first. L. Unblocks: model-free, cheap trials for every check cluster.
10. Allow `criterion_met` and `gate_pass` on criteria verified by a check to be model-free (do not mark them judge-graded). Side: engine, TGT amendment. S to M. Unblocks: check-criterion targets even on whole-run trials.
11. Align the case gate in code with PRP-B17 (authored cases need `reviewed_by` too, or amend the spec). Side: engine. S. Unblocks: no accidental trial on unreviewed cases.
12. A trial route for `check`-class patches that scores checks on check fixtures plus guards. Side: engine, spec first. M. Unblocks: changes to checks without weakening.
13. Let `autonomy.act` start a cause analysis before it proposes, when none is recorded. Side: engine, spec change (CAN-B1 says a person starts it). S. Unblocks: better proposals (inference).
14. A trial measure for "judge read what it graded" (for `judge_unread_pass` clusters), from session digests. Side: engine plus calibration cases with known-bad findings. L. Unblocks: loop on the judge-quality clusters.

(d) Decisions only the owner can make
15. Autonomy `propose` or `trial` for temperspec (`improvement.autonomy`), which lets the loop push a branch and open draft pull requests from this account without a person asking each time (PRP-B8, PRP-B23, SIL-B57 notices).
16. Mode `stable` for temperspec, or an amendment to PRP-B23 so the loop may propose in dev mode. Reserved today by PRP-B23 ("propose nothing in dev mode").
17. Spend: `improvement.trial_cap_usd`, `improvement.monthly_trial_cap_usd`, `daily_cap_usd` (defaults 200, 500, 50 USD), and the quality-over-cost rule in memory (the owner's note of 2026-12-13) which says caps are not a reason to cut verification.
18. Whether a person's bulk confirmation of labels is acceptable as the gold for judge acceptance (the 200 labels were bulk-confirmed).
19. Whether the loop may weaken nothing, ever (PRP-B2 reserves weakening to a person): confirm that remains.

## 7. Risks and what already guards them

| Risk | Already guarded by | Not guarded |
|---|---|---|
| The loop optimises a proxy, not the value outcome (fewer pauses by weaker checks; lower cost by thinner work) | One side per proposal, grader and producer apart (PRP-B1); weakening refused from a non-person (PRP-B2, classes computed by the engine from parsed meaning, PRP-B14); guards on cost, outcome met, check pass and escapes (PRP-B18); after-release comparison with reopening (PRP-B9, B29); `run_cost` is the only open target and falls when work is cut | `run_cost` as the default producer target rewards cheaper work, not better work. A prompt that makes the step shorter would show `shown_better` on cost. The outcome-met guard is judge-graded for most criteria and the judges are unscored. Guards need 8 pairs to mean anything. A proxy such as first-try check pass is exactly "fewer pauses"; it must be guarded by outcome met on whole runs, which no step trial reads (inference) |
| Trials on too few cases | `too_few_pairs` under 8 non-tied pairs; in-sample cases uncounted (PRP-B17, B19); `noisy_case_set` above 0.5 noise (PRP-B19); the ADR admits small effects mostly end `not_shown` | The code accepts unreviewed authored cases (`trials.py:73`); only 2 cases exist; the noise floor is `unknown` today; a case that pauses counts as a tie, so a workflow that often pauses yields few pairs |
| Judges that grade without reading | The loop already files `judge_unread_pass` and `review_repeat:judge_unread` as findings (clusters of 134, 68, 65 runs); judge acceptance needs catch and clean rates on labelled gold with lower bounds (ADR `judges-accepted-on-labelled-error-rates`); a judge-graded target is refused unless the judge is reliable and accepted (TGT-B1) | No judge is accepted, so no judge-graded measure is usable; the one labelled gate has labels on check criteria; labels are synthetic, bulk-confirmed. A step target that depends on no judge avoids this, but then does not measure the judged criteria (the code-judge clusters) at all |
| Cost | Per-trial 200 USD, monthly 500 USD, daily 50 USD (stable only), `min_room_usd` 5; one proposal per workflow per day; trial refused before spend when a gate fails (PRP-B7, B20); loop spend shown in the report | A whole-run trial needs about 520 USD for 14 cases, above the per-trial cap, so the cap does not guard; it prevents a verdict. Dev mode has no daily limit (SIL-B20). The loop's own reading already cost 451 USD of children spend for 51 issues and 0 shown-better changes (loop report), which is the strongest cost signal in this document |
| Data and review fatigue | Draft pull request only, never a merge; the trial report separates in-sample pairs, noise floor and guard margins (ADR risk note); one comment per issue | Precision of filed issues is 4 percent (2 of 50 with a fix); a person reads many issues; a proposal backlog could add to that |
| Gaming through the evals | PCI-B7 refuses a patch from a non-person that edits cases or labels (`evals_touched`); proposer runs only in the package | Case material is written by the same project that owns the workflow; there is no outside holdout (inference) |

## 8. Not tried, and what I could not verify

- `promote-check --to ...`: its help does not say that it only reads (it has a `--stamp` option), so I did not run it.
- `improve rates`, `improve show` on each record, `improve reports`, `improve outbox list`, `labels queue`: not run (not needed for the answers above).
- `config show` does not print improvement mode or autonomy rows, so both settings are read from the manifest, the code and an issue's environment block, not from a verb that prints them.
- I did not run any trial, A/A run or proposer, and I did not read the text of any cause analysis or proposal.
- Costs marked inference were not measured here. No per-case cost of a step case exists because no step case exists.
