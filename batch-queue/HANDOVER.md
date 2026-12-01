# Hand-over for a fresh orchestrator session (2026-12-01)

Read this file, then `batch-queue/NEXT-ORDER.md` (top section only). Start a new session per batch: the context stays small and the plugin skills load at session start.

## State on 2026-12-01

- `main` at `508dbbdd`: pull request #298 merged; tags `tempergraph--v0.6.0` and `temperspec-tgraph--v0.5.0`, releases created.
- Trunk `dbr0vskyi/trunk` at `b02c34c8` = `main` + restored `batch-queue/` + merged `i306a` (#306; engine 0.6.1, unreleased).
- Installed engine: 0.6.1, digest `0cf2236c9b6a`.
- Stage 7: no stage pull request is open. Open it as a draft when the first run lands.

## Live runs

| Thread | Issue | Lane | State |
|---|---|---|---|
| `temperspec/i189b` | #189 | standard | launched 2026-12-01, issue claimed |
| `temperspec/i304` | #304 | quick | launched 2026-12-01, issue claimed |

Both were launched with `--worktree --worktree-base head --carry --as-agent --set run.attempt_cap=30 --set settings.delivery=push`.

## How to operate

Use the `tempergraph:operate` skill. The helper scripts (`launch.sh`, `claim.sh`, `release.sh`) and the operator notes are in the tools folder (`tg-runs`, outside the repository).

1. Check, then start detached:
   - `tempergraph run temperspec --check …`
   - `launch.sh <name> <args>` (the same arguments, with the flags above)
   - A request file must be inside the workspace: `batch-queue/tasks/<id>.md` (#314).
2. Wait: `tempergraph wait <t1> <t2> --any --timeout 7000`. A timeout exits 5 while the runs are still live (#320): wait again.
3. On a stop, read in this order:
   - `tempergraph attention`
   - `tempergraph status <thread> --detail --unit <unit>`
   - `tempergraph logs <thread> --kind check`
4. Answer: `tempergraph resume temperspec <thread> --decision … --reason <enum> --as-agent`; feedback goes through `--feedback-file`. Always give `--reason`.
5. After a run ends:
   - `tempergraph improve review show <thread>`
   - `tempergraph facts <thread>`
6. Claim an issue when its run starts with `claim.sh`; release it at landing with `release.sh`.

## Rules

1. The orchestrator delegates (runs or sub-agents) and never edits inline.
2. One standard-lane run plus one quick-lane run until `i189b` lands; after that two standard runs that share no files.
3. Request criteria state the need and observable behaviour; a design goes under "Proposed design (not binding)".
4. Never hand-merge a stopped run without the review (#315, #322).
5. Change-note ids and versions are assigned at merge.
6. `batch-queue/` is removed from the trunk before a stage pull request merges and restored after.
7. Do not mark a pull request ready and do not merge to `main`: the permission system refuses, the owner merges.
8. The filing hold of the loop stays. Never restore the held outbox files.
9. GitHub privacy: ids, enums, numbers, commit hashes, repository paths, tool names and versions only. No home paths, user names, prompt text, model output or tokens.
10. Loop check after each run: what the loop saw against what it missed.

## Queue order

After the live pair:

1. `i300` beside `i307a`
2. `i303`
3. `i301a`
4. `i283`
5. `i228a`
6. `i83b`, `i83c`
7. `i296`, `i256`
8. `i211a`, `i280`
9. `i203b`, `i282`, `i255b`, `i196c`

To draft, high first:

- Discovery proportional to the gaps (#316), with #134.
- #312 with #189.
- #287.
- #314.
- `i295b` rework (need and proposed-design form).
- #302.
- #278 slice 2.

Shared-file limits per request are in `batch-queue/NEXT-ORDER.md` ("Must not run beside").

## Open owner decisions

- The cost signal per lane and per unit share (#277).
- The reach of the friction judge in `i300`.
- The disposition of proposal `c5cd99849caf`.
- The text fields of stats.
- Suspected duplicate issues.
- A fresh session per batch.

## Pointers

- Lane analysis of 2026-12-01 and orchestrator-usage analysis of 2026-12-01: in the tools folder, beside the operator notes.
- Issues filed on 2026-12-01: #306 to #315, and from the two analyses:
  - #316 discovery proportional to the gaps
  - #317 the standard/full switch
  - #318 a lane as a declared setting
  - #319 one stop document
  - #320 `wait` for agents
  - #321 `run --detach`, `resume --detach`
  - #322 landing a finished run
- Evidence added on 2026-12-01 to #83 (quick-lane limits), #189 (gate-started suites), #255 (pauses by kind), #257 (operator commands unused), #272 (pause content).
