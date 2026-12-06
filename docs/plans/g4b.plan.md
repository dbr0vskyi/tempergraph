---
task: g4b
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/command-limit-from-recorded-durations.spec.md, plugins/tempergraph/docs/specs/check-time-limit.spec.md, plugins/tempergraph/docs/specs/killed-commands.spec.md, plugins/tempergraph/docs/specs/commands-left-to-the-gate.spec.md, plugins/tempergraph/docs/specs/command-turns.spec.md, plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md, plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md]
---

# Plan: a gate's commands are given seconds that follow their recorded durations

## 0. Hand-off

- Triage note: `docs/tasks/g4b.triage.md`; hand-off: `docs/tasks/g4b.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/command-limit-from-recorded-durations.spec.md` (CLRD-B1 to CLRD-B10, CLRD-AC1 to CLRD-AC9, the behaviours this plan builds). The other six specs of the front matter are the ones its `Depends on` names and the hand-off's reading list points at; discovery changed their rows (CLIM-B7, KIL-B9, LTG-B8, TRN-B25) and the plan edits none of them. The decision record `plugins/tempergraph/docs/adr/a-gate-limit-follows-the-recorded-durations-of-its-commands.adr.md` holds the reasons; the accepted record `overrides-never-change-what-verifies-the-work` is not edited, and CLRD-B8 states the agreement.
- Extra files opened beyond the hand-off's reading list: `tempergraph.commands.json` (the declared commands that the verification commands start with); `plugins/tempergraph/docs/guides/running-workflows.guide.md` line 82 (the one guide sentence that the change makes false: `retry` runs each killed command alone "under the gate's limit"); the tests that pin `context_doc`, `_context_from` and `run_alone` (`tests/test_base_head.py`, `tests/test_own_base.py`, `tests/test_commands_left_to_the_gate.py` lines 220-224, `tests/test_finished_command_rows.py`, `tests/test_command_turn_checks.py`, `tests/test_command_killed.py`), found by search, so that the expand step gives each one a row when a signature or a context field changes.
- Why this design: the spec states one rule (the seconds of a command are 1.25 times its longest recorded run that finished alone, between the gate's limit and the ceiling times it), so the plan builds it in the order its pieces depend on each other: the setting that bounds it, the reader of the recorded duration, the seconds given with the move of the check's limit, the numbers kept in rows and the `check` record, then the reading before a run. The engine names no workflow (EWB): every fixture is an engine fixture with a limit of seconds.
- Left to the plan, settled here:
  - U9, the reading before a run: `run --check` and `config show` each gain a member `command_limits`, a list with one entry for each gate that has a recorded command, `{unit, limit_s, longest_recorded_s, notice}` where `notice` is a sentence that names the unit when `longest_recorded_s` is above `self_check_defer_share` times `limit_s` and null otherwise; a gate with no recorded command has no entry; no exit code changes and no file is created under the state root (R10, phase 5).
  - How the parent of the check worker learns the seconds a command was given: the worker writes one line for each move of its limit, as it does for a wait (`turn_wait`), and the parent adds those seconds to the wall-clock extension it already passes to the launcher, for every run of a worker and not only when it follows waits (R7, phase 3).
  - The order inside a start: the seconds are read before `min_start_s` is tested, so the test meets the moved limit (R7, phase 3).
  - The cost of reading every thread's `command_runs.jsonl` at each start: each start reads the files of the workflow's threads again, because the check's own rows count (the second run at the base meets the first, CLRD-B4); a file whose size and modification time did not change since the context last read it is not parsed again; a row cut short by an append in progress, an unreadable file and a thread removed by hand count for nothing (R4, phase 2).
  - The key `check_timeout_ceiling`: catalog entry, `config show` row (rows come from the catalog), the run values the runner reads, the check context and the context document; no `Gate` default and no outcome-gate change, since it is a run key and the gate's limit resolves as before (R3, phase 1). No guide lists the run keys, so none changes for the key.
  - A row's `unit`: a command of a map item, a gate or a preview gets the context's unit; a command of a script, which has no gate, gets `unit` null and `gate_limit_s` null; rows written before this change hold none of the three fields and count for the seconds given, because the reader keys on argument list and folder, and show nothing in the reading before a run (R6, R10).
  - The pause entry (KIL-B6) and the detail line (KIL-B21) do not show the gate's limit or the source: no criterion asks, `limit_s` is shown as before, and the `check` record carries `longer_limits` (R6).
  - KIL-B12's scenario, KIL-AC7 and KIL-AC8 stay true: their fixtures record no run longer than 0.8 of the limit; the existing tests that assert `limit_s` equal to the gate's limit (`tests/test_check_time_limit.py`, `tests/test_command_killed.py`) are checked in phase 3 and a fixture that seeds a longer recorded run is changed.
  - CHK-B12 and CHK-B16 are not edited (no room, per the hand-off): CLRD-B1 and CLRD-B4 state the seconds beyond the limit. The package record about the run at the base and the package's own limit are a package request and need no row.
- Reach checked: `run/selfcheck.py` (the preview keeps `check_timeout_s` for its worker, CLRD-B5; no change), `run/outcome.py` and `api.py` (the gate's limit and its 1800 default stay as they are), `observe/detail.py` (see the pause entry above), `run/command_turn.py` (the source of `waited_s` and `held_by_other`; no change), `model/validate.py` and `contracts.py` (the range of the gate's limit; no change).

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A command about to start in a gate's check is given 1.25 times its recorded duration when that is above the gate's limit, so a command recorded at 0.9 of the limit and one recorded over it finish when they run alone for that duration plus the margin, and the gate decides on the real result; a command recorded at or under 0.8 of the limit, or with no recorded run, is given the seconds that remain of the gate's limit | CLRD-B1, CLRD-AC1 |
| R2 | AC 2 | Over a series of fixture runs that each take a tenth longer than the one before, with no file and no setting changed between them, no command is ended at a limit, because each start reads the rows the earlier runs left | CLRD-B1, CLRD-B2, CLRD-AC1 |
| R3 | AC 3 | The seconds beyond the gate's limit never pass the run setting `check_timeout_ceiling` times the limit (a number from 1 to 4, default 2, refused outside it before any spend); a fixture command that hangs and starts a child is ended with its process tree at that product and the gate pauses as `command_killed` with `limit_s` equal to it; with a ceiling of 1, or no recorded run, it is ended at the gate's limit | CLRD-B1, CLRD-B3, CLRD-AC3 |
| R4 | AC 4 | Only a run that finished, did not wait for the machine's turn and was not overlapped by another run's hold of it gives a recorded duration; the rows are those of every thread of the workflow in the state root, same argument list and folder, in the workspace or at the base; a row with neither `waited_s` nor `overlapped` counts; a run ended at its limit, another folder and another workflow's thread raise no later limit | CLRD-B2, CLRD-AC2 |
| R5 | AC 4 | A longer limit changes seconds only: a fixture command that exits 1 under a longer limit fails the gate of a check that fails that exit, and a fixture command that hangs pauses the gate with reason `command_killed` whatever the check returns | CLRD-B8, CLRD-AC7 |
| R6 | AC 4 | When a command is given more seconds than its gate's limit, its row holds the gate's `unit` and its run holds `limit_s`, `gate_limit_s` and `limit_read_from_s` (null when no more than the limit), and the `check` record holds `longer_limits` with one entry per such command, in order, with no argument text and with the reason `command_killed` when one was killed | CLRD-B6, CLRD-B7, CLRD-AC6 |
| R7 | AC 1, AC 2 | The check's limit and the end of its worker move later by the seconds a command is given beyond what remained, so a command that needs `min_start_s` is not refused for the seconds that remained and neither the check nor its worker ends before the command's seconds have passed, the run at the base included; a command given what remained moves nothing | CLRD-B4, CLRD-AC4 |
| R8 | AC 1, AC 3 | A run alone that a `retry` makes of a killed command is given the seconds the gate's check gives it, and a step's preview gives no seconds beyond the gate's limit and leaves to the gate what LTG-B3 says | CLRD-B1, CLRD-B5, CLRD-AC1, CLRD-AC5 |
| R9 | AC 1 | A command is heavy (LTG-B8) and long for the turn (TRN-B25) by a share of the gate's limit, never of the seconds it is given beyond it, so the seconds given do not change which commands a preview leaves to the gate or which wait for the turn | CLRD-B9, CLRD-AC8 |
| R10 | AC 5 | Before a run starts, `run --check` and `config show` print for each gate whose check ran a recorded command the limit in force and the longest recorded duration of those commands, and a notice that names the gate when the second is above `self_check_defer_share` times the first; nothing for a gate with no recorded command; no thread is created and no exit code changes | CLRD-B10, CLRD-AC9 |

## 2. Phases

### Phase 1: The ceiling setting

Goal: `run.check_timeout_ceiling` is in the settings catalog as a number from 1 to 4 with default 2, is refused as `setting_value` before any spend outside that range by `run --check`, `run` and `resume`, shows in `config show`, and reaches the check context, the context document of the worker and the run alone.
Weight: light

### Phase 2: The recorded duration of a command

Goal: the engine reads the recorded duration of a command (argument list, folder) as the longest `duration_s` of its finished runs that waited for no turn and overlapped no other run's hold, in the workspace or at the base, from the `command_runs.jsonl` of every thread of the workflow in the state root, and gives none when no run qualifies; a row with neither fact counts; a cut or unreadable row counts for nothing.
Weight: medium

### Phase 3: The seconds given to a command

Goal: a command in a gate's check, at the base and in a run alone is given the smaller of 1.25 times its recorded duration and the ceiling times the gate's limit when that is above the gate's limit, counted from its start and not above its own limit; the check's limit and the end of its worker move later by the seconds beyond what remained; a preview gives none beyond the gate's limit; heavy and long are read against the gate's limit.
Weight: medium

### Phase 4: The numbers in the row and the `check` record

Goal: the row of a command holds the gate's `unit`, and its run holds `gate_limit_s` and `limit_read_from_s` beside `limit_s`; the `check` record of a check that gave a command more than the gate's limit holds `longer_limits` in the order the commands ran, with no argument text, for a gate's check and a map's joined check alike.
Weight: light

### Phase 5: The reading before a run

Goal: `run --check` and `config show` print `command_limits` for each gate with a recorded command, with the notice above `self_check_defer_share` of the limit, from the same rows the seconds are read from, with no thread created, no file written under the state root and no exit code changed.
Weight: medium

### Phase 6: The guide

Goal: the running guide states the seconds a `retry` gives a killed command and the new reading before a run, so that it is true to the CLI.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_command_limit_from_recorded_durations.py tests/test_command_limit_reading.py tests/test_command_killed.py tests/test_checks.py tests/test_settings.py tests/test_commands_left_to_the_gate.py tests/test_command_turn_checks.py tests/test_source_rules.py tests/test_check_time_limit.py tests/test_long_command_rule.py tests/test_killed_command_facts.py tests/test_base_head.py tests/test_own_base.py tests/test_finished_command_rows.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

The proof table is written by the expand step, one row for each of AC 1 to AC 5, naming the new test files `tests/test_command_limit_from_recorded_durations.py` (CLRD-B1 to CLRD-B9, seconds of fixtures, hangs ended with their process tree) and `tests/test_command_limit_reading.py` (CLRD-B10, the verbs) and the command above that runs them.

## 4. Docs to update

- `plugins/tempergraph/docs/guides/running-workflows.guide.md`: the `command_killed` row says `retry` runs each killed command alone "under the gate's limit", which is false once a run alone is given the seconds of CLRD-B1; and it does not yet say that `run --check` and `config show` print how close each gate's commands are to the limit
