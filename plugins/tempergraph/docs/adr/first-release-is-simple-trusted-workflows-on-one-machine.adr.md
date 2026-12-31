# The first release is simple, trusted workflows on one machine, with their creation and full observability

Stands beside [`the-loop-has-no-built-in-limit-on-its-work`](the-loop-has-no-built-in-limit-on-its-work.adr.md): the daily and trial caps it names as a mitigation are settings with no default; the scope of the first release stands.

| | |
|---|---|
| Status | proposed |
| Date | 2026-11-20 |
| Authors | Claude (design session for the owner) |
| Superseded in part by | [ADR `release-two-adds-upgrade-ladders-judge-risk-and-complexity-routing`](release-two-adds-upgrade-ladders-judge-risk-and-complexity-routing.adr.md): the release 2 and 3 rows (upgrade moves to release 2; ladders, judge by risk, complexity routing and the promotion spec join release 2) |
| Supersedes | — (answers research `design-gap-review` G4 and U3; keeps accepted [ADR `own-observability-first-export-deferred`](own-observability-first-export-deferred.adr.md) and [ADR `take-script-steps-attention-and-composition-from-archon`](take-script-steps-attention-and-composition-from-archon.adr.md)) |

## Context

The set designs everything at once: 62 specs, four executors, eleven unit kinds, orchestration, self-improvement, evals, update and upgrade. No document said what the first release holds, so the first plan had no boundary ([G4](../research/design-gap-review.rsrch.md)). On 2026-11-20 the owner asked for the feature set "needed for simple workflows and for their creation", including "all the crucial observability, reporting features and others", with "different advanced types of node and orchestration" later. The owner had already accepted that the local store, observer events, detail document, monitor and directory sink with its home fleet copy ship in the first release ([ADR `own-observability-first-export-deferred`](own-observability-first-export-deferred.adr.md)). Readiness is in [research `implementation-readiness`](../research/implementation-readiness.rsrch.md).

## Decision

We will cut the work into three releases and commit only to the first. **Release 1** is done when a person can **author** a simple workflow through the authoring skill, **run** it on their machine, **see** everything it did, what it cost and who touched it, and **trust** its result because every gate's check, independent judge and engine verdict hold as specified, and **improve** it, because every run feeds the self-improvement loop, which files findings, grades its judges and proposes measured changes that a person merges. The owner moved the loop into release 1 on 2026-11-20. Releases 2 and 3 are a forecast, reordered freely.

A **simple workflow** is: model steps and script steps in order, routes and switches on step values, trips back, checks with an engine command runner, independent judges, pauses for a person (escalation, spent budget, approval, tool access), retry and resume with feedback and rulings, rewinds and reruns, settings overrides and profiles, and a finalizer.

| Capability (owner spec) | Release | Reason |
|---|---|---|
| Workflow model and validation, contracts, prompt rendering, step values ([WFM](../specs/workflow-model.spec.md), [CON](../specs/contracts.spec.md), [PRM](../specs/prompt-rendering.spec.md), [VAL](../specs/step-values-and-template-keys.spec.md)) | 1 | The definition every other part reads |
| Compiler: four nodes per unit, order, route, switch, back-edge, finalizer ([CMP](../specs/compiler-and-flow.spec.md)) | 1 | "Lightly branching" needs no more |
| Check contract and command runner ([CHK](../specs/check-contract-and-command-runs.spec.md)), judge and verdict ([JDG](../specs/judge-and-verdict.spec.md)), independence guard ([GRD](../specs/independence-guard.spec.md)) | 1 | The product's core: deterministic first, independent judge second, verdict by rule |
| Gate and human node: escalation, budget, approval and tool-access pauses ([HUM](../specs/gate-and-human.spec.md)); budgets and failures ([BUD](../specs/budgets-and-failures.spec.md)) | 1 | Bounded retries, trips back and pauses are the trust model |
| Script units and hybrid `before`/`after` scripts ([SCR](../specs/script-units-and-hybrid-steps.spec.md)); finalizer ([FIN](../specs/finalizer-contract.spec.md)) | 1 | Accepted in ADR `take-script-steps-attention-and-composition-from-archon`; non-model work belongs in scripts |
| Durability, resume, status, wait, alias ([DUR](../specs/durability-and-resume.spec.md)); workspace in place and one engine worktree ([WSP](../specs/workspace-and-concurrency.spec.md)); security ([SEC](../specs/security.spec.md)) | 1 | Runs that survive pauses, on a safe launch surface |
| Worktree mode, release-1 part of [WTR](../specs/worktree-mode.spec.md) (its §5 split): `run.workspace` `auto`/`worktree`/`in_place`, sibling root, head base, ref-safe names, start, resume and re-attach, executor pointing with `EnterWorktree`/`ExitWorktree` disallowed, `worktree list` and `worktree path` | 1 | One engine worktree per run is the simple-workflow default for code changes |
| Worktree mode, rest of [WTR](../specs/worktree-mode.spec.md): `in_repo` and `path:` roots, `default_branch` and `ref:` bases, cleanup `on_finish`, `prune --apply`, the foreign-worktree scan, `.worktreeinclude`; writer, slot and item worktrees with the units that need them | 2 (writer, slot, item: 3) | Housekeeping and variants on top of the release-1 worktree |
| Executor interface, launcher, preflight, conformance suite; the `claude` executor ([EXI](../specs/executor-interface.spec.md), [ECC](../specs/executor-claude-code.spec.md)) | 1 | One executor, [ADR `first-release-ships-the-claude-executor-only`](first-release-ships-the-claude-executor-only.adr.md) |
| Run settings, layers, files, profiles, tool grants, `config` ([RST](../specs/run-settings-and-overrides.spec.md)); feedback, rulings, rewind, rerun ([RRN](../specs/reruns-and-feedback.spec.md)) | 1 | Asked for by the owner in PR 11; resume with feedback is a simple-workflow need |
| Run log, cost, live progress, reports, monthly stats ([OBS](../specs/observability-and-cost.spec.md)); run events, activity journal, `events` ([EVT](../specs/run-events.spec.md)); detail document ([RDD](../specs/run-detail-document.spec.md)); `stop` ([RCT](../specs/run-control.spec.md)); local store and `logs`, `store` ([LOS](../specs/local-observability-store.spec.md)); `attention` ([CLI-B6](../specs/engine-cli.spec.md)) | 1 | "See what happened": the crucial observability and reporting |
| Machine index, directory sink, home fleet copy, `stats --source/--live/--projection` ([CST](../specs/central-run-stats.spec.md)); the monitor plugin ([monitor set](../../../tempergraph-monitor/docs/specs/overview.spec.md)) without orchestration views | 1 | Accepted for the first release in ADR `own-observability-first-export-deferred`; built last in the release, on settled documents |
| Caller provenance ([PRV](../specs/caller-provenance.spec.md)), supervision record and level, `report --supervision` ([SUP](../specs/supervision-metrics.spec.md) but §2.7), supervision cost with the Claude Code host hooks ([SCO](../specs/supervision-cost.spec.md)) | 1 | OVR-B19 is cheapest built in; "who decided" is part of trusting a result |
| Run-store fields and analyses of the improvement loop, `report --loop` ([IMD](../specs/improvement-data.spec.md)); the ledger writer; labels, judge reliability grades, labelling queue, binding-shift watch, `label` and `labels queue` ([FBK](../specs/feedback-and-judge-reliability.spec.md) but harvest) | 1 | The loop's ground truth; data recorded from the first run |
| Self-improvement loop in dev and stable mode: records on every exit, the four lenses, fault sides, filing with de-duplication and the pattern rule, dry run, measurement ([SIL](../specs/self-improvement.spec.md)); proposals, change classes, case sets, paired trials, the proposer workflow, `improve` verbs, draft pull requests, never a merge ([PRP](../specs/improvement-proposals.spec.md)); lessons ([LSN](../specs/workflow-lessons.spec.md)); outcome proposals | 1 | Owner, 2026-11-20. Trust in what it files comes from FBK grades and JCL scores built alongside it; it never merges (PRP-AC2) |
| Judge calibration: gold case sets, variants, score, bar, acceptance state, `evals score\|bar\|label` ([JCL](../specs/judge-calibration.spec.md)); corrected outcome rates; stable mode (LIF-B6) | 1 | The loop files outcome findings only for calibrated judges (SIL-B7) and the quality lens only for reliable ones (FBK-B5); without them the loop would only record |
| First install, shim, workflow registry ([UPD-B18, UPD-B19, UPD-B20 to UPD-B24](../specs/engine-update.spec.md)); workflow version, digest, release record and stamp ([VER](../specs/version-metadata.spec.md), stamp by `upgrade --check --stamp` (alias `upgrade-check --stamp`) over an empty changelog) | 1 | A workflow must install, register and be stamped |
| Diagram model and `graph`, deterministic scenarios, prompt lint, structural judge readiness report, executor compatibility table ([LIF](../specs/lifecycle-and-evals.spec.md)) | 1 | The creation path's verify step |
| `audit` definition and host layers ([AUD](../specs/workflow-audit.spec.md), their rules in [ARC](../specs/audit-rule-catalog.spec.md)), prompt audit ([PRA](../specs/prompt-audit.spec.md)) | 1 | The authoring skill runs them before the first run |
| Skills: run driver, authoring, project bootstrap, troubleshooter, install ([SHL](../specs/plugin-shell.spec.md), [LSK](../specs/lifecycle-skills.spec.md) install part) | 1 | "Their creation" and driving runs from a conversation |
| Workflow package: plugin, Python and docs halves, manifest, typed builders, `--plugin-dir` on step sessions, minimal package ([PKG](../specs/workflow-package.spec.md)) | 1 | The unit a person authors, installs and runs; builders for kinds not in the release are refused with `not_in_release` |
| Authoring: `author` verbs, backwards interview, verification classification, criteria lint, authoring record, revise mode, `author verify` with a capped trial ([AUT](../specs/workflow-authoring.spec.md), [ADR `judged-criteria-carry-a-scale-and-authoring-guides-to-clarity`](../adr/judged-criteria-carry-a-scale-and-authoring-guides-to-clarity.adr.md)) | 1 | The creation half the owner named |
| Run outcome: `outcome.json`, scoring scales, trust and coverage, final outcome gate, sign-off criteria, outcome record, `outcome show` and `outcome candidates` ([OUT](../specs/run-outcome.spec.md)); outcome proposals from the loop | 1 | A run must say whether it met the person's definition of good, and the loop proposes revisions to it |
| Blueprint check, draw and compare, literal check, scaffold with `--update`, generated tests ([SCF](../specs/blueprint-and-scaffold.spec.md)) | 1 | Turns an authoring record into a package that validates before any spend |
| Eval suites ([EVS](../specs/eval-suites.spec.md)), live scoring, harvest and replay, the eval skill | 2 | Builds on release 1's calibration and labels; a precondition of promotion |
| Promotion from local to pipeline ([ADR `graduate-a-workflow-from-local-to-pipeline-by-measured-criteria`](graduate-a-workflow-from-local-to-pipeline-by-measured-criteria.adr.md), [SUP-B17](../specs/supervision-metrics.spec.md), `promote-check`, still unspecified), run in the pipeline on `claude` | 2 | The pipeline is where a calibrated workflow goes; the CI executor `agent-sdk` waits with the other executors ([ADR `first-release-ships-the-claude-executor-only`](first-release-ships-the-claude-executor-only.adr.md)) |
| `update`, rollback, run and store migration, changelog and transforms, the update skill ([UPD](../specs/engine-update.spec.md), [MIG](../specs/state-and-run-migration.spec.md), [VER](../specs/version-metadata.spec.md), [LSK](../specs/lifecycle-skills.spec.md)) | 2 | First needed when a second release exists; release 1 already writes the layout and format versions they read |
| Audit history layer, history rules and tool surface audit ([AUD](../specs/workflow-audit.spec.md), [ARC](../specs/audit-rule-catalog.spec.md), [TSA](../specs/tool-surface-audit.spec.md)) | 2 | Need a run history to be worth reading |
| Ask unit, event waits, breakpoints, deadlines, fallback target ([ASK](../specs/ask-unit.spec.md), [HUM](../specs/gate-and-human.spec.md), [FLX](../specs/flow-extensions.spec.md)); parallel read-only branches; sequential map ([MAP](../specs/map-unit.spec.md)); measured switches ([SWM](../specs/measured-switches.spec.md)); script cache; `self-check` ([CHK-B17](../specs/check-contract-and-command-runs.spec.md)); sampled audit judge (JDG-B7); judge MCP views through the filtering proxy | 2 | Additive on the four-node unit; a release 1 workflow is expressible without them (a declared input on resume replaces an ask) |
| Lifecycle hooks, in-process observers and the wider hook events ([HOK-B1 to HOK-B6](../specs/lifecycle-hooks.spec.md), [EVT-B22, EVT-B23, EVT-B24](../specs/run-events.spec.md)) | 2 | Integration points for notifiers and trackers; the monitor covers the person in release 1 |
| State root outside git (research `design-gap-review` G9); Windows | 2 | Release 1 is git repositories on macOS and Linux |
| Scheduled runs, the slice of [SCH](../research/rationale-carried-from-the-engine-specs.rsrch.md) (with spec `schedule-ticks-and-unattended-fires` TCK and OVR-B20): `once` and calendar `recur` for workflow targets, `catch_up: latest\|none`, `overlap: skip`, both caps, every `schedule` verb but `export`, the portable loop with the `host` adapter | 2 | Unattended runs need required cost caps, `attention` and caller provenance live first; the `scheduler` caller kind builds on PRV |
| Scheduling, rest of [SCH](../specs/schedules.spec.md): the `os` adapter, orchestration and program targets, `catch_up: all`, `overlap: queue\|parallel`, `cron` input, pipeline export | 3 | Follow orchestration and the pipeline |
| Orchestration, orchestrator skill, batch ([ORC](../specs/orchestration.spec.md), [OSK](../specs/orchestrator-skill.spec.md)) | 3 | The owner's "orchestration later" |
| Council, contest, writer branches, parallel map, sub-workflows and mapped sub-workflows, selective parallel ([CNL](../specs/council-unit.spec.md), [CTS](../specs/contest-unit.spec.md), [FLX](../specs/flow-extensions.spec.md)) | 3 | The owner's "advanced node types later" |
| `agent-sdk`, `messages-api` with the tool host, `antigravity` ([EAS](../specs/executor-agent-sdk.spec.md), [EMA](../specs/executor-messages-api.spec.md), [THS](../specs/tool-host.spec.md), [EAG](../specs/executor-antigravity.spec.md)) | 3 | Postponed by the owner on 2026-11-20 ([ADR `first-release-ships-the-claude-executor-only`](first-release-ships-the-claude-executor-only.adr.md)) |
| Workflow upgrade and the built-in upgrade workflow, upgrade skill ([WUP](../specs/workflow-upgrade.spec.md), [UWF](../specs/upgrade-workflow.spec.md)) | 3 | Needed at the first breaking release; until then pins keep workflows working |
| OTLP export ([TEL](../specs/telemetry-export.spec.md)); remote MCP in steps; a step sandbox profile (research `design-gap-review` G10); a committed team settings layer | unscheduled | Deferred by ADR `own-observability-first-export-deferred` and ADR `scope-of-planned-work`, or not yet designed |

A unit kind, flow primitive or field the running release does not build is refused at validation with finding `not_in_release` ([WFM-B8, WFM-B9, WFM-B10, WFM-B11](../specs/workflow-model.spec.md)), never ignored, so a workflow written for a later release fails before spend. The item-by-item list of what release 1 includes and excludes is §1.3 of the [first-release plan](../plans/first-release.plan.md).

## Options considered

| Option | Pros | Cons |
|---|---|---|
| research `design-gap-review`'s three cuts (cut 1: `claude`, step and route, pauses, check and judge, SQLite, run log, cost, five verbs) | Smallest first build | Leaves out settings, reruns, supervision, the monitor and the creation path the owner now asks for; contradicts accepted ADR `own-observability-first-export-deferred` |
| **Simple trusted workflows plus creation plus full local observability (chosen)** | Matches the owner's ask and ADR `own-observability-first-export-deferred`; one coherent end-to-end story; data for later releases recorded from day one | A larger first release; the monitor and sinks are the first to move if it must shrink |
| Build everything designed | No scoping | No boundary, the failure research `design-gap-review` G4 named; unmeasured judges behind orchestration |

## Decision rationale

| Criterion | research `design-gap-review` cut 1 | Chosen | Everything |
|---|---|---|---|
| Owner's ask (simple workflows, creation, crucial observability) | partly | yes | yes |
| Agrees with accepted ADR `own-observability-first-export-deferred` and ADR `take-script-steps-attention-and-composition-from-archon` | no | yes | yes |
| Buildable end to end, then provable live | yes | yes | no |
| Records the data later releases need from the first run | no | yes | yes |
| Puts unmeasured judges in charge of autonomous work | no | no (the loop files outcome and quality findings only for calibrated, reliable judges, and never merges) | yes |

## Consequences

- Positive: one story to prove live (author, run, see, trust); every later release adds kinds, executors or loops to a core that does not change shape.
- Negative: no orchestration or second executor for a while; the "four executors" requirement is met at release 3 ([ADR `first-release-ships-the-claude-executor-only`](first-release-ships-the-claude-executor-only.adr.md)).
- Risk: release 1 is still large. Mitigation: the plan orders tracks so the core is usable before the monitor and sinks are built; if the release must shrink, those two move to release 2, which is the owner's call because ADR `own-observability-first-export-deferred` is accepted.
- Risk: the loop spends on judges after every run in dev mode and files issues outside the project. Mitigation: its judges run under the stable-mode daily cap and a per-trial and monthly trial cap; filing is to the repositories the workflow and engine declare, `--dry-run` files nothing, and the default autonomy is `file`, never `trial`.
- Risk: release 1 grows by a loop. Mitigation: the loop is its own track after the core; if the release must shrink, the monitor and sinks move first, then trials, keeping records, lenses and filing.

## Assumptions

| # | Assumption | Where it matters |
|---|---|---|
| S1 | "Simple workflows" are linear or lightly branching runs of model and script steps as defined above; "advanced node types" are council, contest, map, parallel, sub-workflow and the flow extensions. | The sort table |
| S2 | "Crucial observability" covers everything ADR `own-observability-first-export-deferred` names plus supervision; long-range analytics stay in `stats` and `report`. | Release 1 rows |
| S3 | The first release targets git repositories on macOS and Linux (research `design-gap-review` U3). | WSP, RCT, CHK-AC2's Windows half |
| S4 | In release 1 a trial runs its cases one at a time as engine child runs in their own worktrees at each case's base, not as a `batch` (a one-node orchestration, release 3); this needs the `ref:` worktree base, so that part of WTR moves into release 1. | PRP-B18, PRP-B19, PRP-B20, WTR |
| S5 | Filing issues and opening draft pull requests uses the code host the workflow's and the engine's repositories live on; release 1 supports GitHub through the person's own `gh` sign-in. | SIL, PRP-B8 |

## Revisit when

The owner trims or widens release 1, or release 1 is live-proven and release 2 is planned.
