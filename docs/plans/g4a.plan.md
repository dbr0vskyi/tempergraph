---
task: g4a
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/check-time-limit.spec.md, plugins/tempergraph/docs/specs/killed-commands.spec.md, plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md, plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md, plugins/tempergraph/docs/specs/run-outcome.spec.md, plugins/tempergraph/docs/specs/command-turns.spec.md]
---

# Plan: the time limit of a gate's check is settable and a killed command is reported in full

## 0. Hand-off

- Triage note: `docs/tasks/g4a.triage.md`; hand-off: `docs/tasks/g4a.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/check-time-limit.spec.md` (CLIM-B1 to CLIM-B7, CLIM-AC1 to CLIM-AC6), `plugins/tempergraph/docs/specs/killed-commands.spec.md` (KIL-B6, KIL-B9, KIL-B11, KIL-B12, KIL-B18 to KIL-B21, KIL-AC5, KIL-AC12 to KIL-AC14), `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` (CHK-B11, CHK-B12), `plugins/tempergraph/docs/specs/run-outcome.spec.md` (OUT-B22), `plugins/tempergraph/docs/specs/workflow-model.spec.md` (WFM-B10). The spec the discovery step wrote states every behaviour the plan needs: no open question blocks planning, and the two open questions of the hand-off (U4 and U5) are carried with their default `a`, as written in KIL-B19 and KIL-B20.
- Why this design: the limit follows the pattern of a gate's budgets (`retry_budget`): one catalog key at scope `<unit>`, the gate's own field as its `workflow:unit` layer, and `effective_spec` writing the resolved value back into the gate, so the check, the check preview (through `context_doc`), the worker's end at the limit plus 30 s and the run alone after `retry` all read the gate they already read. The outcome gate is built after the settings are applied, so its value is written into a new optional slot of the outcome document (`OutcomeSpec`) by `effective_spec`, and `outcome_unit` compiles it into the gate; no other key of the `outcome` unit becomes visible to `resolve`. The facts of a killed command ride on the `CommandRun` the context already writes to `command_runs.jsonl`, so they reach the entry, the pause and the detail by the path `last_finished_s` takes.
- Extra files opened beyond the hand-off's reading list, and why: `tempergraph.commands.json` and `tempergraph.regenerations.json` (the commands a verification may start with, and the outputs that get no row); `plugins/tempergraph/engine/src/tempergraph/run/command_turn.py` (lines 40-128, on the Reach list: the read-only look at the turn for `overlapped`); `plugins/tempergraph/engine/src/tempergraph/run/rerun.py` (lines 180-195) and `plugins/tempergraph/engine/src/tempergraph/run/subrun.py` (the other callers of `with_outcome`: each takes the spec from `effective_spec`, so the slot reaches them); `plugins/tempergraph/engine/tests/fixtures/killing_checks.py` (the checks and the `nap.py` script the new tests reuse); `plugins/tempergraph/engine/tests/test_detail_pause_block.py` (lines 82, 188-190: entries of six keys); `plugins/tempergraph/skills/troubleshoot/references/judge-and-gate.md` (line 21).
- Lines the hand-off left to this plan, one by one:
  - U7, a resume after a declared limit changed: R1. `settle_resume` already compares the resolved values of the old and new settings (`changed_keys`), and the new key is among them, so the `workflow_changed` notice names it; CLIM-AC6 proves the resumed limit.
  - U7, a thread paused before this change: R7 and R8. Its entries lack `waited_s`, `overlapped`, `reported_failure` and `output_path`; the detail line leaves a fact out when its key is absent, and `retry` reads the killed runs, which `command_run_from` fills with defaults, so an old entry neither breaks the detail nor the run alone.
  - The unit kinds the key is valid for: R1. The key is read for every unit whose gate declares a check, whatever its kind, by its own branch in `targets` and in `parse_key`, as `arm` and `deadline_s` have; a unit with no check is refused `setting_not_for_kind`.
  - The compiled `outcome` unit and the order of `with_outcome`: R3, as the design says; `outcome.check_timeout_s` is the one key `parse_key` and `targets` accept for the name `outcome`.
  - `parse_outcome` and `OutcomeSpec`: R3 adds the slot and the read. The finding for an out-of-range value in `outcome.json` takes the code `timeout-invalid` that a gate's bad limit already has (`unit` `outcome`), so no code is new and OUT-B22 and OUT-AC1 are not edited.
  - The upper bound in `model/validate.py` and the preview's fallback to 1,800 in `run/selfcheck.py`: R2 adds the bound; the fallback is reached only for a ticket whose document holds no limit, and `context_doc` always writes the effective gate's limit, so R6 proves the preview by test and the file is not changed.
  - `summary_pattern`: R8. A per-prefix map on the check context, carried through the worker's context document as `no_reuse_exit_codes` is, and matched against the whole output file of a killed command; `finished_exit_codes` is not touched.
  - Where the per-command facts live: R7 and R8. `CommandRun` gains `waited_s`, `overlapped` and `reported_failure`, written by the context that ran the command and carried by `to_json`, `command_run_from` and the rows of `command_runs.jsonl` as added keys; `_take` returns the command's own wait.
  - `output_path`: R8. The entry holds the run's output path as it is, since a person opens it.
  - Documents that name the facts of a pause: R9, for the guide and `pauses.md`. `judge-and-gate.md` line 21 names no fact of the pause and stays true: no row.
  - The Windows branch of `run_command` (kills the process only) differs from CHK-B12: left as it is, outside this task; R6 is proved on POSIX.
  - A limit that a resume changes applies to the next check, preview and run alone: R6, CLIM-AC6 (a thread resumed with no override keeps its limit).
  - Tests use limits of seconds: R3, R4 and R6 use a command of 4 s under 2 s and under 60 s.
- Reach items, checked: `run/gate.py`, `run/nodes.py` and `run/check_worker.py` read the effective gate's `check_timeout_s` and copy the entries whole, so they need no change for R1 to R6 (`check_worker.py` carries the new per-prefix map, R8); `api.py` keeps `Gate(check_timeout_s=…)`; `plugins/temperspec-tgraph/workflow/temperspec/__init__.py` declares 3600 on its own gate and is a package file, not changed.
- Test pins for a changed signature or type: `tests/test_command_killed.py` (line 364) pins the six keys of an entry and gets a row; `tests/test_detail_pause_block.py` builds entries of six keys and needs no change, because the detail leaves absent facts out; `tests/test_commands_left_to_the_gate.py` (line 315) reads the entries of `unfinished_commands` by key, which only gain keys. `CommandRun` and `OutcomeSpec` are built by keyword and the new fields have defaults.
- Measured signs: 4 phases (limit 3), about 14 files named by rows (limit 10) and more than 12 rows, so the plan is `complex`; the expand step writes the rows and the proof table.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The key `check_timeout_s` is a unit-scope setting of whole seconds from 1 to 14,400, default 1,800, valid for a unit whose gate declares a check and refused `setting_not_for_kind` for another; a settings file, a profile and the flag set it, the flag over the profile over the file; `config show` and `run --check` print its value, layer and `ref` with the lower values shadowed and the same digest; `run --check`, `run` and `resume` refuse 0, 1.5 and 14,401 as `setting_value` before any file is created under the state root; a resume reapplies the thread's snapshot of it | CLIM-B1, CLIM-AC1 |
| R2 | AC 1 | A gate's declared `check_timeout_s` is the value of its unit's key on the layer `workflow:unit`, below every layer a person sets, and a declared value that is not a whole number from 1 to 14,400 is refused at validation | CLIM-B2, CLIM-B3, CLIM-AC2 |
| R3 | AC 1 | The outcome gate has the key: `outcome.json` may hold `check_timeout_s`, read and refused at validation when out of range; the row `outcome.check_timeout_s` shows it from `workflow:unit`, a file, a profile and `--set` override it, 1,800 holds when none sets it, and the compiled `outcome` gate's check is bound by the resolved value; a fixture outcome check whose command takes 4 s is ended at 2 s and finishes under 60 s | CLIM-B3, CLIM-B4, CLIM-AC3 |
| R4 | AC 2 | Setting the limit changes seconds only: the same check runs the same commands against the same criteria, a fixture command that exits 1 fails the gate at 1,800 and at 14,400, a command that takes 4 s pauses the gate with reason `command_killed` under 2 s and passes it under 60 s, and `--set code.check=…` and `--set code.criteria=…` are refused `not_a_setting` before any file is created | CLIM-B5, CLIM-AC4 |
| R5 | AC 2 | A step session that writes a settings file entry for the key leaves the limit of the unit's next check as the thread's latest start or resume resolved it, also after a resume without `--reload-settings`; a resume with it reads the entry. The placement of the limit on the settable side of the overrides record is stated in the spec's Purpose and CLIM-B5 | CLIM-B6, CLIM-AC5 |
| R6 | AC 3 | The limit in force bounds the gate's check, the check preview and the run alone after `retry`: a fixture command that hangs and starts a child that outlives it, with the limit set by the gate, by `outcome.json`, by a file, by a profile and by the flag, is ended with its process tree at that limit and the gate pauses with `limit_s` equal to it; the preview prints it as not finished with that limit given; a `retry` answered with `--set` of another limit runs it alone with that `limit_s`; a thread resumed with no override keeps its limit | CLIM-B7, CLIM-AC6, KIL-B9 |
| R7 | AC 4 | Each entry of a command killed at its limit holds `waited_s` and `overlapped` next to `limit_s`, `elapsed_s` and `last_finished_s`, in the pause payload, the `pause` record and the detail line, so that a command that ran alone with a finished run close to its limit, one that ran while another run's command held the turn and one that ran alone far past its last run or has none read differently; an entry of an earlier thread without these keys still reads | KIL-B6, KIL-B18, KIL-B19, KIL-B21, KIL-AC5, KIL-AC12, KIL-AC14 |
| R8 | AC 5 | Each entry holds `reported_failure` (a line of the output written before the kill matches the `summary_pattern` of its prefix) and `output_path`, and no argument text; the detail line says `reported a failure` and the path; a command that later finishes in its run alone goes to the check's verdict as before | KIL-B6, KIL-B11, KIL-B20, KIL-B21, KIL-AC13, KIL-AC14 |
| R9 | AC 4, AC 5 | The guide and the skill reference that list what a `command_killed` pause shows name the waited seconds, the overlap, the reported failure and the output path | KIL-B6, KIL-B21 |

## 2. Phases

### Phase 1: The limit is a setting of every gate and of the outcome gate

Goal: `check_timeout_s` resolves from the gate, the outcome file, a settings file, a profile and the flag, shows in `config show` and `run --check`, is refused before spend when out of range, and the resolved value is in the gate and in the compiled outcome gate (R1, R2, R3).
Weight: medium

### Phase 2: The limit in force bounds the check, the preview and the run alone

Goal: a command that fails or is ended behaves the same at every limit, a step session cannot change the limit, and a hanging command is ended with its tree at the limit in force of each layer, in the check, the preview and the run alone after `retry` (R4, R5, R6).
Weight: light

### Phase 3: A killed command is reported with its wait, its overlap and its reported failure

Goal: the entry, the pause and the detail line of each command killed at its limit carry `waited_s`, `overlapped`, `reported_failure` and `output_path`, with no argument text, and entries without them still read (R7, R8).
Weight: medium

### Phase 4: The documents that list the facts of a pause

Goal: the guide and the skill reference name the new facts of a `command_killed` pause (R9).
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_check_time_limit.py tests/test_killed_command_facts.py tests/test_command_killed.py tests/test_detail_pause_block.py tests/test_settings.py tests/test_validate.py`
- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

The expand step writes the proof table: one row for each of AC 1 to AC 5 with the test file and the command above that runs it.

## 4. Docs to update

- `plugins/tempergraph/docs/guides/running-workflows.guide.md` (line 82): the row of a `command_killed` pause lists the facts the pause names and omits the waited seconds, the overlap, the reported failure and the output path.
- `plugins/tempergraph/skills/run/references/pauses.md` (lines 12-13): the instruction for a command-killed pause says to show each entry and does not name the facts that tell a command that was too slow now, one that overlapped and one that hung apart.
