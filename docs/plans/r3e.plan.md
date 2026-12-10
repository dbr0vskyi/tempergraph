---
task: r3e
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/command-run-reuse.spec.md, plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md, plugins/tempergraph/docs/specs/stop-document.spec.md, plugins/tempergraph/docs/specs/run-detail-document.spec.md]
---

# Plan: a stored command result survives changes a check names

## 0. Hand-off

- Triage note: `docs/tasks/r3e.triage.md`; hand-off: `docs/tasks/r3e.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/command-run-reuse.spec.md` (CRR-B1 to CRR-B7, CRR-AC1 to CRR-AC4), `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` (CHK-B10, CHK-B13, CHK-B20, CHK-AC1, CHK-AC9), `plugins/tempergraph/docs/specs/stop-document.spec.md` (STD-B28, STD-AC20), `plugins/tempergraph/docs/specs/run-detail-document.spec.md` (RDD-B25, RDD-AC15). The two decision records of the hand-off were not opened again: the specs link them and the plan rests on the specs.
- Extra files opened beyond the hand-off's reading list: `tempergraph.commands.json` and `tempergraph.regenerations.json` (the declared verification commands; the change note is bookkeeping, not a regeneration output), `plugins/tempergraph/engine/tests/test_detail.py` (lines 36-100, where the detail's real-run fixture lives), `plugins/tempergraph/engine/tests/test_reuse_key_content.py` (lines 139-230, the pattern of a real run with a check that reuses a command), `plugins/tempergraph/engine/tests/test_commands_left_to_the_gate.py` (its use of `_store`, `reuse_key` and `command_run_from`), and `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` (the shape of an entry).
- Why this design: the key stays one function, `reuse_key`, which gains `leave_out` as a last, defaulted argument that adds nothing to the digest when empty, so every existing key and row stays as it was (A2). The paths ride on `CommandRun` as `left_out`, written to its JSON only when set, so the row, the worker's run documents and the check record carry them with no other channel. The check record's `commands`, `command_count` and `command_digest` are built once from the runs a check made, in `run/checks.py`, and written by the two writers of the `check` record in `run/nodes.py`; the detail fold copies them and the stop document counts them by state.
- Leads for the expand step: `run/checks.py` (`CheckContext.run`, `_run_here`, `_run_at_base_here`, `reuse_key`, `base_reuse_key`, `_stored`, `_store`, `store_killed`, `run_alone`, `command_run_from`), `run/commands.py` (`CommandRun`, `to_json`), `run/nodes.py` (the two `log.write("check", ...)` calls), `observe/detail.py` (`_on_check`), `observe/stop_document.py` (`_attempt`, `_gate_check`, `_lines`). A call named by `run_alone` writes its row with the key of a call that names no path and stays so.
- Settled from the hand-off's `Left to the plan`:
  - U5, base rows stored by an earlier version: their keys hold the unit and the visit, so the new key never finds them. One extra run for a thread in flight at an upgrade, never a wrong answer, no migration; R4 covers it by the key itself.
  - U7, a result stored while a left-out path differed: returned whatever that path holds, as CRR-B3 states; R1 and R3 cover it, and the test files hold the must-fail fixtures of criterion 2.
  - A malformed path in `leave_out` (empty, absolute, holding `..`, reaching out by a link): it names no file of the workspace, so by CRR-B3 it leaves nothing out; it stays part of the key and of `left_out`. No refusal and no new behaviour: R1 covers it.
  - A call at the base or with `reuse=False` that names `leave_out`: the paths decide nothing (CHK-B20, KIL-B22) and the run records none; R5 covers it.
  - A long `leave_out`, and a check that asks for very many commands: no bound exists on the call, the row or the entries, and none is added; no requirement needs one.
  - Assertions that compare a whole record: the exact `attempt.check` dictionary of `plugins/tempergraph/engine/tests/test_stop_document.py` (lines 415-417) and the other record comparisons stay valid, because every new key is absent where a record holds nothing for it; the one assertion that changes is lines 138-140 of `plugins/tempergraph/engine/tests/test_check_at_base.py` (R4).
  - The run detail document keeps schema version 1: `SCHEMA["detail"]` is read from `constants.py` and no key is removed or retyped, so no reader needs it to move.
  - Criterion 5, first half (no turn, no seconds of the limit for a reused result): existing behaviour (TRN-B1 and `_keep_move` give a hit's moved seconds back); R7 adds a test that a base result another unit's check reuses leaves the check's limit and the machine's turn untouched.
  - The change note in `0.12.0.json` and the guides: no guide names the stop document's check lines or the stored-run rule; the one note is a row of phase 4.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A call of `run` with `reuse=True` and `at_base=False` may name `leave_out`, paths relative to the workspace; a stored run is returned when every file outside those paths is as it was when the run was recorded, each path taken literally by whole components, a folder standing for every file under it and a path that names no file leaving out none | CHK-B10, CRR-B2, CRR-B3, CRR-AC2 |
| R2 | AC 1 | The named paths are part of the key, so a call that names other paths or none is not answered from a run stored with different ones; with no path named the key and the behaviour are today's byte for byte and the existing key tests pass unchanged | CRR-B1, CRR-AC1 |
| R3 | AC 2 | A stored run is never returned for a tree that differs in a file outside the named paths, for a run with `finished: false` or an exit code in `no_reuse_exit_codes`, for a run killed at its limit, or to another thread of the same workflow, each proven by a must-fail fixture through real runs | CHK-B13, CHK-AC1, CRR-B2, CRR-AC2, KIL-B3 |
| R4 | AC 3 | The key of a run at the base is argv, program, Python path and the base commit, with no unit and no visit; a run at the base by one unit's check is returned, making no checkout, to another unit's check of the thread that asks for the same command at the same base commit, and the command starts at another base commit and after a run killed at its limit | CHK-B20, CHK-AC9 |
| R5 | AC 4 | The row of a command run by a call that named paths holds `left_out`, the paths each once in sorted order, also when the command was killed, and the row of any other call holds none; the key survives the worker's run documents | CRR-B4, CRR-AC3 |
| R6 | AC 4 | The `check` record of a check that asked for a command holds `commands` (state, prefix, folder, `at_base` and `left_out` where named, no argument text), `command_count` and `command_digest`, a digest that is the same for the same list whatever the states and differs for a list that differs in a command, in order or in length; a check that asked for none holds none of the three | CRR-B5, CRR-B6, CRR-B7, CRR-AC4 |
| R7 | AC 5 | A reused result takes no turn of the machine and none of the seconds of the check's limit, a base result reused by another unit's check included | CHK-B13, CHK-B20, CHK-AC9 |
| R8 | AC 5 | The stop document shows a check's commands as counts by state in `attempt.check.commands` and one text line, and `status --detail` gives the attempt's `check` the record's `commands`, `command_count` and `command_digest`, so that a reused command shows as `reused`; a record with no commands gives no key and no line | STD-B28, STD-AC20, RDD-B25, RDD-AC15 |

## 2. Phases

### Phase 1: The key leaves out the paths a call names

Goal: a call that names `leave_out` is answered from a stored run when only files at those paths changed, the paths are in the key and on the row, and a call that names none has the key it had.
Weight: medium

### Phase 2: A run at the base is shared by the units of a thread

Goal: a command run at the base commit by one unit's check is returned to another unit's check of the same thread, with must-fail fixtures for a killed run and another thread.
Weight: light

### Phase 3: The check record states what each command did

Goal: the `check` record lists, for each command a check asked for, whether it ran, was reused, was killed or did not start, with a count and a digest of the list and no argument text.
Weight: medium

### Phase 4: Readers see a reused command

Goal: the stop document and `status --detail` show a reused command as reused, and the release's change note says what changed.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_command_run_reuse.py tests/test_check_record_commands.py tests/test_check_at_base.py tests/test_reuse_key_content.py`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_stop_document.py tests/test_detail.py tests/test_command_killed.py tests/test_commands_left_to_the_gate.py tests/test_finished_command_rows.py tests/test_spec_form.py tests/test_release_content.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

## 4. Docs to update

- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`: the release's change notes gain one entry for the left-out paths, the base result shared by a thread's units and the per-command state of a check's record (bookkeeping, not a regeneration output)
