# Hand-over for a fresh orchestrator session (2026-12-02)

Start a new session per batch: the context stays small and the plugin skills load only at session start.

## First steps

Read this file and the top of `batch-queue/NEXT-ORDER.md`; check that the skills `tempergraph:operate`, `tempergraph:run` and `tempergraph:troubleshoot` are listed (if not, stop and tell the owner); invoke `tempergraph:operate` before answering any pause. Then, in order:

1. Check the CI result of the stage 8 pull request #327 on `dcedfdc4`: it was pending when this was written. The full local suite ran before the last commit (4,545 passed, 4 failed; all 4 came from the `i189c` merge and are fixed in `dcedfdc4`), and only the affected files were re-run after it.
2. Stop report on each live thread: `tempergraph why <thread>` beside `why.sh <thread>` (the verb is installed; the script prints more until `o1b` lands).
3. Land each finished run with the review (`after.sh <thread>`, then "After each run" below), but nothing lands on the trunk while a run is live (rule 14): hold the first of `i300` and `i307a` to finish until the other stops, or land both together. Each counts toward the measure of loop proposal `c5cd99849caf` (#279): hand-run full suites over 5 runs against the 29-run base. `o1` and `i189c` are runs 1 and 2 of 5.
4. Then `i134` (#134 slice 1, `tasks/i134.md`) once `i307a` has merged, then the operator requests one at a time, each beside a run it shares no file with: `o3-detach`, `o1b-stop-document-2`, `o2-wait-for-agents` (after `o1b` has merged), `o4-operate-skill` (#324, after the others). When one lands, reinstall the engine, use the engine's verb from then on and delete its script from the tools folder (table under "Operating loop"). Then `r3-suite-reuse` and the rest of the order.
5. A free second slot may take the next request that shares no file with the live run: `o3-detach` may run beside `i300` if `i307a` stops first. `i134` does not run beside `i307a`.

To do beside these:

- The tools-folder page `OPERATING.md` still says engine 0.6.1; the installed engine is 0.8.0. Correct it there and add the new answer row and rules 14 and 15 (not done in this hand-over: the tools folder was not edited).
- `waitany.sh` started within seconds of a resume exits 75 after 3 s: the engine's `wait --any` returns at once with the old pause row (`reason: state`, `state: paused`). Seen 3 times on 2026-12-01. Start the wait again; the need is in `tasks/o2-wait-for-agents.md`.

## State on 2026-12-02

- `main` at `c4b09fbb`: the stage 7 pull request #323 is merged by the owner. Engine 0.7.0, temperspec-tgraph 0.6.0; tags and releases are the owner's (#276).
- Trunk `dbr0vskyi/trunk` at `dcedfdc4`, pushed = `main` + `o1` (#319 slice 1) + the fix of the flaky `tests/test_command_killed.py` (#326, `0d8e7e79`) + `i189c` (#189 slice 3: merge `97d08d04`, one merge-time fix `718eb551`, two tests on the real path). Engine 0.8.0 and temperspec-tgraph 0.7.0 on the trunk, unreleased.
- Stage 8 pull request: #327, draft. CI on `dcedfdc4` was pending (first step 1).
- Installed engine: 0.8.0, digest `afe4841a969a`; temperspec-tgraph 0.7.0. `tempergraph why` is installed.
- #326, the cause was in the test only: a check worker imports the check's module after the deadline has started, and the checks lived in a heavy test module. The checks moved to `tests/fixtures/killing_checks.py`; the limits are a floor plus a calibration.
- `i189c` finished at 20.84 USD with 3 pauses, all caused by the operator or the flaky file: outcome `environmental` (the trunk moved because `o1` was landed beside the live run, plus the flaky file); code `tool_access` (the operator's feedback asked the code step to merge the base, which it may not); outcome `environmental` again. Evidence is on #291. Rules 14 and 15 come from this.
- `o1` finished with no pause, 24.87 USD (discovery 15.95). #319 is released as queued (slice 2: `o1b`, `o1c`).
- `why.sh` is NOT deleted yet: the landing review found the verb lacks what the script prints (budgets used; the last events; cost by unit and session count; the gate verdict and repeat cause; earlier attempts of the unit; the last answered pause's kind and reason; engine version, segment and sequence number; the `events --since` pointer). It goes when `o1b` lands. Until then use `tempergraph why` beside `why.sh` on each live pause.
- Loop proposal `c5cd99849caf` (#279): `o1` and `i189c` are runs 1 and 2 of 5 after the change.
- The trunk's copy of `batch-queue/` is older than branch `dbr0vskyi/batch-queue`.

## Live runs

| Thread | Issue | State | Started |
|---|---|---|---|
| `temperspec/i300` | #300, P0, claimed | live | 2026-12-02, from trunk `dcedfdc4` |
| `temperspec/i307a` | #307, claimed | live | 2026-12-02, from trunk `dcedfdc4` |

- Launched with `--worktree --worktree-base head --carry --as-agent --set run.attempt_cap=30 --set settings.delivery=push`.
- The trunk does not move while either is live (rule 14).

## Saw against missed, 2026-12-01 to early 2026-12-02 (evidence; candidate for #277)

- 4 runs landed: `i304`, `i189b`, `o1`, `i189c`. The gates passed all four.
- The landing reviews then found 6 product defects and 3 test gaps. Each sat behind tests that ran on synthetic records or bypassed the real path.
- The loop recorded only process findings (36 for `i189c`) and none of these.
- Candidate for #277 (quality measure): a merge-time review lens that runs the new behaviour on real state (a thread a real run wrote, the real command path) before the merge. Not filed on the issue yet. `o1b` and `o1c` carry the same need as a criterion (a test on state a real run wrote).

## Left open

- Worktree and branch `improve/c5cd99849caf` remain: no engine verb removes them.
- `i304`: its leftovers are listed on #304.
- `o1`: three review findings, none blocking (`docs/tasks/o1.review.md` on the trunk); a criterion with status `N/A` is listed as unmet; a gate-only check has no logs command. All are in `o1b-stop-document-2.md`.
- `i189b`: two review findings, neither blocking: `gate.py:524` holds a second copy of the default cap; no stop or drain check runs between the commands that are run alone.
- `i189c` leftovers: CHK-B17 does not name the new preview line or the `commands` field, and that spec is at its budget; a stale docstring in `test_commands_left_to_the_gate.py`; the new proposed decision record cites line ranges that have moved.
- `plugins/tempergraph/docs/specs/overview.spec.md` is 10 bytes under its size budget (30,710 of 30,720): the index line of the next new spec will not fit. It needs a decision before the next new spec ("Open owner decisions"); a live run that adds a spec will meet it first.
- Candidate sweep after #326: other test files with short gate limits and checks defined in heavy test modules may flake the same way.
- #325: the discovery form check asks an accepted decision record in an older form for the ten sections when a run touches it. Until it is fixed, rule 13 is held by hand at landing.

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

Each script is deleted from the tools folder when the request that closes its engine gap lands (owner, 2026-12-01, third round); the one-page loop in `OPERATING.md` is cut to match.

| Script | Deleted when | Then use |
|---|---|---|
| `why.sh` | `o1b-stop-document-2` lands (`o1` landed; the verb lacks facts the script prints) | `tempergraph why <thread> [--json]` |
| `launch.sh` | `o3-detach` lands | the detached start of `run` and `resume`; pass the temp folder in the environment; clear old test temp by hand until #296 |
| `waitany.sh` | `o2-wait-for-agents` lands | one `tempergraph wait <thread>… --any --timeout <under 2 hours>`; a timeout is named in the output, wait again |
| `after.sh` | `o4-operate-skill` lands | the skill's "after a run" verbs. The reason words and check durations have no verb until `o1c` (draft): keep `after.sh` for those two facts only, or leave them out |
| `land.sh`, `claim.sh`, `release.sh` | not in this round | repository process (#322, `CONTRIBUTING.md`) |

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
| Outcome `environmental` with `ts-spec-fresh` only, suite green | `proceed`; the base is merged at landing | `environment` |
| `environmental` otherwise, `blocked` | case by case: read the failed ids | by cause |

## After each run

1. `after.sh <thread>`.
2. Compare what the loop recorded with what went wrong (pauses, retries, merge-time fixes, cost by unit) and report "saw vs missed".
3. Land with the review fixes (never a hand merge without the review, #315, #322).
4. `release.sh`.
5. Reinstall the tools: `plugins/tempergraph/bin/tempergraph update --json`, then `workflows register`.
6. Prune the worktree.

## Queue order

live `i300` ∥ `i307a` → `i134` → `o3-detach` → `o1b-stop-document-2` → `o2-wait-for-agents` → `o4-operate-skill` → `r3-suite-reuse` → `i303` → `i301a` → `i301b` (to draft) → `i283` → `i228a` → `i83b`, `i83c` → `r6-lane-setting`, `r4-code-mode`, `r2-quick-limits`, `r5-quick-escalation` → `i280` → `i277c-cost-signal` → `i295b` → `i296`, `i256`, `i211a`, `i203b`, `i282`, `i255b`, `i196c`; parked: `r1-discovery` (#316), `i134j-judge-retry` (draft), `o1c-stop-document-3` (draft), `i134a`, `i134b`.

- A free second slot may take the next request that shares no file with the live run: `o3-detach` beside `i300`. Starting a run is free; landing one waits (rule 14).
- `o1b-stop-document-2.md` (#319 slice 2 part 1, ready, 5 criteria): the stop document gains what `why.sh` prints; reads existing records only, nothing in `run/nodes.py` or `run/runner.py`. Not beside `o2`, `o3`, `i295b`, `i296`, `i277c-cost-signal`, `i256`, `i228a`, `i211a`; before `o2`, which prints the document. May run beside `i134`, `i300`, `i303`, `r3-suite-reuse`.
- `o1c-stop-document-3.md` (#319 slice 2 part 2, DRAFT): the exit output and `attention` print the document, an answered pause read back, preview ids, check durations, the lost-runner write. Waits on the CLI-B12 owner decision; changes records.
- `i134` (#134 slice 1, discovery form retries, 86 USD of history; ready) runs right after the security fix `i300`: package only, not beside `i307a`, `r3-suite-reuse` or any run that edits the package's `checks.py` or `outcome.json`; may run beside `i300`.
- `i301b` (to draft, #301 slice): the friction judge gets read tools held to its run's reading folder and the package folder (not engine source), the pause facts (blockers, feedback, reason word, wait), a citation and a "cannot tell" option per answer (uncited answers do not count toward filing) and a money cap. Scrubbed blocker and feedback text may reach it: SIL-B37 is changed in that slice. Until then the metadata-only judge keeps running but does not file. Research: `research/friction-judge-tools.md` in the tools folder.
- `i295b`: not beside `r6-lane-setting.md` or `i277c-cost-signal.md`.
- Operator requests, right after `i134` and before `r3-suite-reuse` (third round): `o1-stop-document.md` (#319 slice 1, landed), `o3-detach.md` (#321, ready, 6), `o1b-stop-document-2.md` (#319 slice 2 part 1, ready, 5), `o2-wait-for-agents.md` (#320 slice 1, ready once `o1b` has merged, 5), `o4-operate-skill.md` (#324, ready, 5; after the other three). No two of them run beside each other (`cli/main.py`, `engine-cli.spec.md`; `o2` and `o4` build on merges). Each may run beside `i134`, `i300`, `i303` and `r3-suite-reuse`; none beside `i295b` or `i282`; `o1` to `o3` not beside `i296`, `i256`, `i277c-cost-signal`. Full lists: each file's "Must not run beside" and the table in `NEXT-ORDER.md`.
- #134 later slices, parked until slice 1 is measured over 10 runs: `i134j-judge-retry.md` (slice 2, DRAFT; it was `i-discovery-selfcheck.md`), `i134a.md`, `i134b.md` (the split into passes, old request form).
- To draft after #134 and `i301b`: `o2b` (`o2` slice 2); `o1c` is drafted and waits on the owner; #312 with suite reuse; #287; #314; #302; #278 slice 2; an issue for `status` and `attention` writing and spending for a lost runner, against CLI-B12.
- Shared-file limits per request: `batch-queue/NEXT-ORDER.md` ("Must not run beside").

## Rules

1. The orchestrator delegates (runs or sub-agents) and never edits inline.
2. Two runs at most: two standard runs that share no files (`i189b` has landed).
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
13. A run's edit to the body of an accepted decision record is a defect: restore it at landing; pointer or superseding record only. The discovery form check pushes a run the other way (#325).
14. Nothing lands on the trunk while a run is live: hold a finished run's landing until the other run stops, or land both together. A moved base costs the live run a pause at outcome (`ts-spec-fresh`) that no unit can repair (#291, #207).
15. Never ask a code step to run a git merge: it may not, and the run pauses with `tool_access`.

## Open owner decisions

| Decision | Blocks |
|---|---|
| Friction judge: the amount of the money cap; every final exit or only paused segments; who marks a filed finding actionable or noise | `i301b` (draft with 0.25 USD as the default) |
| `wait` at its time limit: may it get an exit code of its own? That changes the exit-code contract (CON-B12, CON-B13) and breaks a caller that tests for 5. Recommended: yes, code 124, `reason: timeout` kept, `--timeout 0` for no limit | `o2` slice 2 (`o2b`, draft); slice 1 does not wait on it |
| Read verbs and a lost runner: `status` and `attention` write and can spend, CLI-B12 says the readers write nothing. Move the write to a verb named for it, or state the exception? Recommended: move it | `o1c-stop-document-3.md` (draft); `o1b` does not wait on it |
| `plugins/tempergraph/docs/specs/overview.spec.md` is at its budget (30,710 of 30,720 bytes): raise the budget, or split the index? The rule (`spec.rule.md`, "Length") allows a split or a compression and no larger budget, and "The overview spec" asks only that the Purpose names each component spec by its path. The Purpose is about 21 KB of the file for some 110 specs. Recommended: neither; compress the index lines to the path and a few words, as a small request before the next new spec, and keep the budget. Split the index by group only when that runs out: it needs a change to the rule | every request that adds a spec; `i300` or `i307a` if either adds one |
| #134 after slice 1 is measured: the judge-retry slice or the split into passes next? Recommended: the judge-retry slice | `i134j-judge-retry.md` (draft) |
| #233 (sweep existing decision records into the ten-section form) against the rule that an accepted record's body is not edited: close it, or hold it to records that are not accepted? See #325 | issue hygiene |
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
| Loop proposal `c5cd99849caf` is approved: apply it, then measure over 5 runs | merged; the measure is first step 3, #279 |
| Accepted decision record `the-engine-names-no-workflow` must not be rewritten: restore its body, pointer or superseding record only | done (`77e8ab51`), #306, rule 13, #325 |
| Friction judge gets tools: tool-less interim in `i300`, then `i301b` after `i301a` | `i300.md`, `i301b` (to draft), #300, #301 |

Third round, same day:

| Decision | Where |
|---|---|
| "Adjust the queue to get rid of the operator scripts sooner, but after critical work." The operator requests run right after `i134` and before `r3-suite-reuse`, in the order `o1-stop-document`, `o3-detach`, `o2-wait-for-agents`, `o4-operate-skill`; each script is deleted from the tools folder when its request lands | "Queue order", first step 4, the script table under "Operating loop"; `NEXT-ORDER.md` |

## Pointers

- Tools folder: research notes `research/r1` to `r6`, `research/friction-judge-tools.md`, `lane-analysis-2026-12-01.txt`, `orchestrator-usage-2026-12-01.txt`.
- Issues filed on 2026-11-30 and 2026-12-01: #306 to #322, then #324 (the operate skill, for `o4-operate-skill.md`), #325 (accepted records and the discovery form check) and #326 (flaky test). #323 is the stage 7 pull request (merged); #327 is the stage 8 pull request (draft).
- Evidence added on 2026-12-01 to #83 (twice: the lane measure, then the finished run `i304`), #189, #255, #257, #272; the three pauses of `i189c` are on #291.
