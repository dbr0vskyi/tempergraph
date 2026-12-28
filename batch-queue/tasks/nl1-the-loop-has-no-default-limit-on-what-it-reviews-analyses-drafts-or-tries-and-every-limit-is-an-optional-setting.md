The self-improvement loop has no built-in limit on how much it reviews, analyses, drafts or tries: every money or count cap is an optional setting with no default, what the loop spent is always shown, and the thresholds that decide what counts as evidence stay as they are (owner, 2026-12-28; issues: #727)

Ready (2026-12-28), small to medium, one run, target 25 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests; fixtures are made by the tests.

Start note (operator, 2026-12-28). The owner's words, on the loop drafting fixes: "Remove limit for drafting issues, we discussed previously there should not be limits, including by default, we could set them but it's optional and might be used by some consumers." Earlier (2026-12-24): no count caps on what the loop reports or proposes; duplicates are to be found by root cause instead. The run's `loop_issue_cap` already works this way (LIC: a setting with no default); this request does the same for the other caps. Everything else in this file is the operating agent's wording. Spec first. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Known to bear on it, read before the plan: `improve/params.py` and every reader of the parameters named below; `loop-own-proposals.spec.md` (the daily limit, LOP), `self-improvement.spec.md` (SIL-B19, SIL-B20), `session-review.spec.md` (the review's budget and the sessions it skips), `cause-analysis.spec.md` (CAN-B25), `improvement-proposals.spec.md`, the trial specs, `cause-prebinding.spec.md` (`RELATED_MAX`), `loop-issue-cap.spec.md` (LIC, the model to follow), `improvement-data.spec.md` (IMD-B23: a parameter's provenance), `run-settings-and-overrides.spec.md` (how a setting is given and shown), `loop-report-fields.spec.md` and the loop report.

## The parameters, sorted by one question: does the number stop the loop from doing its work, or does it decide what counts as evidence?

Caps: they stop work, so they lose their default (criterion 1):

| Parameter | Default today | What it stops |
|---|---|---|
| `stable.daily_cap_usd` | 50 | proposals and their judges in `stable` mode, per day |
| `autonomy.min_room_usd` | 5 | a proposal when less than this is left under the daily cap |
| `analysis.cap_usd` | 5 | one cause analysis |
| `trial.cap_usd` | 200 | one trial |
| `trial.monthly_cap_usd` | 500 | trials in a month |
| `review.run_cap_usd.dev`, `.stable` | 5, 2 | the session review of one run |
| `review.run_share.dev`, `.stable` | 0.25, 0.1 | the session review as a share of the run's cost |
| `review.max_sessions.signals` | 3 | sessions reviewed for signals |
| `RELATED_MAX` (prebinding) | 5 | related issues and proposals named on a new issue |

Measured: over 30 days one machine's session review skipped 250 sessions for its budget (662 skip events).

Thresholds: they decide what counts as evidence and stay (criterion 4): `pattern_rule.*`, `base_rate.*`, `rate.min_runs`, the `cost.*` rule thresholds, `reliability.*`, `judge_counts.min_cases`, `trial.min_pairs`, `trial.noisy_floor`, `route.*`, `retry_burst.min_retries`, `environment.min_machines`, `digest.judge_read_share`, the windows and ages (`*.window_days`, `mute.days`, `outbox.max_age_days`, `labels.rerun_days`, `lost_runner.window_days`), `outcome.audit_every`, `cost.every_n_exits`. Size bounds of one model session's input (`review.max_input_tokens`) stay too: they keep a session inside its model's context and stop no work.

## Acceptance criteria

1. Each cap of the table above has no default: with nothing set, the loop reviews every session it plans, analyses, drafts and tries with no money or count bound, in every mode. Each stays a setting a person or a package may give (the scope and the way to give it as `loop_issue_cap` has), shown by `config show` with its layer, and a value that is given is honoured exactly as today.
2. Nothing is hidden by the change: the loop report and `loop_summary` show what the loop spent, per kind of work, with no cap and with one, and a run's exit line names the loop's spend when it is not zero. A cap that is set and reached still records what it held back, as today.
3. A parameter record says which kind it is (cap or threshold) and why, so that a new parameter cannot be added without that word; a test fails on a parameter with none, and on a cap with a default.
4. The thresholds and size bounds named above are unchanged: fixtures of the rules that read them give the same findings before and after.
5. The specs and the guide say it in one place: the loop has no limit unless you set one, how to set one, and what it costs on one machine (from the store's records, no figure pinned in a test).
6. Tests, generic and model-free, each failing at the base: a fixture run whose reviews would exceed today's run cap, reviewed whole with no cap set; the same with the cap set, held as today; a `stable` workflow drafting with no daily cap; an analysis and a trial with no cap; a new issue naming more than five related items, all of them, ordered as today; the parameter record test of criterion 3. No test starts a live model session or pins a fixed change note id.
7. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines. A decision record that states one of these defaults gets a new proposed record beside it; no accepted record is rewritten.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: one note in the open engine version's change notes, next free id read at the run's base, written for a user: the improvement loop no longer stops at built-in spending or count limits; set one if you want it; its `line` within 25 words and 200 characters.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

The thresholds; what the loop files (the same-root-cause reading is `dc2`); a package's own limits.

Must not run beside: a run that edits `improve/params.py`, `improve/review.py`, `improve/autonomy.py` or `improve/proposals.py` (`dc2`, `rv2`, `i282`, `vl1`).
