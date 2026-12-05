---
task: g2b
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/command-turns.spec.md, plugins/tempergraph/docs/specs/killed-commands.spec.md, plugins/tempergraph/docs/specs/commands-left-to-the-gate.spec.md, plugins/tempergraph/docs/specs/script-units-and-hybrid-steps.spec.md]
---

# Plan: a command waits for the machine's turn only when recorded long or declared long, and every finished command leaves a duration row

## 0. Hand-off

- Triage note: `docs/tasks/g2b.triage.md`
- Hand-off: `docs/tasks/g2b.handoff.md`
- Specs read: `command-turns.spec.md` (TRN-B1, TRN-B2, TRN-B8, TRN-B16, TRN-B25 to TRN-B27, TRN-AC1, TRN-AC5, TRN-AC10, TRN-AC13, TRN-AC14), `killed-commands.spec.md` (KIL-B1, KIL-B7, KIL-B22, KIL-B23, KIL-AC15), `commands-left-to-the-gate.spec.md` (LTG-B3, LTG-B8, LTG-AC8), `script-units-and-hybrid-steps.spec.md` (SCR-B13, SCR-AC9), `check-contract-and-command-runs.spec.md` (CHK-B13), all under `plugins/tempergraph/docs/specs/`. Record: `plugins/tempergraph/docs/adr/a-command-takes-the-machines-turn-only-when-known-or-declared-long.adr.md` (written by discovery; no row of this plan touches a record).
- Extra files opened beyond the reading list, and why: the test files that hold the replaced rule or the row count (`test_command_turn_overlap.py`, `_runs.py`, `_checks.py`, `_scripts.py`, `_worker.py`, `_gate.py`, `test_killed_command_facts.py`, `test_command_killed.py`, `test_check_at_base.py`, `test_checks.py`, `test_commands_left_to_the_gate.py`, `tests/fixtures/turn_checks.py`, `tests/fixtures/killing_checks.py`; under `plugins/tempergraph/engine/tests/`) to find each test the change breaks; `test_command_turn_text.py` (the home of the text tests); `run/nodes.py` lines 1334-1349 and 1962-1986 (the script context carries `reuse_store`, so a script's command already reaches the row writer); `CONTRIBUTING.md`, `tempergraph.regenerations.json` and the 0.11.0 change note (where change notes live, and that they are bookkeeping); `docs/plans/g2.plan.md` (the earlier thread's plan: format and its phases); `plugins/tempergraph/skills/run/references/pauses.md` and `skills/troubleshoot/references/judge-and-gate.md` (they state no rule on which commands are long, so no row).
- Why this design: one place decides whether a command takes the turn (`CheckContext._long`) and one place writes the rows (`CheckContext.run`, `_run_at_base`, `run_alone`). `_long` becomes: false with no turn; true when the repository's `long_commands` (read from `tempergraph.commands.json` in the workspace at each start, matched on the command's words) begins the command; else true when the thread's rows show a kill or a run over `short_share`; else false. The rows are written where a kill's row is, for every finished command. `is_short` and `is_long` keep their meaning so the tests that pin them pass unchanged. The check worker needs no new field: it reads the declaration from the workspace folder its context already carries.
- Why `complex`: about 13 files (two source files, the repository's declaration, eight test files, the guide and one spec scenario), over 10; more than 6 test rows; 4 phases; phase 3 has two-run tests of about 130 s each, marked heavy. The expand step writes the rows and the proof table.
- Settled from the hand-off's `Left to the plan` and the triage's `Detail` rows:
  - U5 (cost of a row per command, 20 or more per check): a call that asked for reuse writes its row with the key it already made; any other call writes its row with an empty key and `no_reuse: true`, so no tree is hashed for a duration row (`reuse_key` reads every file) and `_stored` (which skips `no_reuse` and never matches an empty key) cannot return it (KIL-B23). The file is read whole at each start by `store_rows`, with no cache, because a row written by this context or another item must count at the next start; a thread's file holds one task's commands. The code report states the time of 20 calls. Covered by R4, R5, R9.
  - A duration row of a preview carries none of the `preview`, `unit`, `item` and `visit` fields: LTG-B2 reads kills only (`visit_kill`), LTG-B3 reads `latest_record`, which takes any row. Covered by R4, R8.
  - Where the declaration is read: a function beside `repository_commands` in `run/commands.py`, list form only, entries of plain words (`_plain`), de-duplicated, at most `REPO_COMMANDS_MAX`; a missing file, text that is not JSON or another `schema_version` declares nothing; it adds nothing to the allow-list and leaves `repository_commands` and `audit/host.py` as they are. The match is on the command's words after any `cd <folder> &&` (a script's `ResolvedCommand` has its program as prefix; an allow-listed prefix never consults the file), whole words only. At the base the file is the workspace's (TRN-B27). Covered by R1, R3.
  - Docstrings of `is_long`, `is_short`, `_recorded_heavy`, `_long`, `_preview_take`: "long" is for the turn, "heavy" for the preview. Covered by R8.
  - Tests that hold the replaced rule: `test_long_command_rule.py` (the third test, lines 35-50, asserts `_long` for a command with no record), `test_command_turn_checks.py` (no-record waits, lines 134-160; the preview that leaves a no-record command, lines 200-211), `test_command_turn_runs.py` (no record waits, lines 136-153), `test_command_turn_overlap.py` (`seeds=()` pair), `test_command_turn_scripts.py` (`_run` with no seed). Each gets the declaration added (`_commit_naps` takes `declared`, true when a test seeds no row; a test over a repository object writes `tempergraph.commands.json` into the workspace) and no assertion is weakened. `test_command_turn_gate.py`, `_worker.py` and `test_killed_command_facts.py` seed long rows or kill, and pass as they are. `test_command_killed.py`, `test_check_at_base.py`, `test_commands_left_to_the_gate.py` run to show the new rows break none of their counts.
  - A lost row: `_store` swallows a write error; the next start is unprotected for that command. Two items append to one file, one line for each write. Covered by R4.
  - No row names the change note, the version files or `.claude/`: the change note belongs to the merge (bookkeeping, as the earlier thread's plan held). Its content: a command the repository declared long (`long_commands` in `tempergraph.commands.json`), and one whose records show it long, can wait for another run's command, bounded by `run.command_turn_wait_s` (3,600 s); a command with no record and no declaration starts at once; a run alone sees nothing; every finished command leaves a duration record; the setting `run.command_turn_short_share` (0.25); #438, #439 and #440 stay open.
  - Owner decision G7/U1 (accepted by the operator under the owner's mandate, asked as Q51): the first start of an undeclared long command is unprotected; no row of this plan protects it.
  - Open question of the hand-off (four older record pairs without pointer lines): untouched, nothing here depends on it.
- Truth ranking: the specs and the record say the rule; where the CHK-B13 scenario says a run listed in `no_reuse_exit_codes` "was not stored", the code now stores its duration, so Docs to update lists that scenario.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1, AC 5 | A command is long when the repository lists a prefix of its words under `long_commands` in `tempergraph.commands.json` at the workspace root, or when the thread's rows hold a run of it that was killed or took more than `command_turn_short_share` of the seconds it can be given; every other command, one with no record and no declaration included, is not long; the repository's own file marks `pytest`, `python -m pytest` and `python3 -m pytest` and no other prefix | TRN-B25, TRN-B27, TRN-AC14 |
| R2 | AC 1 | A command that is not long starts at once while another run's long command holds the turn, in a gate's check and as a script unit's command, with no `turn_wait` record, no run marked `turn_spent` and no pause; two real runs started together show it | TRN-B2, TRN-AC13, SCR-B13, SCR-AC9 |
| R3 | AC 1, AC 3 | A declared command waits at its first start, and a command recorded or declared long takes the turn at every start (a declared command with a 1 s row too), so two runs' long commands never overlap and neither is killed at its limit | TRN-B1, TRN-B27, TRN-AC1, TRN-AC14 |
| R4 | AC 2 | Every finished command leaves one row, in a check, a preview, at the base, as a script's command and in a run alone, whether or not the call asked for reuse, before the call returns; a command answered from an earlier run and one a preview leaves to the gate leave none | KIL-B22, KIL-AC15 |
| R5 | AC 2 | A row left by a call that asked for no reuse, or whose exit code its prefix lists in `no_reuse_exit_codes`, is never returned as reused, in the workspace or at the base; a call with `reuse=True` is answered from a finished row it left | KIL-B23, KIL-AC15 |
| R6 | AC 2 | A command that ran for 1 s and was started without reuse does not take the turn at its next start while another run's long command holds it, and one whose recorded run took more than the share does | TRN-B25, TRN-AC13 |
| R7 | AC 3 | Two runs whose commands are recorded at 0.5 and 0.8 of their limit run them one after the other and neither is killed; a script's command and a run alone take the turn; a run alone on the machine starts every command at once under the same limits with no wait in its records, and its previews start and leave the same commands as before; the named test files pass unchanged but for the declaration added or a seeded row removed | TRN-B1, TRN-B18, TRN-AC1, TRN-AC10 |
| R8 | AC 3 | A preview starts no long command (recorded or declared) while another run holds the turn, leaves it to the gate and never waits, and starts a command that is not long; whether the preview leaves a command for its records (heavy) is decided by the latest record and `self_check_defer_share` alone, whether or not the command is long for the turn | TRN-B16, TRN-AC10, LTG-B3, LTG-B8, LTG-AC8 |
| R9 | AC 4 | A check that calls an undeclared quick command twenty times while another run holds the turn for a declared long command records no `turn_wait`, marks no run `turn_spent` and causes no `machine_busy` pause, and the check's own time holds no wait | TRN-B2, TRN-AC13 |
| R10 | AC 5 | The guide says that the first start of a command the repository declared long can wait for another run's command and that `run.command_turn_wait_s` (3,600 s) bounds the wait, and no guide, skill or spec says a command with no record is long; the CHK-B13 scenario matches the rows; the docstrings tell "long" for the turn from "heavy" for the preview | TRN-B6, TRN-B25, TRN-B27, LTG-B8 |

## 2. Phases

### Phase 1: The declaration and the rule of long

Goal: `run/commands.py` reads `long_commands`, `CheckContext._long` calls a command long when declared or recorded long and not long otherwise, the preview's heavy rule stays on `self_check_defer_share`, the repository's own file marks its test suites, and the tests that held the old rule hold the new one with the declaration added.
Weight: medium

### Phase 2: A row for every finished command

Goal: a finished command leaves a duration row in a check, a preview, at the base, as a script's command and in a run alone, a row left by a call that asked for no reuse is never returned as reused, and the tests that count rows still pass.
Weight: medium

### Phase 3: Fixture runs show the rule

Goal: fixtures with two real runs show that an undeclared short command starts at once in a check and as a script's command, that declared commands take turns at their first start, that 20 quick calls of a check cause no wait or pause, that a preview starts no long command while another run holds the turn and starts a command that is not long, and that a command which ran for 1 s without reuse starts at once at its next start.
Weight: heavy (long-running)

### Phase 4: The guide and the scenario say it

Goal: the guide's `machine_busy` row says which commands wait and what bounds a first start's wait, a test reads that text, and the CHK-B13 scenario of a run listed in `no_reuse_exit_codes` says what is true of the row.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_command_turn_overlap.py tests/test_command_turn_scripts.py tests/test_command_turn_checks.py tests/test_command_turn_runs.py tests/test_command_turn_worker.py tests/test_command_turn_gate.py tests/test_command_turn_text.py tests/test_long_command_rule.py tests/test_killed_command_facts.py tests/test_settings.py tests/test_spec_budget.py tests/test_source_rules.py tests/test_i2_26.py tests/test_commands_left_to_the_gate.py tests/test_command_killed.py tests/test_check_at_base.py tests/test_long_commands_declaration.py tests/test_finished_command_rows.py tests/test_command_turn_declared.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

## 4. Docs to update

- `plugins/tempergraph/docs/guides/running-workflows.guide.md`: the `machine_busy` row (line 83) says every command with no recorded run in the thread is long and takes the turn; a command with no record and no declaration now starts at once, the repository's `long_commands` make a command long at its first start, and the row must say that this first start can wait for another run's command and that `run.command_turn_wait_s` bounds the wait
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: the second scenario of CHK-B13 says a run that exited with a code listed in `no_reuse_exit_codes` "was not stored"; its duration row is now stored and never returned as reused (KIL-B23); the rewording is shorter than the line it replaces, so the byte budget holds, and the edit is reported as collateral to the rule of KIL-B23
