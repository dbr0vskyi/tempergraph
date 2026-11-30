# Order of the next runs

## Owner P0 family of 2026-11-30: how loop sessions and judges read

Owner's direction: these sessions are given the tools to read what they need, and no character cut decides what they see. Design: draft pull request #305 (research note and a proposed decision record that replaces `the-reviewer-is-tool-less-and-reads-a-condensed-datamarked-view`). Read on the trunk at `611e6724`.

| Issue | Wanted | Status | Waits on |
|---|---|---|---|
| #299 | Research note and decision record | Claimed by `thread:loop-session-reading`; built in draft pull request #305. Not ours | The owner accepting and merging #305 |
| #300 | No judge launch sends a pathless read rule (security) | Request ready: `i300.md` (9 criteria, standard lane) | A free slot; nothing else |
| #304 | Reviewer sees the whole prompt, the lens the whole request | Request ready: `i304.md` (3 criteria, shaped for the quick lane) | The merge of `i124b` (same functions) |
| #303 | Gate judge: cut parts written whole, evidence folder as a root | Unclaimed; no request | `i300` merged (the reach is stated first); draft it then, with #287 in view |
| #301 | The reading folder and the confined launch | Unclaimed; no request (`needs: spec`) | #305 accepted (spec wording, SEC-B11 restated); `i300` merged |
| #302 | Session reviewer reads from the reading folder | Unclaimed; no request | #301 built; the cost report of `i304` |

Order: `i300` in the next free slot, ahead of everything queued (live defect, see below) → `i304` when `i124b` has merged → #303 → #301 once #305 is accepted → #302, then the rows added to #124, #278 and #283. Three runs are live (`i259`, `i295a`, `i124b`), one over the rule of 2: start nothing until one ends.

Security triage of #300 (confirmed in the code):
- `executors/claude.py:240` and `:241-243`: both branches of `judge_argv` send the bare tool names as allow rules under `dontAsk`. Affected: the gate judge (`run/nodes.py:424`), the calibration judge (`improve/calibration.py:484`), the proposal judge (`improve/proposals.py:778`), the friction judge (`improve/child.py:499`, working folder = the state root). Not affected: the session reviewer and the artifact review (`--tools ""`), steps and the cause analysis (`Read(./**)` plus named roots).
- Reach: any file the user can read: other runs' unscrubbed `raw.jsonl`, the engine home, `~/.claude/.credentials.json`, `~/.config/gh/hosts.yml`, `~/.ssh`. Nothing limits it: `--bare` or `--setting-sources ""` drops the operator's own deny rules, the working folder is no limit, and the `gh` shim guards commands, not reads. The launch has no shell, write or network tool, so what is read leaves only through the model provider, `raw.jsonl` and the judgement text (which reaches gate records and pull request text).
- Use today, from 6,839 recorded gate judge tool calls on this machine: 5 outside the workspace (4 reads of `answers/ask_owner.json` in the state root, 1 search in another checkout). 49 friction judge sessions: 0 tool calls.
- Fix in `i300`: path rules as `step_argv` writes them; the friction judge gets no tools (owner's choice, flagged in the request; the other option makes the unscrubbed run folder a root). It breaks one thing: a gate judge can no longer open the owner's answer file (#287, #303); such a read is refused and recorded.
- Left open: a run in place whose state root is inside its workspace is still readable by a step and a judge (a later slice in `i300`).

Conflicts:
- `i124b` (live, in discovery): let it finish, no amendment. The writer-to-prompt mapping, `prompt_gap` and its citation check, the own-base diff and the skipped records all survive the new direction. Its pasted prompt parts and cut order (criterion 3) are later replaced by the reading folder for executors that confine reads and stay as the fallback view #301 asks for. It keeps `REQUEST_CHARS` (`improve/artifact.py:94`); `i304` removes it after the merge.
- `i300` and `i124b` share `improve/child.py` (one line at `:499` against the ticket and the skipped record): merge `i300` first, bring the base into `i124b` at its next pause.
- `i283`: hold and redraft. Criterion 10 (notes cut at 40,000 characters) is a character cut, and criteria 3 and 4 paste what items 7 and 8 of #283 now want as files with an index in a reading folder. Criteria 1, 2, 5, 6, 7, 8, 9 (criterion counts, no drafted remedy, versions, member runs, the cause record block and the `CANDIDATE` line) survive: split them out as a slice that can run now, and leave the notes to #301. `i282` still follows it.
- `i196c`, `i255b`: not beside `i300` (`improve/child.py`). `i189b`, `i211a`, `i197b`, `i206b`: not beside `i300` or #303 (`run/nodes.py`). `i228a`: not beside `i304` (`improve/review.py`).
- `i296` edits `improve/calibration.py` and `improve/proposals.py` for temp folders only; `i300` edits neither. `i280`, `i282`, `i256`, `i83b`, `i83c`, `i203b`: no shared file with the family.
- Spec room: `executor-claude-code.spec.md` has 14 bytes left and `self-improvement.spec.md` 72, so the judge's reach goes into `independence-guard.spec.md` (`i300`, criterion 7), not into ECC-B10 as #300 words it.

## State at the merge of the stage 5 pull request (2026-11-30)

Landed since pull request 290: `i276` (#276, CI creates version tags) and `i291` (#291 slice 1, what a run changed is measured from its own base). No run is in flight. The owner asked to stop after these two.

Added to the rules below:
- Clear test temp before runs: on 2026-11-29 the file system ran out of file entries (15.4 million in use) from pytest temp folders and engine base checkouts; the launcher now removes temp older than a day (#296).
- Tags and releases: after a merge to `main` the CI job `tags` creates the tags; releases are still made by hand from the change-note files (next slice of #276).

Next, changed from the list below: #295 (delivery levels and skippable units, request to draft) and #296 (out of file entries, request to draft) join the top group after #259 and #256; #291 slice 2 (the run merges the base in itself; generated spec list in the overview) waits on #207.

Requests drafted since (2026-11-30):
- #288 fixed time limits in tests: request ready, `i288.md` (the two tests that stopped runs; shaped for the quick lane).
- #295 (slice 1) delivery levels of the end step: request ready, `i295a.md`; skippable units are slice 2, not drafted.
- #296 out of file entries: request ready, `i296.md`; start it after the live run on #259 merges (shared engine files).
- First real quick-lane run: `i288`; record lane chosen, cost, wall time, operator answers against the standard-lane baseline (55 min, 9.58 USD, 1 answer)

Requests drafted on 2026-11-30 (files touched; what each must not run beside). Live runs: `i259` and `i295a`.
- `i83b.md` (#83, shaped for the quick lane): triage refuses a Verify command that cannot start. Package `checks.py`, `outcome.json`, `tests/test_quick_lane_triage.py`, `triage.spec.md`. After `i295a` (`outcome.json`); not beside `i83c`, `i203b`, `i197b`, `i206b`.
- `i83c.md` (#83): when the full suite is required, one file count, lists read at the base, lines over all files. Package `specfmt.py`, `checks.py`, `regeneration.py`, `outcome.json`, 4 documents, 3 specs. After `i83b`, `i259` (`regeneration.py`) and `i295a` (`outcome.json`); not beside `i256`, `i203b`, `i197b`, `i206b`. The operator adds the root `verification` list at merge.
- `i189b.md` (#189 slice 2): a killed command is recorded, pauses with its own reason, `retry` runs it alone. Engine `run/commands.py`, `run/checks.py`, `run/check_worker.py`, `run/nodes.py`, `run/gate.py`, `run/ladder.py`, `run/runner.py`, `observe/detail.py`, `settings.py`, a new spec. After `i259`; not beside `i296`, `i197b`, `i206b`, `i211a`, `i256`.
- `i124b.md` (#124 slice 2): the prompts of the writing steps in the artifact reviewer's view, a fourth category, three open points of slice 1. Engine `improve/artifact.py`, `improve/child.py`, `improve/pr_later.py`, `improve/review.py`, `artifact-lens.spec.md`. May run beside both live runs; not beside `i255b`, `i228a`, `i-filing-baserate`, `i196c`.
- `i283.md` (#283): the proposer's brief (criterion counts, the cluster's own notes in groups, the cause record). Engine `improve/proposals.py`, `improve/review.py`, a new spec. May run beside both live runs; before `i282`; not beside `i280`, `i228a`.
- `i282.md` (#282): a refused proposer run (exit 6, no leftovers, resubmit route, listing, earlier proposals in the prompt). Engine `improve/proposals.py`, `cli/improve.py`, `contracts.py`, CON-B13, the CLI spec, a new spec. After `i283`; not beside `i280`, `i101`'s next slice; beside `i295a` only while it leaves `cli/improve.py` and `engine-cli.spec.md` alone.
- `i196c.md` (#196): binding on the explicit line only, an unbind line, token matches listed as related, one failed comment read, a queued create checked again. Engine `improve/prebinding.py`, `improve/filing.py`, `improve/loop_summary.py`, `improve/child.py`, `cause-prebinding.spec.md`. May run beside both live runs; not beside `i124b`, `i255b`, `i228a`, `i-filing-cap`, `i-filing-baserate`.

## State at the merge of pull request 290 (2026-11-29)

Landed in pull request 290: `i271` (#271), `i272` (#272), `i285` (#285), `i281` (#281), `i101` (#101), `i124a` (#124), `i278a` (#278), `i83` (#83). No run is in flight.

Rules learned in this stage (apply them when starting runs):
- At most 2 runs at once on this machine until the suite fits the gate limit beside neighbours; 3 suites at once exceed the 1800 s gate limit.
- When a change to the suite, the gates or the versions lands, bring the base into each in-flight run's branch at its next pause; do not let a run fight the old base.
- No request may ask a step to run a command it is not allowed to run (`tempergraph author verify`, generator scripts, `bun test`, writes under `.claude/`).
- Change-note ids and versions are assigned at merge: next free id, no gap.
- Default is a temperspec run. A hand finish at merge only when a run's gates are blocked by causes outside its change; a hand fix only for a defect that blocks runs in flight.

Next, in order (request file exists unless marked):
1. #291 a change merged in from the base is not the run's own (request ready: `i291.md`; the run bringing the base in itself is a later slice that waits on #207's decision). Largest source of operator work: 5 runs in 3 days.
2. #295 (P1): a run ends at a chosen delivery level (pull request, push, commit, none); skippable units are declared by the workflow (request to draft).
3. #259, then #256: regeneration uses the run's own engine; a stale registry entry does not block registration (`i259.md`, `i256.md`). 4 runs paused on #259.
4. #203 slice 2 (`i203b.md`), then #211 slice 1 (`i211a.md`): plan rows a step cannot carry out; a one-time command grant. 6 pauses.
5. #288 fixed time limits in tests (request to draft); #189 slice 2: a killed command is recorded and re-run alone (request to draft).
6. Self-improvement track #277: #279 second proposer run and first `improve analyse` run on cluster `822e363ced9244c3` (one command each, no request); #124 slice 2 with the prompts of the steps in the reviewer's view (to draft; owner question open: before or after filing on confirmation); #228 slice 1 (`i228a.md`); #280 (`i280.md`); #255 follow-up (`i255b.md`); #283 proposer brief, #282 refused-run handling (to draft).
7. Filing readiness: #196 next slice (explicit bind line, judged comparison; to draft), #266, #267.
8. Versions: #101 next slice (previous version from the package's own release record; to draft), #276 CI creates the version tags (request ready: `i276.md`), #273 point: ids assigned at merge.
9. Follow-ups of #83 (quick lane): a run can exempt its own files by editing the bookkeeping list; the line limit reads the first 20 files only (to file and draft). First live quick-lane run on a small fix, with its cost against the standard lane (baseline: 55 min, 9.58 USD).
10. Then: `i197b.md`, `i206b.md`, `i204b.md`, #208 follow-up, #209, #210, discovery self-check, #253, #205 part 3, #172 slice 2, #285 leftovers, #287, #286.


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
