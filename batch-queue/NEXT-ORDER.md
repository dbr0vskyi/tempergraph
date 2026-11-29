# Run order of the drafted requests (2026-11-28; trunk at `a1474dea`)

## Order after the re-analysis of 2026-11-29 (trunk at `a10c502a`; owner's P0 track #277)

Live when this was written: `i101`, `i271`, `i272`. Each line: why, files touched, what it must not run beside.

First: `i281` (#281, P1) — it blocks every prompt-class proposal: 1 of 1 real proposals was refused by the literal check (an apostrophe read as a quotation mark, whole changed lines read). Touches `improve/lessons.py`, `improve/proposals.py` (`classify`, `literal_hits`, `record`), `cli/improve.py` (the printed hits), two specs. Not beside `i278a` (#278 slice 1 shares `improve/proposals.py`) or `i280`.

1. `i101` (#101, running) — versions and change notes in `upgrade --check`, `update --check`, `workflows list`. Touches `cli/main.py`, `package/registry.py`, `package/changelog.py`, `package/upgrade.py`, four specs. Not beside `i278a`.
2. `i278a` (#278 slice 1, P0) — nothing names a cause before the proposer; a person's verb writes a checked cause record. Touches `cli/improve.py` (its parser is built from `cli/main.py`), `engine-cli.spec.md`, `improve/proposals.py` (`clusters`), new `improve/analysis.py` and `cause-analysis.spec.md`. After `i101` (the CLI and its spec); not beside `i280`.
3. `i124a` (#124 slice 1, P0) — the loop reads what a run delivered; three checked categories, kept locally. Touches `improve/review.py`, `improve/child.py`, new `improve/artifact.py` and `artifact-lens.spec.md`. After `i271` (`improve/child.py`); not beside `i255b` or `i-filing-baserate`. It does not edit `improve/lenses.py`.
4. `i203b` (#203 slice 2) — 5 pauses on 2026-11-29 came from rows no session can build; the plan and expand gates refuse them first. Touches the package's `checks.py`, `specfmt.py`, `outcome.json`, two prompts, two briefs, `plan-rows.spec.md`. Not beside `i197b`, `i206b`, `i259`, `i256`.
5. `i211a` (#211 slice 1) — the in-run half of the same cases: a one-time grant of an exact command by a declared rule, or a pause that offers it. Touches `run/commands.py`, `run/tool_access.py`, `run/nodes.py`, `run/gate.py`, `run/runner.py`, `improve/causes.py`, new `one-time-command-grants.spec.md`. May run beside `i203b` (no shared file); not beside `i272`, `i197b`, `i204b`, `i206b`, `i228a`, `i255b`. One point to settle with the owner first (an agent decider may answer `grant`).
6. `i228a` (#228 slice 1, P0) — kept prompt observations listed by the section they name; the stamp keeps text measures; growth recorded, never filed. Touches `improve/causes.py`, `improve/loop_summary.py`, `improve/review.py`, `package/stamp.py`, `package/upgrade.py`, `audit/prompts.py`, `observe/detail.py`. After `i272` (`improve/causes.py`, `observe/detail.py`); not beside `i255b`, `i-filing-baserate`.
7. `i259` then `i256` — regeneration runs the run's own engine, then a stale registry entry stops blocking it; every run that changes engine and package together pays for both. Same package file (`regeneration.py`), `author/verify.py`, `regeneration-failures.spec.md`. Not beside each other, `i203b`, `i197b` or `i206b` (the package's `outcome.json`).
8. `i280` (#280) — the backlog ranks on four measures, so what the loop picks follows the owner's goals. Touches `improve/proposals.py` (`clusters`), `improve/params.py`, `cli/improve.py`, new `backlog-ranking.spec.md`. After `i278a` (same function and output); it does not wait for #99.
9. `i206b` (#206 slice 2) — a same-branch rerun reviews an empty change and passes. Touches `run/nodes.py`, `run/checks.py`, the package's `checks.py`, `outcome.json`. Not beside `i203b`, `i211a`, `i197b`.
10. `i197b` (#197 slice 2) — `retry` becomes a way out of an environmental pause. Touches `run/nodes.py`, `run/checks.py`, `run/check_worker.py`, the package's `checks.py`. After `i272`; not beside `i203b`, `i211a`, `i206b`, `i259`.
11. `i196b` (#196 next slice) — a first sighting binds to a person's open issue instead of opening a duplicate. Touches `improve/filing.py`, `improve/bindings.py`, `improve/codehost.py`, `improve/child.py`. Not beside `i124a`, `i271`, `i-filing-baserate`.
12. #189 slice 2 (`i189b`, not drafted) — a command ended at the gate's limit is recorded and retried alone. Touches `run/checks.py`, `run/nodes.py`, `run/gate.py`. Not beside `i211a`, `i197b`, `i206b`.
13. `i255b` (#255 follow-up) — the five answer causes file in stable mode; a retry that did work is not "passed unchanged"; an answer-only resume takes `--relayed`. Touches `improve/lenses.py`, `improve/causes.py`, `run/runner.py`, three specs. After `i272` and `i228a`; not beside `i124a`, `i211a`. It owns the change to the stable-mode lens in `improve/lenses.py`; the stable-mode triggers of the artifact lens (`i124c`) start after it.

No request file: #279 (run the proposer by hand on one top cluster and record what blocks it) is one command, `improve propose`, which is refused to an agent session; it needs the owner's permission for that one command, or the owner runs it.

Owner's answers still open in these drafts: #280's priority (its body suggests P1); in `i211a`, whether an agent decider may answer `grant`; in `i203b`, the launcher list.

## Critical: plugin and workflow versions (2026-11-28; #273, owner: critical)

No plugin version has moved since it was added (engine 0.2.0, 679 commits since; temperspec 0.1.0, 328), and Claude Code updates an installed plugin only when that string changes. Run these before the list below, in this order:

1. `i274` (#274) — the catch-up bump with change notes and the version policy: until it lands no installed copy can update. Needs the owner's numbers first (drafted: engine 0.3.0, temperspec 0.2.0, monitor 0.4.0, examples 0.1.1). Touches the five `plugins/*/.claude-plugin/plugin.json`, `engine/pyproject.toml`, `constants.py`, `data/release.json`, `data/changelog/`, every package's `stamp.json` and a new `changes/`, the literal `0.2.0` in 9 engine test files, `CONTRIBUTING.md`.
2. `i275` (#275) — the CI check that stops the next silent change (VER-B6, never built). Touches `.github/check-versions.py` (new), `.github/workflows/ci.yml`, `tests/test_repository_versions.py` (new), `version-metadata.spec.md`, `CONTRIBUTING.md`. Its own pull request passes only after `i274`.
3. `i101` (#101) — previous and current version of a workflow with the change notes between, in `upgrade --check`, `update --check` and `workflows list`. Touches `package/registry.py`, `package/changelog.py`, `package/upgrade.py`, `install/update.py`, `cli/main.py`, `author/scaffold.py`, one audit rule, four specs.

Not drafted: #276 (tags and release notes per plugin version) waits on the owner (may CI push tags).

Beside the live runs (`i189a`: `tests/test_workflow_packages.py`, `tests/test_suite_isolation.py`; `i270`: `improve/filing.py`, `improve/causes.py`): `i275` and `i101` share no file with either and may start now. `i274` starts after both live runs merge: it restamps every package (`stamp.json`, renumbered at each merge) and moves the engine version that their tests and stamps read. `i274` and `i275` share `CONTRIBUTING.md`; `i275` and `i101` share `version-metadata.spec.md`; `i274` and `i101` share the packages' `changes/` folders — so the three run one after another, or `i275` first if the owner's numbers are not in yet (its check then fails on the trunk's pull request until `i274` lands, which is the point).

Recommended order, one line of reasoning each:

1. `i189a` — first: the suite does not fit the gate beside live runs, and every later run pays for it (5 pauses, 2 hand verifications measured). Test folder only.
2. `i-pause-facts` — small, engine only; `i197b` reads its blockers, and every later pause is cheaper to answer.
3. `i259` — removes 2 pauses and a wasted trip from every run that changes the engine and a package together, which most of these are.
4. `i256` — after `i259` (same package file; reads the names it adds to a finding).
5. `i197b` — after `i-pause-facts`; makes `retry` a way out of an environmental pause.
6. `i206b` — fixes a regression (a same-branch rerun reviews an empty change and passes).
7. `i204b` — engine only; removes the judge-gap pause that the briefs still let through.
8. `i196b` — first of the three filing requests: it changes what a create is.
9. `i-filing-baserate` — second: fewer findings reach the filing step.
10. `i-filing-cap` — last before the filing hold is lifted: the bound on whatever still files.

May run in parallel (no shared file): `i189a` with any one other; `i196b` with any one of 2 to 7; `i-filing-cap` or `i-filing-baserate` with one of `i259`, `i256`, `i197b`, `i206b`.

Must not run in parallel (shared files):

| Requests | Files |
|---|---|
| `i196b`, `i-filing-cap`, `i-filing-baserate` | `improve/filing.py`, `improve/child.py`, `loop-issues.spec.md` |
| `i-pause-facts`, `i204b`, `i-filing-baserate` | `improve/causes.py`, `friction-causes.spec.md` |
| `i-pause-facts`, `i197b`, `i204b`, `i206b` | `run/nodes.py` |
| `i-pause-facts`, `i197b`, `i259` | `check-contract-and-command-runs.spec.md` (at its budget) |
| `i197b`, `i259`, `i206b` | `run/checks.py`, `run/check_worker.py` |
| `i259`, `i256` | `workflow/temperspec/regeneration.py`, `author/verify.py`, `regeneration-failures.spec.md` |
| `i197b`, `i206b` | `workflow/temperspec/checks.py` |
| `i206b`, `i256` | `blueprint-and-scaffold.spec.md` |
| `i197b`, `i206b`, `i259`, `i256` | the package's `outcome.json` and `stamp.json` (revision renumbered at the merge) |
| `i-pause-facts`, `i204b`, `i-filing-cap` | `observe/detail.py` |

Need an issue filed first (line 1 says "to be filed"): `i-pause-facts`, `i-filing-cap`, `i-filing-baserate`. The others name an open issue: #189, #196, #197, #204, #206, #256, #259.

To settle before a start: `i-pause-facts` needs the two thread ids of the empty `pause` blocks; `i-filing-cap` the default (drafted as 3); `i196b` the token rule (drafted: one candidate binds, a listing issue never does).

Later slices named in the drafts and not drafted: `i189b` (a command ended at the limit; edits `run/checks.py`, `run/nodes.py`, `run/gate.py`), `i204c`, `i197c`, `i197d`, `i206c`.
