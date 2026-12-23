---
task: pa1
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/loop-own-proposals.spec.md, plugins/tempergraph/docs/specs/improvement-proposals.spec.md, plugins/tempergraph/docs/specs/self-improvement.spec.md, plugins/tempergraph/docs/specs/improvement-data.spec.md]
---

# Plan: the loop proposes in every mode under a daily limit

## 0. Hand-off

- Triage note: `plugins/tempergraph/docs/tasks/pa1.triage.md`; hand-off: `plugins/tempergraph/docs/tasks/pa1.handoff.md`
- Specs read: the four of the front matter, and the record `the-loop-proposes-in-every-mode-under-a-daily-limit.adr.md`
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

### Phase 2: An untried proposal says so and waits for a person

Goal: with D6 to D8, an untried proposal's record and pull request say that nothing measured it, a pull request that cannot open leaves the run unaffected, and `attention` lists the waiting proposal.
Weight: light

### Phase 3: The skips are counted and the documents say the rule

Goal: with D10, `report --loop` counts the reasons of the proposal step, and the guide, the record index and one change note state the new default, the limit and the switch.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/temperspec-tgraph && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`
- `python .github/check-versions.py --base origin/main --head HEAD`

## 4. Docs to update

- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: it says `dev` mode has no daily limit (now the limit bounds proposals and trials in every mode, and skips judges in `stable` only), and it does not say that the loop proposes by itself: the default `propose`, one a day, `loop_autonomy` `file` to stop it, the untried pull request, the list in `attention` and the reason counts in `report --loop`
- `plugins/tempergraph/docs/adr/README.md`: the new record `the-loop-proposes-in-every-mode-under-a-daily-limit` has no row
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json`: one entry under the next free id read at the edit, `audience` `operator`, `kind` `behaviour`, `breaking` true, `surface` `capability`, `migrate` action `owner`; it says the loop now drafts a change after a run in any mode, at most one a day per workflow; that no proposal starts with under 5 USD left of `daily_cap_usd` (50 USD, the figure `stable` mode already uses, so there is no second number); and that `{"schema_version": 1, "defaults": {"run.loop_autonomy": "file"}}` in a settings file restores filing without proposals
