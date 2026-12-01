# Hand-over for a fresh orchestrator session (2026-12-01)

Start a new session per batch: the context stays small and the plugin skills load only at session start.

## First steps

1. Read this file, then the top section of `batch-queue/NEXT-ORDER.md`.
2. Check that the skills `tempergraph:operate`, `tempergraph:run` and `tempergraph:troubleshoot` are listed. If not, stop and tell the owner.
3. Run the stop report on the live thread: `why.sh temperspec/i189b`. `temperspec/i304` has finished and is next to land (`after.sh temperspec/i304`).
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
| `temperspec/i304` | #304, claimed | finished, pushed, not landed | | 18.53 USD | 33 |

- `i304` finished at 18.53 USD with no pause: it started on the quick path, left it on the 200-line total after 1.66 USD of code, and went through discovery (11.76 USD, 2 retries), one return from code to plan and one from the review to code. Its branch is pushed and not landed: it is next to land (with the review, never by hand). Evidence and what it changes for the quick lane: #83 and `tasks/r5-quick-escalation.md`.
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
2. After `i189b` lands: `i189c-previews.md` (#189, the preview slice, ready), then `r3-suite-reuse.md` (draft, 2 owner questions left).
3. `i303`.
4. `i301a`.
5. `i283`.
6. `i228a`.
7. `i83b`, `i83c`.
8. Lane work, in this order: `r6-lane-setting.md` (#318, ready), `r4-code-mode.md` (#317, ready), `r2-quick-limits.md` (ready), `r5-quick-escalation.md` (#83, reworked, one point to confirm, not blocking), `r1-discovery.md` (#316, draft: the owner asked for an elaboration first).
9. `i296`, `i256`, `i211a`, `i280`, then `i277c-cost-signal.md` (#277, ready; after `i280`), `i203b`, `i282`, `i255b`, `i196c`.
10. `i295b` (#295, reworked to the need and proposed-design form, ready): not beside `r6-lane-setting.md` or `i277c-cost-signal.md`.

Operator-side engine drafts: `o1-stop-document.md` (#319), `o2-wait-for-agents.md` (#320), `o3-detach.md` (#321), `o4-operate-skill.md`.

To draft:

- #134, discovery form retries: 86 USD of history, worth more than all lane changes.
- #312 with suite reuse.
- #287.
- #314.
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
| #316 proportional discovery: build for 2 to 4 qualifying runs, widen, or drop; may a non-discovery step write behaviours, given decision record `short-discovery-visit`. The owner asked for an elaboration first | #316, `r1-discovery.md` |
| Suite reuse: regeneration before the code gate's commands or after as today; the limit per command fixed or only from recorded durations | `r3-suite-reuse.md` |
| To confirm, not blocking: a return visit to triage whose every gap row is covered by a spec takes the short discovery arm by today's rule | `r5-quick-escalation.md` |
| The reach of the friction judge | `i300` |
| The disposition of proposal `c5cd99849caf` | #279 |
| The text fields of the stats branch | the stats branch |
| Suspected duplicates: #114, #117, #156, #166, #79, #129; and #173, #39 | issue hygiene |
| Closing #271 and #281 | issue hygiene |

## Decided 2026-12-01

Each is recorded on its issue as an "Owner decision of 2026-12-01" section and written into the request.

| Decision | Request |
|---|---|
| Cost signal: a run is compared with runs of the same route; the routes are compared with each other as a window report, not as a finding of a run. Money and time. One retry or trip back over 2 USD or 30 minutes, and a unit over 3 times its usual figure on the same route; the share rule is not built. Minimum sample 5. The findings feed the backlog rank and file nothing while the hold stands | `i277c-cost-signal.md` (#277), ready, after `i280` |
| #317: quality first, at the lowest cost; pauses and human touches are not the target. Slice 1 as researched; no limit changes until a 5-run trial shows quality holds (review findings and code-gate retries per run, defects fixed at merge) | `r4-code-mode.md`, ready |
| #318: a requested quick lane that the check refuses falls back to the routed lane; the fall-back is in the records, the triage note and wherever the engine shows declared settings | `r6-lane-setting.md`, ready |
| Quick-lane limits land now: 5 criteria, 2 code files, 100 code lines, 400 test lines, bookkeeping reported and not counted, 2 spec files and 60 spec lines, 3 behaviours and 5 criterion ids. Tuned over time on measures every quick run records | `r2-quick-limits.md` (#83), ready, after `i83b`, `i83c` |
| A run that leaves the quick lane does not skip discovery: it returns to triage and takes the bigger flow through the existing return and route, with no new mechanism; the bigger flow knows what is built | `r5-quick-escalation.md` (#83), reworked |
| Suite reuse: a check may name paths outside the reuse key; decision record `a-stored-command-run-is-keyed-on-the-trees-content` is amended in the same change. The preview slice of #189 goes first | `r3-suite-reuse.md`; `i189c-previews.md` (new, ready, after `i189b`) |
| `status` shows declared settings and the end step's result at every outcome only for a stated benefit: both kept as proposed design with the reader named | `i295b` (#295), reworked, ready |

## Pointers

- Tools folder: research notes `research/r1` to `r6`, `lane-analysis-2026-12-01.txt`, `orchestrator-usage-2026-12-01.txt`.
- Issues filed on 2026-11-30 and 2026-12-01: #306 to #322.
- Evidence added on 2026-12-01 to #83 (twice: the lane measure, then the finished run `i304`), #189, #255, #257, #272.
