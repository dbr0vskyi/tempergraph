---
task: pa1
complexity: complex
status: completed
specs: [plugins/tempergraph/docs/specs/loop-own-proposals.spec.md, plugins/tempergraph/docs/specs/improvement-proposals.spec.md, plugins/tempergraph/docs/specs/self-improvement.spec.md, plugins/tempergraph/docs/specs/improvement-data.spec.md]
---

# Plan: the loop proposes in every mode under a daily limit

## 0. Hand-off

- Triage note: `plugins/tempergraph/docs/tasks/pa1.triage.md`; hand-off: `plugins/tempergraph/docs/tasks/pa1.handoff.md`
- Specs read: the four of the front matter, and the record `the-loop-proposes-for-each-cause-it-finds-in-every-mode.adr.md`
- Opened beyond the reading list, to find tests that pin the old behaviour, the trial cap path, the lock, the text of `attention` and the change note fields: `trials.py`, `calibration.py`, `codehost.py`, `durability/lock.py`, `cli/observe_cli.py`, `package/changelog.py`, `0.13.0.json`, and the tests and golden named below
- Why this design: the step, the limit and the levels exist, so the change takes the mode out of them and adds the records around them. The judges' skip and the review room stay `stable` mode's (SIL-B20).
- Complexity: more than 10 files and 12 rows. Paths below are under `plugins/tempergraph/engine/`.

### Design

- D1 Default: one constant `DEFAULT_LEVEL = "propose"` in `improve/proposals.py`, used by `autonomy()`. `loop_autonomy` keeps no default, and the machine's variable and the setting still only lower (PRP-B31, PRP-B32). The `"file"` fallback in `act` stays: `hand_off` writes the level on every ticket, and a ticket with none starts no proposal.
- D2 Limit: `autonomy.daily_cap(setting) -> float` drops the mode argument (callers in `improve/child.py`, so every ticket holds the cap). A new `day_room(t, root, now) -> float` reads it in every mode (a ticket with none takes the default) and `act` uses it. `room()` is unchanged, so judges and reviews are capped in `stable` mode only. A trial's cap is `min(trial cap, max(day_room, 0))`. The parameter keeps the name `stable.daily_cap_usd`, which the report prints; the comments that call the limit `stable` mode's (`settings.py`, `contracts.py`, `autonomy.py` docstrings) are rewritten.
- D3 Skip records (LOP-B6): one `loop_skipped` per child, step `propose` or `trial`, in the order `level`, `dry_run`, `no_package`, `daily_cap`, `one_per_day`, `no_cluster`, `live_proposal`, `refused`, `error`. `no_cluster`: no workflow-side cluster holds a finding of the run; `live_proposal`: some do and each has a live proposal. A proposal not `drafted` writes `loop_proposed` as today and also `refused` (step `propose`). A refused trial and `error` (`child.py`) are recorded as today. `trial_comment` records are unchanged.
- D4 One a day: hold `durability_lock.exclusive(root / "locks" / "loop-proposal" / f"{workflow}.lock", timeout_s=0)` from the one-a-day check to the save of the proposal; `LockHeld` records `one_per_day`. The trial and the pull request run outside it. Without it two loop children can both propose (LOP-B2).
- D5 Spend: `propose()` takes `author` (default `proposer`) and passes it to each `record()` call; `act` passes `loop` and still sets and saves `author` as today. `record()` sets `review_only` for `proposer` and `loop` alike. A proposal's `spend` holds `sessions`, `reported` (proposer step and judge sessions) and `estimated` (`run.log.estimate` for a session with no reported cost), so the day's limit counts them, also when a judge session fails after the first save.
- D6 Untried (LOP-B7, LOP-B8), for every proposal, a person's too: `record()` writes `untried: true`; `trial()` and `trial_grader()` set it `false` when the trial holds a pair, never back; `load_proposal` fills a record that lacks it from `all_trials`. `report_body` says `Not trialled: nothing measured this change.` with no trial, and `Nothing measured this change: its trial holds no pair.` for a trial with none. No other line claims improvement.
- D7 Cannot open (LOP-B9): `open_pr` is unchanged, so `improve open` behaves as today. `act` calls it through one helper that turns `ProposalError` (no repository, no git checkout) into `open_error`, state unchanged. A refused host, no `gh` and a failed push already return `open_error`.
- D8 Listing (LOP-B10): `attention` always holds `proposals`, oldest first, for each root: `author` `loop`, state `drafted` or `shown_better`, no `pull_request`; each with `workflow`, `id`, `age_s`, `untried`, `command` (`tempergraph improve open <id>`) and `state_root`; an unreadable record is left out; nothing is written. The text form prints each after the items with id, workflow, state, `untried` and the command, and then does not print `Nothing is waiting on a person.`
- D9 Grader trials ignore the cap today. When `trial()` got a `cap_usd` it passes the capped value to `trial_grader` (not otherwise: `tests/test_proposals.py` fakes the current signature), which gives it to `calibration.score` for arm A and the rest to arm B, and decides `aborted` when either score is `partial`; the TCO-B1 override stays.
- D10 Report (IMD-B33): `proposal_skips` (reason to count, `loop_skipped` rows of steps `propose` and `trial` in the window) sits right after `skipped_daily_cap`. The text prints `  proposals skipped: <reason> <n>, …` only when there is one. The funnel already shows proposals by the loop; `days capped` is unchanged.

### Tests that pin the old behaviour (each needs a row)

- `plugins/temperspec-tgraph/tests/test_loop_filing.py` and `test_delivery_runs.py`: change these first. Both drain a ticket whose `package_root` is inside this repository, so at the new default the child would run the proposer there and make a git worktree and branch. `_exit` and `_drain` rewrite the ticket with `"autonomy": "file"`, with a comment saying why. In `test_loop_filing.py` the two expectations of the level `file` (`prp.autonomy(SPEC)`, `doc["autonomy"]`) become `propose`.
- `tests/test_autonomy.py`: `test_day_spend_and_room` (the `daily_cap` signature), `test_prp_ac16_the_level_is_the_lowest_…` and `…_removed_one_leaves_the_declared_level` (`file` default), `test_the_loop_proposes_only_in_stable_mode_and_once_a_day` (`dev` proposes).
- `tests/test_loop_filing_state.py` (lines 105, 336, 338), `tests/test_pr_later.py` (line 151), `tests/test_pr_state.py` (line 235): the default level is `propose`.
- `tests/test_loop_hold_failure.py` (line 99): no `loop_skipped` of a step other than `propose` (guard).
- `tests/golden/loop_report_reads.json` and `expected_document` in `tests/test_loop_report_reads.py`: `"proposal_skips": {}` after each `skipped_daily_cap`. The text golden is unchanged.

### New tests

- `tests/test_loop_own_proposals.py`: LOP-AC1 to AC5, AC7, AC8, PRP-AC17, IMD-AC11, D4, D5, D9. LOP-AC1 uses the fixture package in a git repository with a bare `origin`, a stand-in proposer and `MemoryCodeHost`, with `propose` and `open_pr` not faked. Criterion 8 has a test here too: the LOP spec is within budget, each LOP behaviour is named by a criterion and no LOP id is defined twice.
- LOP-AC6 goes in `tests/test_proposals.py`: no test plants a canary in a pull request text today, so the pull request test there gains one in the cluster run's request, feedback and finding text.
- No test starts a live session, calls a real code host or pins a change note id.

### Left to the plan, settled

- U7 is D2; U8 is settled by the new spec. The two loop children are D4; the lost author and the uncounted spend are D5; the `step` values are D3 and D10; the default written twice and a ticket with no cap are D1 and D2.
- A misspelled level declares none, as the code reads it today (PRP-B32), so it now proposes: no row.
- A proposer session may pass what the day leaves: LOP-B1 bounds its start, and there is one a day per workflow.
- `loop_opened` with `error`, no verb to dismiss a waiting proposal, "days capped" counting every `daily_cap` record and whether skills show `proposals`: no behaviour asks for a change.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The loop's proposal step runs in `dev` as in `stable`; which cluster, one a day, no second live proposal, `propose` and `trial` are as before | PRP-B23, LOP-B2, LOP-B3, LOP-AC1 |
| R2 | AC 2 | A workflow that declares no level is at `propose`; `record` and `file` switch proposing off; the change note names the restoring setting | PRP-B11, PRP-B31, PRP-B32, PRP-AC17 |
| R3 | AC 3 | `daily_cap_usd` (default 50 USD, the figure already in force) bounds proposer sessions and trials in every mode, and a day without room records `daily_cap` | LOP-B1, LOP-B5, SIL-B20, LOP-AC2 |
| R4 | AC 4 | An untried proposal holds `untried`, and its pull request says nothing measured it and claims no improvement | LOP-B7, LOP-B8, SEC-B9, LOP-AC6 |
| R5 | AC 4 | A pull request that cannot open fails nothing, and `attention` lists the waiting proposal | LOP-B9, LOP-B10, LOP-AC7, LOP-AC8 |
| R6 | AC 5 | Each proposal step that drafts nothing, is refused or errs leaves one record with its reason | LOP-B6, LOP-AC3, LOP-AC5 |
| R7 | AC 5 | `report --loop` counts the reasons over the window and shows proposals made by the loop | IMD-B22, IMD-B33, IMD-AC11 |
| R8 | AC 6 | At `trial` in `dev` the loop trials as the trial rules allow, records a refusal, and opens only on `shown_better` | LOP-B4, LOP-B5, LOP-AC4 |
| R9 | AC 7 | Generic, model-free tests with a stand-in proposer and a fake code host prove the above and fail at the base | LOP-AC1, LOP-AC2, LOP-AC3, LOP-AC6 |
| R10 | AC 8 | Each changed behaviour has a criterion a test decides, ids are defined once and specs are within budget | LOP-B1, LOP-AC1 |

## 2. Phases

### Phase 1: The step runs in every mode, within the day

Goal: with D1 to D5 and D9, a `dev` workflow that declares no level gets one proposal and one draft pull request a day within `daily_cap_usd`, every other exit records its reason, and the tests that pinned the old default or mode are true again (the two package tests changed before the default).
Weight: heavy (many-tests)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 1.1 | test | R2 | `plugins/temperspec-tgraph/tests/test_loop_filing.py` | PRP-AC17 | `_exit` rewrites the ticket with `"autonomy": "file"` where the exit wrote `propose` (a ticket at `record` keeps its level), with a comment saying that the package root is inside this repository, so a proposer would make a worktree and a branch here. The expectations of `prp.autonomy(SPEC)` and of the returned `doc["autonomy"]` with no hold become `propose`; the comments and the docstring that call `file` the engine's default level say that filing is the default and the level is `propose`. A comment carries PRP-AC17 | ✓ 2026-12-23 | |
| 1.2 | test | R2 | `plugins/temperspec-tgraph/tests/test_delivery_runs.py` | PRP-AC17 | `_drain` rewrites the ticket with `"autonomy": "file"` beside `"review": "off"`, with a comment saying why (PRP-AC17: a ticket at `propose` whose package root is inside this repository would make a worktree and a branch here) | ✓ 2026-12-23 | the delivery runs' threads are still handed to the loop and summarised |
| 1.3 | test | R1, R2, R3, R8, R9, R10 | `plugins/tempergraph/engine/tests/test_loop_own_proposals.py` | LOP-AC1, LOP-AC2, LOP-AC3, LOP-AC4, PRP-AC17 | New file, stand-in sessions and `MemoryCodeHost` only, each test carrying its spec id and task criterion. LOP-AC1 (AC 1, AC 7): the fixture package in a git repository with a bare `origin`, `propose` and `open_pr` not faked, a `dev` workflow with no level: one proposal by `loop`, one draft pull request, a second run starts no proposer session and records `one_per_day`. PRP-AC17 (AC 2): `improve backlog` shows `propose`, and `record` or `file` from the variable or the setting starts no proposer. LOP-AC2 (AC 3): 46 USD spent, no `daily_cap_usd`, `dev` and `stable` each record `daily_cap`. LOP-AC3: `file` records `level`. LOP-AC4 (AC 6): at `trial` in `dev` the trial's cap is the lower of the trial cap and the day's room, and with no reviewed case `refused` is recorded and no pull request asked for. A test tagged AC 8: the LOP spec is within 400 lines and 30720 bytes, each LOP behaviour is named by a criterion and no LOP id is defined twice | ✓ 2026-12-23 | |
| 1.4 | test | R1, R6, R9 | `plugins/tempergraph/engine/tests/test_loop_own_proposals.py` | LOP-AC5 | One fixture for each of `level`, `dry_run`, `no_package`, `daily_cap`, `one_per_day`, `no_cluster`, `live_proposal`, `refused` (a proposal not drafted, and a refused trial) and `error`, each leaving exactly one record of the proposal step with that reason (AC 5). A loop lock already held records `one_per_day` and starts no proposer. A proposal of the loop holds `author` `loop` when its proposer's judge session fails, and its `spend` (`reported` and `estimated`, the judge's sessions included) counts in `day_spend`. A grader trial under a cap passes it to `calibration.score`, arm B gets what arm A leaves, and a partial score ends `aborted` | ✓ 2026-12-23 | |
| 1.5 | test | R1, R2, R3 | `plugins/tempergraph/engine/tests/test_autonomy.py` | PRP-AC17 | `test_day_spend_and_room` calls `daily_cap(setting)`, expects the default 50 with no setting, and `day_room` in `dev` and `stable` while `room` stays None in `dev`. The `PRP-AC16` level tests expect `propose` where a level was the default `file` (also for a bogus value and for a setting `trial`). The test of the proposal step is renamed: the `dev` ticket proposes (records `no_package`, so the reasons are `no_package`, `no_package`, `dry_run`). A comment carries PRP-AC17 | ✓ 2026-12-23 | |
| 1.6 | test | R2 | `plugins/tempergraph/engine/tests/test_loop_filing_state.py` | PRP-AC17 | The level with nothing declared is `propose`: the ticket assertion of `test_lfs_ac2_a_workflow_declaring_nothing_files_in_dev_and_in_stable` and the two `filing_level(plain, …)` expectations; the reason stays `none` and the filing stays `file`. A comment carries PRP-AC17 | ✓ 2026-12-23 | |
| 1.7 | test | R2 | `plugins/tempergraph/engine/tests/test_pr_later.py` | PRP-AC17 | The watch-only ticket of a workflow with no declared level holds `propose`; a comment carries PRP-AC17 | ✓ 2026-12-23 | |
| 1.8 | test | R2 | `plugins/tempergraph/engine/tests/test_pr_state.py` | PRP-AC17 | The watch-only ticket of a workflow with no declared level holds `propose`; a comment carries PRP-AC17 | ✓ 2026-12-23 | |
| 1.9 | test | R6 | `plugins/tempergraph/engine/tests/test_loop_hold_failure.py` | LOP-AC5 | `test_hlf_ac12_a_failing_hold_fails_no_run_and_records_no_error_text` allows the `loop_skipped` of step `propose` and no other (LOP-AC5 in a comment) | ✓ 2026-12-23 | a failing hold records no error text and skips no filing step |
| 1.10 | code | R2 | `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` | | Add `DEFAULT_LEVEL = "propose"` and use it in `autonomy()` as the level of a package that declares none or a value not in `AUTONOMY`; the machine's variable and the setting still only lower; restate the docstring | ✓ 2026-12-23 | |
| 1.11 | code | R1, R3 | `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` | | `propose()` takes `author` (default `proposer`) and passes it to each `record()` call; `record()` refuses `evals` edits for both and sets `review_only` for `proposer` and `loop` alike. The proposal's `spend` holds `sessions`, `reported` (the proposer step and the judge sessions) and `estimated` (`run.log.estimate` for a session with no reported cost), and the record is saved with it after each session, so that a later judge session that fails leaves the spend counted | ✓ 2026-12-23 | |
| 1.12 | code | R3, R8 | `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` | | `daily_cap(setting) -> float` drops the mode argument; add `day_room(t, root, now) -> float`, the room in every mode (a ticket with no cap takes `stable.daily_cap_usd`); `act` uses it for the check of `autonomy.min_room_usd` and caps a trial at `min(trial cap, max(day_room, 0))`; `room()` is unchanged, so judges and reviews are capped in `stable` mode only. Rewrite the module and function docstrings that call the limit `stable` mode's | ✓ 2026-12-23 | |
| 1.13 | code | R1, R6, R8 | `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` | | `act` no longer reads the mode. One `loop_skipped` per child in the order `level`, `dry_run`, `no_package`, `daily_cap`, `one_per_day`, `no_cluster` (no workflow-side cluster holds a finding of the run), `live_proposal` (some do and each has a live proposal), `refused` (a proposal not `drafted`, step `propose`, after `loop_proposed`; a refused trial, step `trial`, as today). `pick` tells the last two apart. The `"file"` fallback for a ticket with no level stays | ✓ 2026-12-23 | |
| 1.14 | code | R1, R3 | `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` | | Hold `durability_lock.exclusive(root / "locks" / "loop-proposal" / f"{workflow}.lock", timeout_s=0)` from the one-a-day check to the save of the proposal, `LockHeld` recording `one_per_day`; the trial and the pull request run outside it. Call `propose(..., author="loop")` and still set and save `author` `loop` | ✓ 2026-12-23 | |
| 1.15 | code | R3 | `plugins/tempergraph/engine/src/tempergraph/improve/child.py` | | Both callers of `autonomy.daily_cap` pass the setting alone, so every ticket holds the cap in either mode | ✓ 2026-12-23 | |
| 1.16 | code | R3, R8 | `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` | | When `trial()` got a `cap_usd`, it passes the capped value to `trial_grader` (and passes nothing otherwise); `trial_grader` gives it to `calibration.score` for arm A and the rest to arm B, and decides `aborted` when either score is `partial`; the TCO-B1 override stays | ✓ 2026-12-23 | |
| 1.17 | code | R3 | `plugins/tempergraph/engine/src/tempergraph/settings.py` | | Rewrite the comment of `daily_cap_usd`: it bounds the loop's own proposals and trials in every mode and the judges and reviews in `stable` mode (SIL-B20, LOP-B1) | ✓ 2026-12-23 | |
| 1.18 | code | R3 | `plugins/tempergraph/engine/src/tempergraph/contracts.py` | | Rewrite the comment of `WorkflowSpec.daily_cap_usd` in the same words; the field and its type are unchanged | ✓ 2026-12-23 | |

### Phase 2: An untried proposal says so and waits for a person

Goal: with D6 to D8, an untried proposal's record and pull request say that nothing measured it, a pull request that cannot open leaves the run unaffected, and `attention` lists the waiting proposal.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 2.1 | test | R4, R9 | `plugins/tempergraph/engine/tests/test_proposals.py` | LOP-AC6 | The pull request test plants a canary in the cluster run's request, feedback and finding text, and asserts that the untried proposal's record holds `untried` `true`, that the body says that nothing measured the change, holds no claim of improvement and holds no canary. Also: a proposal whose trial holds a pair does not hold `untried` `true`, one whose trial ends `aborted` before its first pair does, and a record written without the field is filled from its trials when read. A comment carries LOP-AC6 and AC 4 | ✓ 2026-12-23 | |
| 2.2 | test | R5, R9 | `plugins/tempergraph/engine/tests/test_loop_own_proposals.py` | LOP-AC7, LOP-AC8 | LOP-AC7: with a code host that refuses, one that cannot be reached, no `gh`, no `issue_repository` and no git checkout, the loop's proposal stays `drafted` with no pull request, the child ends without an error and the run's exit code is unchanged. LOP-AC8: `attention --json` holds it under `proposals` with `workflow`, `id`, `age_s`, `untried`, `command` and `state_root`, the text form prints it and not `Nothing is waiting on a person.`, it is gone once its pull request opens, a proposal of a person is not listed, an unreadable record is left out and nothing is written | ✓ 2026-12-23 | |
| 2.3 | code | R4 | `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` | | `record()` writes `untried: true`; `load_proposal` fills a record that lacks the field from `trials.all_trials` (false only when a trial of it holds a pair) | ✓ 2026-12-23 | |
| 2.4 | code | R4 | `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` | | `report_body` says `Not trialled: nothing measured this change.` with no trial, and `Nothing measured this change: its trial holds no pair.` for a trial with none; no other line claims improvement | ✓ 2026-12-23 | |
| 2.5 | code | R4 | `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` | | `trial()` and `trial_grader()` set the proposal's `untried` to `false` when the trial holds a pair, and never back to `true` | ✓ 2026-12-23 | |
| 2.6 | code | R5 | `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py` | | `act` opens both pull requests through one helper that turns `ProposalError` (no repository, no git checkout) into `open_error` in the `loop_opened` record, the proposal's state unchanged; `open_pr` is unchanged | ✓ 2026-12-23 | |
| 2.7 | code | R5 | `plugins/tempergraph/engine/src/tempergraph/observe/attention.py` | | `attention` always holds `proposals`, for each root, oldest first: `author` `loop`, state `drafted` or `shown_better`, no `pull_request`; each with `workflow`, `id`, `age_s`, `untried`, `command` (`tempergraph improve open <id>`) and `state_root`; each is read with `load_proposal`, an unreadable record is left out and nothing is written | ✓ 2026-12-23 | |
| 2.8 | code | R5 | `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py` | | The text form of `attention` prints each proposal after the items with id, workflow, state, `untried` when it is, and the command, and prints `Nothing is waiting on a person.` only when there is no proposal either | ✓ 2026-12-23 | |

### Phase 3: The skips are counted and the documents say the rule

Goal: with D10, `report --loop` counts the reasons of the proposal step, and the guide, the record index and one change note state the new default, the limit and the switch.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 3.1 | test | R7, R9 | `plugins/tempergraph/engine/tests/test_loop_own_proposals.py` | IMD-AC11 | Over a fixture state root, `report --loop` shows the proposals and how many the loop made, and `proposal_skips` counts each reason of the `loop_skipped` records of steps `propose` and `trial` inside the window, in text and in `--json`, counting no judges' record and no record before the window | ✓ 2026-12-23 | |
| 3.2 | test | R7 | `plugins/tempergraph/engine/tests/test_loop_report_reads.py` | IMD-AC11 | `expected_document` holds `"proposal_skips": {}` after each `skipped_daily_cap`; a comment carries IMD-AC11. The text golden is unchanged | ✓ 2026-12-23 | |
| 3.3 | chore | R7 | `plugins/tempergraph/engine/tests/golden/loop_report_reads.json` | | Add `"proposal_skips": {}` after each `skipped_daily_cap` | ✓ 2026-12-23 | |
| 3.4 | code | R7 | `plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py` | | Each workflow entry holds `proposal_skips` (reason to count, `loop_skipped` rows of steps `propose` and `trial` in the window) right after `skipped_daily_cap`; the text prints `  proposals skipped: <reason> <n>, …` only when there is one; `days capped` is unchanged | ✓ 2026-12-23 | |
| 3.5 | docs | R1, R2, R3, R4, R5, R7 | `plugins/tempergraph/docs/guides/improving-workflows.guide.md` | | Replace the sentence that `dev` mode has no daily limit: the limit (`daily_cap_usd`, 50 USD by default) bounds the loop's proposals and trials in every mode and skips judges in `stable` mode only. Say that the loop proposes by itself: the default level `propose`, one proposal a day for a workflow, no start with under 5 USD left, `loop_autonomy` `file` to stop it, the draft pull request that says nothing measured the change, the waiting proposal in `attention` and the reason counts in `report --loop` | ✓ 2026-12-23 | |
| 3.6 | docs | R10 | `plugins/tempergraph/docs/adr/README.md` | | Add the row of `the-loop-proposes-for-each-cause-it-finds-in-every-mode` with its title and status as the record states them | ✓ 2026-12-23 | |
| 3.7 | docs | R2, R3 | `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json` | | One entry under the next free id read at the edit, `audience` `operator`, `kind` `behaviour`, `breaking` true, `surface` `capability`, `migrate` action `owner`: the loop now drafts a change after a run in any mode, at most one a day per workflow; no proposal starts with under 5 USD left of `daily_cap_usd` (50 USD, the figure `stable` mode already uses, so there is no second number); `{"schema_version": 1, "defaults": {"run.loop_autonomy": "file"}}` in a settings file restores filing without proposals | ✓ 2026-12-23 | |

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/temperspec-tgraph && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`
- `python .github/check-versions.py --base origin/main --head HEAD`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/tempergraph/engine/tests/test_loop_own_proposals.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 2 | `plugins/tempergraph/engine/tests/test_loop_own_proposals.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 3 | `plugins/tempergraph/engine/tests/test_loop_own_proposals.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 4 | `plugins/tempergraph/engine/tests/test_proposals.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 5 | `plugins/tempergraph/engine/tests/test_loop_own_proposals.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 6 | `plugins/tempergraph/engine/tests/test_loop_own_proposals.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 7 | `plugins/tempergraph/engine/tests/test_loop_own_proposals.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 8 | `plugins/tempergraph/engine/tests/test_loop_own_proposals.py` | `cd plugins/tempergraph/engine && python -m pytest` |

## 4. Docs to update

- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: it says `dev` mode has no daily limit (now the limit bounds proposals and trials in every mode, and skips judges in `stable` only), and it does not say that the loop proposes by itself: the default `propose`, one a day, `loop_autonomy` `file` to stop it, the untried pull request, the list in `attention` and the reason counts in `report --loop`
- `plugins/tempergraph/docs/adr/README.md`: the new record `the-loop-proposes-for-each-cause-it-finds-in-every-mode` has no row
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json`: one entry under the next free id read at the edit, `audience` `operator`, `kind` `behaviour`, `breaking` true, `surface` `capability`, `migrate` action `owner`; it says the loop now drafts a change after a run in any mode, at most one a day per workflow; that no proposal starts with under 5 USD left of `daily_cap_usd` (50 USD, the figure `stable` mode already uses, so there is no second number); and that `{"schema_version": 1, "defaults": {"run.loop_autonomy": "file"}}` in a settings file restores filing without proposals
