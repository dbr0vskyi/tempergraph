# Hand-off: g4a

## Problem

The seconds a gate's check may take are a fixed gate field (`check_timeout_s`, 1,800 s) that no operator layer and no outcome declaration reaches, and the check preview falls back to 1,800 s. A pause for a command killed at its limit gives the seconds given, the seconds run and the last finished duration, and nothing of the other run on the machine, the wait for the turn, what the command had printed or where its output is. Discovery wrote the limit as a unit setting (1 to 14,400 s, default 1,800 s) owned by a new spec, gave the outcome gate the same setting with its declared value in `outcome.json`, and added four facts to the pause and the detail of a killed command.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/check-time-limit.spec.md` (CLIM-B1, CLIM-B2, CLIM-B3, CLIM-B6; CLIM-AC1, CLIM-AC2, CLIM-AC5): the key `check_timeout_s` at scope `<unit>`, its range and default, the layers, the row in `config show`, the refusal before spend, the declared layer and its refusal at validation, and the rule that a step session cannot change it.
- G2: `plugins/tempergraph/docs/specs/check-time-limit.spec.md` (CLIM-B4; CLIM-AC3): the outcome gate is the unit `outcome`; its declared value is the optional `check_timeout_s` of `outcome.json`.
- G3: `plugins/tempergraph/docs/specs/check-time-limit.spec.md` (Purpose, CLIM-B5; CLIM-AC4): the limit is on the settable side of the overrides record, and why (a command that fails fails at every limit, a command ended at the limit pauses the gate, KIL-B4); an override that names a check or a criterion stays `not_a_setting` (RST-B5). No decision record is written: the accepted record lists "limits" as settable and its assumption A1 holds for seconds.
- G4: `plugins/tempergraph/docs/specs/check-time-limit.spec.md` (CLIM-B7; CLIM-AC6), with the wording of `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` (CHK-B10, CHK-B16: "the gate's check limit") and `plugins/tempergraph/docs/specs/killed-commands.spec.md` (KIL-B9: "the gate's check limit in force") changed to match: the check, the preview and the run alone after `retry` run under the limit in force.
- G5: `plugins/tempergraph/docs/specs/killed-commands.spec.md` (KIL-B6, KIL-B18, KIL-B19, KIL-B21; KIL-AC5, KIL-AC12, KIL-AC14): `waited_s` and `overlapped` in each entry and in the detail line.
- G6: `plugins/tempergraph/docs/specs/killed-commands.spec.md` (KIL-B6, KIL-B20, KIL-B21; KIL-AC13, KIL-AC14): `reported_failure` and `output_path` in each entry and in the detail line, no argument text; a command that later finishes in its run alone is judged by the check as KIL-B11 says.
- G7: no document change. `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` CHK-B12 ("ending the whole process tree on expiry", with the scenario of a child that outlives its parent) and CHK-AC2 already state that a hung command is ended with its tree at its limit; CLIM-B7 and CLIM-AC6 prove it for the limit in force at each layer. The Windows branch of the code differs from CHK-B12 (see Left to the plan).

## Uncertainties closed

- U1: Owner: answered b, a range of 1 to 14,400 s with the default staying 1,800 s. The answer is the recorded one of the previous review (caller agent, reason `request`); the answers file of the pause is outside the folders this session may read (issue #287), so the answer is taken from that record and not from the default. It is written in CLIM-B1 and CLIM-B3.
- U2: Answered: one key serves every gate. In `plugins/tempergraph/engine/src/tempergraph/settings.py` (lines 199-201, 712-714, 887-890) a gate's `retry_budget`, `loop_budget` and `on_budget_spent` are catalog keys whose `workflow:unit` layer is the gate's own field (RST-B19, RST-B22), so `check_timeout_s` follows that pattern at scope `<unit>` (CLIM-B1, CLIM-B2). The outcome gate is the unit `outcome` that `plugins/tempergraph/engine/src/tempergraph/run/outcome.py` builds (lines 146-173), so the same key serves it; its declared value is read from `outcome.json`, the only place a workflow declares that gate, because WFM-B8 refuses a declared unit named `outcome` (CLIM-B4).
- U3: Answered: `plugins/tempergraph/engine/src/tempergraph/run/outcome.py` (lines 60-99) reads named keys of `outcome.json` with `data.get`, checks for no unknown key and has no slot in `OutcomeSpec` for a new one (`plugins/tempergraph/engine/src/tempergraph/contracts.py`, line 1015), so a new field is accepted and dropped unless it is read; `outcome_unit` (lines 146-173) builds the gate with `loop_budget=1` and `retry_budget=0` and no limit; `plugins/tempergraph/engine/src/tempergraph/run/runner.py` applies `effective_spec` at lines 198 and 234 and calls `with_outcome` after it at line 1129, so no settings value reaches the compiled outcome unit. CLIM-B3 and CLIM-B4 state the behaviour; the plan adds the slot, the read, the validation and the order.
- U4: Assumed: the facts are per command, read from the turn's own state at two moments. `overlapped` is true when a run other than the command's own held the machine's turn when the command started or when it was killed (KIL-B19), and `waited_s` is the command's own wait (KIL-B18); the criterion's "or waited for" is read as the command's own wait, because the turn file names only its holder (`plugins/tempergraph/engine/src/tempergraph/run/command_turn.py`, lines 87-107) and no file records who waits or who held the turn between the two moments. If wrong: a record of every take and every waiter is written in the turn folder, and the facts of a command that never asks for the turn widen the data.
- U5: Assumed: `reported_failure` is true when a line of the output written before the kill matches the `summary_pattern` that the command's prefix declares (CHK-B12), and false when the prefix declares none (KIL-B20). No code reads `summary_pattern` (`plugins/tempergraph/engine/src/tempergraph/run/commands.py`, lines 212-214 keep the last 40 lines only) and no declaration carries it (the allow-list holds plain prefixes, CHK-B11), so the triage assumption A3 holds only in part. If wrong: a prefix whose pattern also matches passing lines is reported as having failed, and a separate failure pattern per prefix is needed.
- U6: Answered: criterion 4 says the three cases "read differently from these facts alone" (`batch-queue/tasks/g4a-gate-limit-settable-and-reported.md`, line 28), and no file states a threshold for a killed command (KIL-B6 to KIL-B8 give `limit_s`, `elapsed_s` and `last_finished_s` and no label), so the spec writes facts only and no class or threshold (KIL-B18, KIL-B19, KIL-AC12).
- U8: Answered: `.claude/rules/temperspec/spec.rule.md` (lines 98-100) lets a spec that would pass the budget be split by capability, and `plugins/tempergraph/docs/specs/loop-issue-cap.spec.md` (ICAP-B1) is the precedent of a spec that owns a key and its range. The limit has its own spec, `check-time-limit.spec.md`. The check contract spec shrank by 25 bytes (30,692 bytes of 30,720; CHK-B10 and CHK-B16 reworded, "default 1800 s" now stated once, in CLIM-B1). The settings spec is untouched (30,681 bytes): a row under its `Does not own` would have taken it 49 bytes over, and the other keys owned elsewhere (TRN-B6, LTG-B4, KIL-B13) have none. The killed-commands spec took the new facts (about 26,800 bytes of 30,720, 205 lines). The overview, which names every spec in its Purpose and was 2 bytes under its cap, names the new spec and is 30,714 bytes after trimming wording of eight other index lines. The sizes were counted with the search tool, the preview having reached its limit of three calls.

## Changed documents

- `plugins/tempergraph/docs/specs/check-time-limit.spec.md`: new (CLIM-B1 to CLIM-B7, CLIM-AC1 to CLIM-AC6)
- `plugins/tempergraph/docs/specs/killed-commands.spec.md`: KIL-B6 and KIL-B9 changed; KIL-B18 to KIL-B21 and KIL-AC12 to KIL-AC14 added; KIL-AC5 names `output_path`; a `Depends on` row for the new spec
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: CHK-B10 and CHK-B16 name the gate's check limit and no longer state its default (CLIM-B1 does); 25 bytes smaller, no row added
- `plugins/tempergraph/docs/specs/overview.spec.md`: one line names the new spec in the Purpose list (the engine's `test_the_overview_names_every_spec` requires it); the file was 2 bytes under its cap, so words were trimmed from the index lines of `workflow-change-report`, `artifact-review-view`, `review-repeats`, `loop-issue-cap`, `schedule-timing-formats`, `engine-identity`, `loop-filing-state` and `cause-analysis` (1 to 38 bytes each, no meaning dropped); the file is now 30,714 bytes. This compression is collateral and reported here

## Decisions

- U1: answered b (1 to 14,400 s, default 1,800 s)
- Assumption A1 of the triage holds: the limit of a check is on the settable side of `overrides-never-change-what-verifies-the-work`, so there is no conflict and no new record; the record is read as accepted (the base holds it, A2) and its body is not edited
- Assumption A3 of the triage is wrong in part: `summary_pattern` has no reader and no declaration (U5), so the plan builds both
- Assumption A4 holds: no spec is `Kind: architecture`
- The key is `check_timeout_s` at scope `<unit>` only, with no `steps` scope, so that no blanket key reaches the compiled outcome unit, whose other values OUT-B15 fixes; an operator names each unit, and `outcome` for the outcome gate
- `outcome.json` carries the outcome gate's declared limit; OUT-B8 is not edited (its sentence is already over 500 characters and the spec for a key owns its declarations, as ICAP-B16 does), so a reader of OUT-B8 finds the field through CLIM-B4

## Inferred behaviours

- CLIM-B1 (a unit whose gate declares no check refuses the key as `setting_not_for_kind`): read in `plugins/tempergraph/engine/src/tempergraph/settings.py` (line 377 refuses a unit-scope key for a unit kind the key does not take) and RST-B32; the task asks for the limit on gates whose check runs commands
- CLIM-B2 (a gate's declared value is the `workflow:unit` layer, below every layer a person sets): read in `plugins/tempergraph/engine/src/tempergraph/settings.py` (lines 712-714, the gate budgets) and RST-B22
- CLIM-B3 (a declared value outside the range is refused at validation, the outcome file included): read in `plugins/tempergraph/engine/src/tempergraph/model/validate.py` (lines 459-460, a positive integer today) and WFM-B10; the upper bound is the owner's answer
- CLIM-B7 (a `retry` answered with `--set` runs the command alone under the new value): RST-B26 and the scenario of RST-B4 (`resume --decision retry --set`)
- KIL-B19 (two moments, a run other than the command's own): read in `plugins/tempergraph/engine/src/tempergraph/run/command_turn.py` (lines 53-62, 75-78, 87-107) and TRN-B18; U4 is the assumption behind it
- KIL-B20 (false when the prefix declares no `summary_pattern`): U5 is the assumption behind it

## Open questions

- What counts as a failure that a killed command had reported (U5)? Options: a) a line of its output matches the `summary_pattern` its prefix declares; b) a new pattern per prefix that names failing lines only; c) the check names the failure in a finding. Until answered: a
- Should `overlapped` also say that another run's command waited behind this one, and cover a hold that began and ended between the two moments (U4)? Options: a) the two moments only; b) a record in the turn folder of every take and every waiter. Until answered: a

## Left to the plan

- U7 (Detail): a thread resumed after the workflow's declared limit changed (MIG-B15): RST-B26 sends the workflow layers to the content resumed on, and the `workflow_changed` notice names units whose limits changed; the plan checks that a changed `check_timeout_s` is among them. A thread paused before this change has entries and rows with none of `waited_s`, `overlapped`, `reported_failure` and `output_path`: the plan decides what the pause, the detail and `retry` read of such an entry
- The unit kinds the key is valid for: `targets` in `plugins/tempergraph/engine/src/tempergraph/settings.py` (lines 757-798) reaches the kinds in `SESSION_KINDS` and a script's `timeout_s`, while the gate of a script or council unit can declare a check; the refusal for a unit with no check (CLIM-B1) needs the same rule
- The compiled `outcome` unit is added after the settings are applied (`plugins/tempergraph/engine/src/tempergraph/run/runner.py`, lines 198, 234, 1129). Making it visible to `resolve` would expose its other unit keys (`retry_budget`, `model`), whose values OUT-B15 fixes: only the limit is settable there
- `parse_outcome` drops an unknown key and `OutcomeSpec` has no slot: add the slot and the read; the finding code for an out-of-range value in `outcome.json` is the plan's (a new code goes into OUT-B22 and OUT-AC1 in the same change, which this run did not edit)
- `plugins/tempergraph/engine/src/tempergraph/model/validate.py` (lines 459-460) takes any positive integer: add the upper bound; the preview in `plugins/tempergraph/engine/src/tempergraph/run/selfcheck.py` (line 108) falls back to 1,800 when the ticket's document holds no limit, a second default
- `summary_pattern` and `finished_exit_codes` are named by CHK-B12 as per-prefix fields of the allow-list entry, but no code reads them and `no_reuse_exit_codes` is read from the context that tests fill; the plan decides how a prefix declares `summary_pattern`, and builds the tail's matching lines that CHK-B12 describes (`plugins/tempergraph/engine/src/tempergraph/run/commands.py` keeps the last 40 lines only)
- Where the per-command facts live: `CommandRun` holds flags only and `_take` adds a wait to a check-wide total (`plugins/tempergraph/engine/src/tempergraph/run/checks.py`, lines 300-303); `overlapped` needs a read-only look at the turn for a command that never asks for it (lines 275-280, 292-293) and for a context with no turn; whether `command_runs.jsonl` rows (KIL-B2) carry the facts is the plan's
- `output_path` is an absolute path in a run today (`plugins/tempergraph/engine/src/tempergraph/run/commands.py`, line 182); whether the entry holds that path or one under the thread's folder, and how it is scrubbed, is the plan's
- Documents that name the facts of a pause and go false when they are added: `plugins/tempergraph/docs/guides/running-workflows.guide.md` (line 82), `plugins/tempergraph/skills/run/references/pauses.md` (lines 12-13), `plugins/tempergraph/skills/troubleshoot/references/judge-and-gate.md` (line 21)
- CHK-B12 and CHK-AC2 name a Windows job object, and `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 203-204) kills only the process on Windows: a difference outside this task that the plan may leave
- A limit that a resume changes applies to the next check, the next preview and the next run alone; a check already running keeps its limit, and a worker is ended at the limit plus 30 s as CHK-B16 says
- Tests use limits of seconds: the outcome fixture proves the file's value and the flag's value by a command that takes 4 s under 2 s and under 60 s (CLIM-AC3), not by the 1,800 s default

## Reach

- `plugins/tempergraph/engine/src/tempergraph/run/command_turn.py` (lines 53-128): `_held`, `try_acquire` and `acquire` give the holder and the wait that `overlapped` and `waited_s` read
- `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 77-106, 176-215): `CommandRun` and `run_command`, which write the output file, the tail and the kill
- `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 317-318): copies the entries of a killed command into the payload of the pause
- `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (lines 637, 656-676): builds the pause block and its line for each entry
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 1207-1228, 1636-1650, 1716-1769, 2343): sets and copies `command_killed`, and runs the commands alone under the limit
- `plugins/tempergraph/engine/src/tempergraph/run/check_worker.py` (lines 31-37, 121, 145, 175): carries the limit to the worker and adds the 30 s of grace
- `plugins/tempergraph/engine/src/tempergraph/api.py` (lines 154-159) and `plugins/tempergraph/engine/src/tempergraph/contracts.py` (line 162): the gate's declared field and its default
- `plugins/temperspec-tgraph/workflow/temperspec/__init__.py` (lines 150-158): a package's gate that declares its own `check_timeout_s`; a package file, not part of this change

## Reading list

- `plugins/tempergraph/docs/specs/check-time-limit.spec.md` (CLIM-B1 to CLIM-B7, CLIM-AC1 to CLIM-AC6): the behaviours the plan implements for the limit
- `plugins/tempergraph/docs/specs/killed-commands.spec.md` (KIL-B6, KIL-B9, KIL-B12, KIL-B18 to KIL-B21, KIL-AC5, KIL-AC12 to KIL-AC14): the facts of a killed command and the run alone
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` (CHK-B10, CHK-B12, CHK-B16, CHK-B17): the command's limit and tail, the worker's limit and the preview
- `plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md` (RST-B5, RST-B9, RST-B22, RST-B26, RST-B31, RST-B32): layers, resume, the config verb and the refusals the key joins
- `plugins/tempergraph/docs/specs/run-outcome.spec.md` (OUT-B8, OUT-B15, OUT-B22, OUT-AC1): the outcome file, the outcome gate and the validation codes
- `plugins/tempergraph/docs/specs/command-turns.spec.md` (TRN-B1, TRN-B2, TRN-B5, TRN-B15, TRN-B17, TRN-B18): the turn, the wait and the commands of one run
- `plugins/tempergraph/docs/specs/commands-left-to-the-gate.spec.md` (LTG-B5, LTG-B8): what the preview prints and when a command is long
- `plugins/tempergraph/docs/specs/workflow-model.spec.md` (WFM-B8, WFM-B10): the refusal of a unit named `outcome` and of a bad timeout at validation
- `plugins/tempergraph/docs/adr/overrides-never-change-what-verifies-the-work.adr.md` (lines 16, 38): the Decision that lists limits as settable and the assumption that an override cannot make a failing gate pass; its body is not edited
- `plugins/tempergraph/engine/src/tempergraph/settings.py` (lines 189-241, 277-281, 340-354, 691-730, 757-798, 805-842, 861-893): the catalog, the refusal of what verifies the work, the workflow layer, the targets, the resolution and the application to the gate
- `plugins/tempergraph/engine/src/tempergraph/run/outcome.py` (lines 60-99, 146-181): reads the outcome file and builds the outcome gate
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 190-234, 1129): where settings are applied and where the outcome unit is added
- `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 160-171, 1015-1025): `GateSpec` and `OutcomeSpec`
- `plugins/tempergraph/engine/src/tempergraph/model/validate.py` (lines 456-460): validation of the gate's limit
- `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 84-123, 275-309, 593-637, 686-695): the context, the turn and the wait, the entries of a killed command and the deadline
- `plugins/tempergraph/engine/src/tempergraph/run/selfcheck.py` (lines 40-50, 65-110): the ticket and the limit the preview runs under
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 1716-1769): the run alone and its limit
- `plugins/tempergraph/engine/tests/test_command_killed.py` (lines 118, 285, 621-653): fixtures that pass the limit as an argument and set `no_reuse_exit_codes`
