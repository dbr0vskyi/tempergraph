# Hand-over for a fresh orchestrator session (2026-12-01)

Start a new session per batch: the context stays small and the plugin skills load only at session start.

## First steps

Read this file and the top of `batch-queue/NEXT-ORDER.md`; check that the skills `tempergraph:operate`, `tempergraph:run` and `tempergraph:troubleshoot` are listed (if not, stop and tell the owner); invoke `tempergraph:operate` before answering any pause. Then, in order:

1. Stop report on the live thread: `why.sh temperspec/i189b`.
2. Digest and land `i304` (#304) with the review (`after.sh temperspec/i304`), release it, open the stage 7 pull request as a draft.
3. High priority, before the stage 7 pull request: restore decision record `the-engine-names-no-workflow` on the trunk. Take the original body from before merge af1bb787 (`git show af1bb787^:<path>`); add only a pointer to `engine-workflow-boundary.spec.md` in the form the rules allow (or a new record that supersedes, if the rules require that); keep `CLAUDE.md` true; correct the engine docs README wording that says a record "is amended" when a spec takes over; add to `plugins/temperspec-tgraph/rules/decision.rule.md` the rule "an accepted record's body is not edited" if it lacks it (#306).
4. Apply loop proposal `c5cd99849caf` (approved; branch `improve/c5cd99849caf`, a two-line edit of `plugins/temperspec-tgraph/prompts/code.md`, verdict PROCEED, cluster `review_repeat:instruction_ignored` at unit `code`, 29 runs). Normal path: the engine's own apply verb if one exists (`tempergraph improve --help`), else a merge into the trunk with the package's version rules and stamp. Then measure hand-run full suites in the next 5 runs against the 29-run base (#279).
5. When `i189b` lands: `i189c` (previews), then `i300` beside `i307a`.
6. Run `i134` (#134 slice 1, drafted and ready: `tasks/i134.md`) once `i307a` has merged; then the rest of the order.

## State on 2026-12-01

- `main` at `508dbbdd`: pull request #298 merged by the owner; tags and releases exist for engine 0.6.0 and temperspec-tgraph 0.5.0.
- Trunk `dbr0vskyi/trunk` at `b02c34c8` = `main` + restored `batch-queue/` + merged `i306a` (#306; engine 0.6.1, unreleased).
- Installed engine: 0.6.1, digest `0cf2236c9b6a`.
- Stage 7: no pull request is open. Open it as a draft when the first run lands.
- The trunk's copy of `batch-queue/` is older than branch `dbr0vskyi/batch-queue`: refresh it from this branch at the next landing.

## Live runs

| Thread | Issue | State | Cost |
|---|---|---|---|
| `temperspec/i189b` | #189, claimed | running: second code visit after one return from review | 22.21 USD at 2026-12-01T12:20Z |
| `temperspec/i304` | #304, claimed | finished, pushed, not landed | 18.53 USD |

- `i304` left the quick path on the 200-line total and went through discovery (11.76 USD, 2 retries). Evidence: #83, `tasks/r5-quick-escalation.md`.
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

live `i189b` → land `i304` → `i189c` → `i300` ∥ `i307a` → `i134` → `r3-suite-reuse` → `i303` → `i301a` → `i301b` (to draft) → `i283` → `i228a` → `i83b`, `i83c` → `r6-lane-setting`, `r4-code-mode`, `r2-quick-limits`, `r5-quick-escalation` → `i280` → `i277c-cost-signal` → `i295b` → `i296`, `i256`, `i211a`, `i203b`, `i282`, `i255b`, `i196c`; parked: `r1-discovery` (#316).

- `i134` (#134 slice 1, discovery form retries, 86 USD of history; ready) runs right after the security fix `i300`: package only, not beside `i307a`, `i189c`, `r3-suite-reuse` or any run that edits the package's `checks.py` or `outcome.json`; may run beside `i300`.
- `i301b` (to draft, #301 slice): the friction judge gets read tools held to its run's reading folder and the package folder (not engine source), the pause facts (blockers, feedback, reason word, wait), a citation and a "cannot tell" option per answer (uncited answers do not count toward filing) and a money cap. Scrubbed blocker and feedback text may reach it: SIL-B37 is changed in that slice. Until then the metadata-only judge keeps running but does not file. Research: `research/friction-judge-tools.md` in the tools folder.
- `i295b`: not beside `r6-lane-setting.md` or `i277c-cost-signal.md`.
- Operator-side engine drafts: `o1-stop-document.md` (#319), `o2-wait-for-agents.md` (#320), `o3-detach.md` (#321), `o4-operate-skill.md`.
- To draft after #134 and `i301b`: #312 with suite reuse; #287; #314; #302; #278 slice 2; an issue for `status` and `attention` writing and spending for a lost runner, against CLI-B12.
- Shared-file limits per request: `batch-queue/NEXT-ORDER.md` ("Must not run beside").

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
13. A run's edit to the body of an accepted decision record is a defect: restore it at landing; pointer or superseding record only.

## Open owner decisions

| Decision | Blocks |
|---|---|
| Friction judge: the amount of the money cap; every final exit or only paused segments; who marks a filed finding actionable or noise | `i301b` (draft with 0.25 USD as the default) |
| Suspected duplicates: #114, #117, #79, #129; and #173, #39 | issue hygiene |
| Closing #271 and #281 | issue hygiene |

## Taken by default, owner may overrule

- Suite reuse (`r3-suite-reuse.md`, now ready): regeneration runs before the code gate's commands; the time limit is per command.
- Carry-forward (`r5-quick-escalation.md`): a return visit whose gap rows are all covered takes the existing short discovery arm.
- The text fields of the stats branch stay held.
- #156 and #166: verify the unverified fixture criterion of #156, then close both as completed if they hold.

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

Second round, same day:

| Decision | Where |
|---|---|
| #316 proportional discovery is parked and stays P1 until discovery's retries (#134) are dealt with; then re-measure. The rule matches 2 to 4 of 42 runs (26 to 37 USD of 935); discovery retries cost 86 USD on the same history | `r1-discovery.md`, parked |
| #134 discovery retries is first: drafted and run right after `i300` | `i134.md`, ready |
| Loop proposal `c5cd99849caf` is approved: apply it, then measure over 5 runs | first step 4, #279 |
| Accepted decision record `the-engine-names-no-workflow` must not be rewritten: restore its body, pointer or superseding record only | first step 3, #306, rule 13 |
| Friction judge gets tools: tool-less interim in `i300`, then `i301b` after `i301a` | `i300.md`, `i301b` (to draft), #300, #301 |

## Pointers

- Tools folder: research notes `research/r1` to `r6`, `research/friction-judge-tools.md`, `lane-analysis-2026-12-01.txt`, `orchestrator-usage-2026-12-01.txt`.
- Issues filed on 2026-11-30 and 2026-12-01: #306 to #322.
- Evidence added on 2026-12-01 to #83 (twice: the lane measure, then the finished run `i304`), #189, #255, #257, #272.
