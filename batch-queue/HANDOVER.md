# Hand-over for a fresh orchestrator session (2026-12-01)

Start a new session per batch: the context stays small and the plugin skills load only at session start.

## First steps

1. Read this file, then the top section of `batch-queue/NEXT-ORDER.md`.
2. Check that the skills `tempergraph:operate`, `tempergraph:run` and `tempergraph:troubleshoot` are listed. If not, stop and tell the owner.
3. Run the stop report on both live threads: `why.sh temperspec/i189b`, `why.sh temperspec/i304`.
4. Invoke the `tempergraph:operate` skill before answering any pause.

## State on 2026-12-01

- `main` at `508dbbdd`: pull request #298 merged by the owner; tags and releases exist for engine 0.6.0 and temperspec-tgraph 0.5.0.
- Trunk `dbr0vskyi/trunk` at `b02c34c8` = `main` + restored `batch-queue/` + merged `i306a` (#306; engine 0.6.1, unreleased).
- Installed engine: 0.6.1, digest `0cf2236c9b6a`.
- Stage 7: no pull request is open. Open it as a draft when the first run lands.
- The trunk's copy of `batch-queue/` is older than branch `dbr0vskyi/batch-queue`: refresh it from this branch at the next landing.

## Live runs

Read with `tempergraph status temperspec/<id>` at 2026-12-01T10:59Z:

| Thread | Issue | State | Unit | Cost | Sessions |
|---|---|---|---|---|---|
| `temperspec/i189b` | #189, claimed | running | `discovery` (visit 1) | 3.50 USD | 24 |
| `temperspec/i304` | #304, claimed | running | `discovery` (visit 1) | 3.48 USD | 13 |

- `i304` started on the quick path, left it on the 200-line total and is on the standard path. Two standard-size runs are side by side, so expect commands killed at the suite time limit; answer per the policy below.
- Both were launched with `--worktree --worktree-base head --carry --as-agent --set run.attempt_cap=30 --set settings.delivery=push`.

## Operating loop

The tools are in the tools folder `tg-runs`, outside the repository. `OPERATING.md` there is the one-page loop with the answer policy table.

| Step | Tool | What it does |
|---|---|---|
| Start | `launch.sh <name> <tempergraph args>` | Detached start, after `tempergraph run <workflow> --check …` passed |
| Wait | `waitany.sh <thread>…` | Waits again on a timeout; prints the stop report of each stopped thread |
| Why | `why.sh <thread>` | The stop report, about 15 lines |
| After | `after.sh <thread>` | The post-run digest |
| Land | `land.sh <thread>` | Mechanical landing: prints a plan unless `--apply`. Never applied yet: the first use needs care |
| Issue | `claim.sh`, `release.sh` | Assignment per `CONTRIBUTING.md`: claim at start, release at landing |

- Prefer engine verbs over reading run files: `status --detail --unit <unit>`, `logs --kind check --session <unit>.<attempt>`, `improve review show`, `facts`.
- Every resume carries `--reason` and `--as-agent`; feedback goes through `--feedback-file`.
- A request file must be inside the workspace: `batch-queue/tasks/<id>.md` (#314).

## Standing answer policy (from 90 past pauses)

| Pause | Answer | Reason |
|---|---|---|
| Owner input, every question with a default | proceed with the defaults | `request` |
| `tool_access` | retry, feedback naming a path inside the workspace | `environment` |
| Review loop budget | `back:code` | `plan` |
| `unresolved_gap` | proceed, unless a blocker names a fix | `judge_error` or `plan` |
| `retry_budget` at code | proceed only if the failures are environmental | `environment` |
| `environmental`, `blocked` | case by case: read the failed ids | by cause |

## After each run

1. `after.sh <thread>`.
2. Compare what the loop recorded with what went wrong (pauses, retries, merge-time fixes, cost by unit) and report "saw vs missed".
3. Land with the review fixes (never a hand merge without the review, #315, #322).
4. `release.sh`.
5. Reinstall the tools: `plugins/tempergraph/bin/tempergraph update --json`, then `workflows register`.
6. Prune the worktree.

## Queue order

After the live pair:

1. `i300` (#300, P0 security) beside `i307a` (#307).
2. Suite reuse, after `i189b` lands: draft `r3-suite-reuse.md`; the preview slice of #189 is drafted first.
3. `i303`.
4. `i301a`.
5. `i283`.
6. `i228a`.
7. `i83b`, `i83c`.
8. Lane work, in this order: `r6-lane-setting.md` (#318), `r4-code-mode.md` (#317), `r2-quick-limits.md`, `r5-quick-escalation.md` (#83), `r1-discovery.md` (#316).
9. `i296`, `i256`, `i211a`, `i280`, `i203b`, `i282`, `i255b`, `i196c`.

Operator-side engine drafts: `o1-stop-document.md` (#319), `o2-wait-for-agents.md` (#320), `o3-detach.md` (#321), `o4-operate-skill.md`.

To draft:

- #134, discovery form retries: 86 USD of history, worth more than all lane changes.
- #312 with suite reuse.
- #287.
- #314.
- `i295b` rework.
- #302.
- #278 slice 2.
- An issue for `status` and `attention` writing and spending for a lost runner, against CLI-B12.

Shared-file limits per request: `batch-queue/NEXT-ORDER.md` ("Must not run beside").

## Rules

1. The orchestrator delegates (runs or sub-agents) and never edits inline.
2. Two runs at most. The rule is one standard-lane run plus one quick-lane run until `i189b` lands (the live pair became two standard runs when `i304` left the quick path); after that, two standard runs that share no files.
3. Request criteria state the need and observable behaviour; a design goes under "Proposed design (not binding)".
4. Requests are small: aim for quick-lane size (5 criteria or fewer) where the work allows. Only 1 of 16 ready requests is quick-eligible.
5. A draft marked "DRAFT" waits on owner decisions and is not launched.
6. Never hand-merge a stopped run without the review (#315, #322).
7. Change-note ids and versions are assigned at merge.
8. `batch-queue/` is removed from the trunk before a stage pull request merges and restored after.
9. The permission system refuses `gh pr ready` and `gh pr merge` from the agent: prepare the pull request and ask the owner to merge.
10. The filing hold of the loop stays. Never restore the held outbox files.
11. GitHub privacy: ids, enums, numbers, commit hashes, repository paths, tool names and versions only. No home paths, user names, prompt text, model output or tokens.
12. Loop check after each run: what the loop saw against what it missed.

## Open owner decisions

| Decision | Blocks |
|---|---|
| Build for 2 to 4 qualifying runs, widen, or drop; may a non-discovery step write behaviours, given decision record `short-discovery-visit` | #316, `r1-discovery.md` |
| The goal: fewer pauses or lower cost | #317, `r4-code-mode.md` |
| Fall back or stop when quick is refused; the setting's values | #318, `r6-lane-setting.md` |
| Paths outside the reuse key widen decision record `a-stored-command-run-is-keyed-on-the-trees-content`; preview slice first | `r3-suite-reuse.md`, #189, #312 |
| Quick-lane limit numbers and timing | `r2-quick-limits.md`, `r5-quick-escalation.md` (#83) |
| Carry-forward may skip discovery | `r1-discovery.md` (#316) |
| Cost signal: thresholds (ratio, floor, amount per retry or trip back) | `i277c-cost-signal.md` (#277) |
| Cost signal: comparison base (same route or all runs), window, minimum sample (5 or 8) | `i277c-cost-signal.md` |
| Cost signal: money, time or both; a finding per costly retry or a window figure | `i277c-cost-signal.md` |
| Cost signal: may the findings file; do they feed the backlog rank | `i277c-cost-signal.md`, `i280` |
| `status` shows every declared setting and the finalizer result at every outcome | `i295b` |
| The reach of the friction judge | `i300` |
| The disposition of proposal `c5cd99849caf` | #279 |
| The text fields of the stats branch | the stats branch |
| Suspected duplicates: #114, #117, #156, #166, #79, #129; and #173, #39 | issue hygiene |
| Closing #271 and #281 | issue hygiene |

## Pointers

- Tools folder: research notes `research/r1` to `r6`, `lane-analysis-2026-12-01.txt`, `orchestrator-usage-2026-12-01.txt`.
- Issues filed on 2026-11-30 and 2026-12-01: #306 to #322.
- Evidence added on 2026-12-01 to #83, #189, #255, #257, #272.
