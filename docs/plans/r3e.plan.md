---
task: r3e
complexity: complex
status: in-progress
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

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1, R2 | `plugins/tempergraph/engine/tests/test_command_run_reuse.py` | CRR-AC1, CRR-AC2 | New file. Real runs of a fixture command that counts its starts, through `CheckContext.run(..., reuse=True, leave_out=[...])` in a scratch git repository: one start while the tree is unchanged and also after a commit of the same files; a start when a tracked file changes or an untracked one is added or removed; a start when the call names paths the storing call did not, and when it names none after a call that named some; no start when only a left-out file or a file under a left-out folder changes or is added; a start when a file outside them changes, is added or is removed, or is added under a folder that only begins with a left-out folder's name; `a.md, b.md` and `b.md, a.md` give the same key; a path that names no file (empty, absolute, holding `..`) leaves nothing out; `reuse_key(cmd, repo)` equals `reuse_key(cmd, repo, [], ())` | ✓ 2026-12-10 |
| 1.2 | test | R3 | `plugins/tempergraph/engine/tests/test_command_run_reuse.py` | CRR-AC2 | Must-fail fixtures through real runs, each with `leave_out` named and only a left-out file changed: a stored run with `finished: false`, one whose exit code is in `no_reuse_exit_codes` for its prefix, and one killed at its limit are each started again; a run stored by one thread is started again by a context of another thread of the same workflow (its own `command_runs.jsonl`), proven also through `start` on two thread ids; a call at the base or with `reuse=False` that names `leave_out` is started and its run records no `left_out` | ✓ 2026-12-10 |
| 1.3 | test | R5 | `plugins/tempergraph/engine/tests/test_command_run_reuse.py` | CRR-AC3 | The row of a command run with `leave_out=["b.md", "a.md", "b.md"]` holds in its `run` `left_out` `["a.md", "b.md"]`, also for a command killed at its limit; a row of a call with no `leave_out` has no `left_out` key; `command_run_from` of the run's JSON keeps `left_out`, so the worker's run documents carry it; a reused run holds the `left_out` of the call that reused it | ✓ 2026-12-10 |
| 1.4 | code | R5 | `plugins/tempergraph/engine/src/tempergraph/run/commands.py` | | `CommandRun` gains `left_out: list[str]` (default empty list, last field); `to_json` writes `left_out` only when it is non-empty, as the existing `turn_spent` is. No test pins the field order or constructs `CommandRun` by position (searched `tests/`: every construction is by keyword) | ✓ 2026-12-10 |
| 1.5 | code | R1, R2 | `plugins/tempergraph/engine/src/tempergraph/run/checks.py` | | `reuse_key` gains a last argument `leave_out: Sequence[str] = ()`; with none named the digest is built exactly as today; when some are named, `["left_out", sorted unique paths]` is added to the digest after the python path, and every file whose path equals a named path or lies under it (whole components, a trailing `/` ignored) is skipped when the tree is read; a malformed path (empty, absolute, holding `..`) is part of the key and skips no file. Existing callers pass at most three positional arguments, so none breaks (`test_command_killed.py`, `test_commands_left_to_the_gate.py`, `test_reuse_key_content.py` stay as they are) | ✓ 2026-12-10 |
| 1.6 | code | R1, R2, R3, R5 | `plugins/tempergraph/engine/src/tempergraph/run/checks.py` | | `CheckContext.run` gains `leave_out: Sequence[str] = ()` after `python_path` and passes it to `_run_here`; `_run_here` makes the key with it (and the killed row's key with it), sets `r.left_out` to the sorted unique paths on a run it starts and on a reuse hit, before `_row` and `store_killed` write the row; `_run_at_base`, a call with `reuse=False` and `run_alone` record none. `_stored` and the existing refusals of a row with `no_reuse`, `outcome` `killed` or a run not finished stay as they are. `command_run_from` reads `left_out` back | ✓ 2026-12-10 |

### Phase 2: A run at the base is shared by the units of a thread

Goal: a command run at the base commit by one unit's check is returned to another unit's check of the same thread, with must-fail fixtures for a killed run and another thread.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 2.1 | test | R4 | `plugins/tempergraph/engine/tests/test_check_at_base.py` | CHK-AC9 | In `test_a_run_at_the_base_is_reused_in_the_visit` change the assertion of lines 138-140: a context of the next visit (`visit=2`) of the same unit now gets the base result of the first visit (`c.reused`, no checkout made); this is the one assertion that changes. The key of a base run holds argv, program, python path and base commit and neither unit nor visit | ✓ 2026-12-10 |
| 2.2 | test | R4 | `plugins/tempergraph/engine/tests/test_check_at_base.py` | CHK-AC9 | New test: two `CheckContext`s of one thread's store with units `draft` and `review` ask for the same command at the same base commit with `reuse=True, at_base=True`; the command starts once, the second returns `reused` and makes no checkout (`base_checkout is None`, base folder empty); must-fail cases, each started again: another base commit, another argument list, another python path, a result killed at its limit (two kills leave two killed rows and no reuse), a store of another thread | ✓ 2026-12-10 |
| 2.3 | test | R7 | `plugins/tempergraph/engine/tests/test_check_at_base.py` | CHK-AC9 | New test: a base result stored by the unit `draft` and reused by a context of the unit `review` that has `gate_limit_s` set and a machine turn (`turn_home`, `turn_lock`, `turn_record` that records) leaves `deadline_s` and `moved_s` as they were before the call, takes no turn (the recorder gets no record and no token is held) and the context's runs list holds the reused run | ✓ 2026-12-10 |
| 2.4 | code | R4, R7 | `plugins/tempergraph/engine/src/tempergraph/run/checks.py` | | `base_reuse_key` drops its `unit` and `visit` parameters: the parts are `["at_base", argv, cwd, prog, base]` and the python path when given; its three callers (`_run_at_base_here` for the key and for the killed row, `run_alone`) are changed to match, and the docstring says the key holds no unit and no visit. Nothing outside `checks.py` calls it (searched `plugins/`) | ✓ 2026-12-10 |

### Phase 3: The check record states what each command did

Goal: the `check` record lists, for each command a check asked for, whether it ran, was reused, was killed or did not start, with a count and a digest of the list and no argument text.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 3.1 | test | R6 | `plugins/tempergraph/engine/tests/test_check_record_commands.py` | CRR-AC4 | New file. A real run (`start`, stand-in executors, a gate whose check asks for four commands: one that finishes, one answered from an earlier run, one killed at its limit and one that does not start for lack of time) leaves a `check` record in `run.jsonl` whose `commands` holds four entries in that order with the states `run`, `reused`, `killed`, `not_started`, each with `prefix`, `cwd` and `at_base`, `command_count` 4 and a `command_digest`; the entry of a call that named `leave_out` holds `left_out`, the others none. Same fixture for a map unit's joined check (`item` null) | ✓ 2026-12-10 |
| 3.2 | test | R6 | `plugins/tempergraph/engine/tests/test_check_record_commands.py` | CRR-AC4 | The digest: a second check that asks for the same four commands, all of them started, has the same `command_digest` and `command_count`; a check whose list differs in one argument, one with the same commands in the other order and one with one command fewer each have another digest; no key the record adds holds argument text (a canary argument is in none of `commands`, `command_count`, `command_digest`); a check that asked for no command has none of the three keys | ✓ 2026-12-10 |
| 3.3 | code | R6 | `plugins/tempergraph/engine/src/tempergraph/run/checks.py` | | New function `command_entries(runs)` next to `command_counts`: from a check result's run documents it returns `(commands, count, digest)`, with one entry per run in order holding `state` (`killed` when `timed_out`, else `reused`, else `not_started`, else `run`), `prefix`, `cwd`, `at_base` and `left_out` when the run holds it, and no argument text; the digest is the SHA-256 of the JSON of each run's `[argv, cwd, python_path, at_base]` in order; empty `runs` give no entries, count 0 and no digest. `command_counts` stays as it is | ✓ 2026-12-10 |
| 3.4 | code | R6 | `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` | | In `_joined_check`, the `log.write("check", ...)` call gains `commands`, `command_count` and `command_digest` from `checkmod.command_entries(cres.runs)`, written only when the check asked for at least one command | ✓ 2026-12-10 |
| 3.5 | code | R6 | `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` | | In the check node's per-attempt `log.write("check", ...)` call (the one with `item=iid`), add the same three keys from `checkmod.command_entries(cres.runs)`, written only when the check asked for at least one command | ✓ 2026-12-10 |

### Phase 4: Readers see a reused command

Goal: the stop document and `status --detail` show a reused command as reused, and the release's change note says what changed.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 4.1 | test | R8 | `plugins/tempergraph/engine/tests/test_detail.py` | RDD-AC15, AC 5 | New test: a real run (`start`, stand-in executors) whose gate's check asks for one command that starts and one answered from an earlier run gives, in `detail(...)`, an attempt `check` holding two `commands` entries with the states `run` and `reused`, `command_count` 2 and the `command_digest` of the log's `check` record; a fixture attempt whose `check` record lists no commands holds none of the three keys. The existing `EXPECTED`/`shape` comparison reads only listed parts of the document and stays valid |  |
| 4.2 | test | R8 | `plugins/tempergraph/engine/tests/test_stop_document.py` | STD-AC20, AC 5 | New tests: a thread a real run paused at a gate whose check ran one command and answered another from an earlier run gives `attempt.check.commands` `{count: 2, run: 1, reused: 1, killed: 0, not_started: 0}` and a text line that gives 2 and `1 reused`; a fixture record of a check that lists no commands gives no `commands` key and no such line (the exact dictionary at lines 415-417 stays valid); a fixture gate with no attempt whose `check` record lists a reused command gives `reused` 1 |  |
| 4.3 | code | R8 | `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` | | `_on_check` copies `commands`, `command_count` and `command_digest` from the `check` record into the attempt's `check` dictionary, each only when the record holds it, so a record without commands gives none of the three keys |  |
| 4.4 | code | R8 | `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` | | New helper that turns a record's or an attempt check's `commands` list into `{count, run, reused, killed, not_started}`; `_attempt` and `_gate_check` add it as `commands` to the `check` dictionary only when the record lists commands |  |
| 4.5 | code | R8 | `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` | | In `_lines`, after the `check:` line, write one line that gives the count and, for each state whose number is not 0, the number and the state (for example `commands: 2 (1 run, 1 reused)`), only when `check` holds `commands` |  |
| 4.6 | docs | R1, R4, R6, R8 | `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` | | Append one entry `E0.12.0-21` (audience `operator`, kind `behaviour`, surface `cli`, `breaking` false, `detect` empty, `migrate` action `none` with its reason, `proof` CRR-AC1 to CRR-AC4, STD-AC20, RDD-AC15, CHK-AC9, `line`, `group` `Checks`, `note`) that says: a call may name workspace paths left out of the stored-result key, a base-commit result is shared by the units of a thread, and each `check` record lists per command whether it ran, was reused, was killed or did not start, with a count and a digest; the stop document and `status --detail` show a reused command as reused. The existing entries and the `release` block stay as they are |  |

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_command_run_reuse.py tests/test_check_record_commands.py tests/test_check_at_base.py tests/test_reuse_key_content.py`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_stop_document.py tests/test_detail.py tests/test_command_killed.py tests/test_commands_left_to_the_gate.py tests/test_finished_command_rows.py tests/test_spec_form.py tests/test_release_content.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/tempergraph/engine/tests/test_command_run_reuse.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_command_run_reuse.py tests/test_check_record_commands.py tests/test_check_at_base.py tests/test_reuse_key_content.py` |
| AC 2 | `plugins/tempergraph/engine/tests/test_command_run_reuse.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_command_run_reuse.py tests/test_check_record_commands.py tests/test_check_at_base.py tests/test_reuse_key_content.py` |
| AC 3 | `plugins/tempergraph/engine/tests/test_check_at_base.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_command_run_reuse.py tests/test_check_record_commands.py tests/test_check_at_base.py tests/test_reuse_key_content.py` |
| AC 4 | `plugins/tempergraph/engine/tests/test_check_record_commands.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_command_run_reuse.py tests/test_check_record_commands.py tests/test_check_at_base.py tests/test_reuse_key_content.py` |
| AC 5 | `plugins/tempergraph/engine/tests/test_stop_document.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_stop_document.py tests/test_detail.py tests/test_command_killed.py tests/test_commands_left_to_the_gate.py tests/test_finished_command_rows.py tests/test_spec_form.py tests/test_release_content.py` |

## 4. Docs to update

- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`: the release's change notes gain one entry for the left-out paths, the base result shared by a thread's units and the per-command state of a check's record (bookkeeping, not a regeneration output)
