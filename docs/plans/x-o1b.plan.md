---
task: x-o1b
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/stop-document.spec.md, plugins/tempergraph/docs/specs/stop-document-bound.spec.md, plugins/tempergraph/docs/specs/stop-document-run-facts.spec.md, plugins/tempergraph/docs/specs/stop-document-attempt-history.spec.md, plugins/tempergraph/docs/specs/run-detail-document.spec.md, plugins/tempergraph/docs/specs/local-observability-store.spec.md, plugins/tempergraph/docs/specs/durability-and-resume.spec.md, plugins/tempergraph/docs/specs/subworkflow-unit.spec.md, plugins/tempergraph/docs/specs/contracts.spec.md]
---

# Plan: the stop document carries the run facts the operator script printed, and is never wrong

## 0. Hand-off

- Triage note: `docs/tasks/x-o1b.triage.md`; hand-off: `docs/tasks/x-o1b.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/stop-document.spec.md`, `stop-document-bound.spec.md`, `stop-document-run-facts.spec.md`, `stop-document-attempt-history.spec.md` (same folder). Discovery already wrote them; this plan changes no spec. Code read from the hand-off's list: `observe/stop_document.py`, `observe/detail.py` (lines 300-364, 400-432, 480-570, 685-697), `cli/main.py` (926-979, 1108-1118, 1484-1495), `durability/status.py` (160-286), `run/log.py` (50-104), `run/nodes.py` (1940-1970, 2452-2506), `run/runner.py` (1286-1296, 1591-1593), `store/logs.py` (118-142); tests `test_stop_document.py`, `test_why_verb.py`, `test_stop_at_pause.py`, `test_subworkflow_pause.py`, `test_read_only_contract.py`.
- Extra files opened, and why: `tempergraph.commands.json` (the commands a verification line may start with) and `tempergraph.regenerations.json` (what the code step must not hand-edit: the stamps of the workflow packages, regenerated after the code step); `tests/fixtures/workflows.py` (grep: the engine's fixture workflow is `two_step`, which has no parallel block, so the parallel case of AC 4 needs a fixture the code step builds in the new test file); `engine-cli.spec.md` and the guides folder (grep for `why`, to find documents the change makes false: none does, see section 4).
- Why this design: every new fact is read from what `build` already holds (status row, checkpoint snapshot, run log folded with the detail document's `_Fold`), so no record and no verb contract changes (A1 of the triage note). The model gains the keys STD-B1 names, `fit` gains the four new lists, and `cmd_why` gains the read-error branch. Four phases, each ending on a state where the engine suite passes.
- Settled lines of the hand-off's `Left to the plan` (each is covered by the requirement named):
  - U8, the command of a gate with no step (R7): the check's folder is `checks/<unit>/1` (`nodes.py` lines 1956, 1964-1965), so the command is `tempergraph logs <thread> --kind check --session <unit>.1`, and the builder learns that the check ran a command from the folder test the newest-attempt path already uses (`stop_document.py` lines 212-213). The real-run test (STD-AC15) runs the command and compares its output with the folder.
  - A map item's attempt has its folder under `checks/<unit>.<item>/<attempt>` while `logs --session` reads `checks/<unit>/<attempt>` (`store/logs.py` lines 133-134): no criterion asks, so no requirement covers it and the builder keeps its present output for it; it is a candidate issue named in the code report.
  - Shared folder of STD-B27 (R8): a child's output sits under the parent thread's `checks/<unit>`; the command is withheld, `output` null and `output: not recorded`, when a check record of another scope (the parent's own records, or another child's) names the same unit as the one the stop names.
  - STD-B7 for a stopped thread (R9): the unit is `run.stopped.unit` of the snapshot, then the last of `run.path.units` as `resume` falls back (`runner.py` lines 1290-1291, 1591-1593), then none; the item stays none.
  - STD-B26 (R10): `build` catches the read error where the status row and the snapshot are read and returns a model of `thread_id`, `workflow`, `state` `unreadable` and `error` (the class name only); `cmd_why` prints one line and exits 0; a state `none` still exits 2 and an error after both reads succeeded stays exit 1. U4 is closed as the spec states it (exit 0); the open question of the hand-off keeps its default.
  - A gate with no attempt (R4): `attempt.gate` null, `attempt.repeat_cause` null, `attempt.earlier` empty; the text says `no gate verdict recorded`.
  - A contest's entries (R4): `attempt.earlier` holds the entries of the newest one's own slot that come before it in the fold's order, skipping a skipped one; a unit with no earlier entry has an empty list.
  - `last_pause` (R5): the newest `pause` record of the unit before a `human` record of that unit, paired by `unit` and `child`; a child's pause names its unit as `<child>/<unit>` as STD-B7 does; a map's pause names no item at the answer, so the item of the paired pause is shown.
  - Session count (R1): `cost.sessions` is `cost.counters.sessions` of the status row, null when the row lacks it.
  - Loop counters (R1): `budgets` names each counter once as `<unit>.retries` and `<unit>.loops.<target>`; the checkpoint's counter and the `budget` record's `<unit>.loops:<target>` are one entry, the record giving the cause; `command_killed` and other recorded counters are listed under `<unit>.<counter>`.
  - Text layout (R11): the lines hold the words `not recorded`, `none recorded`, `no gate verdict recorded`, `output: not recorded` and `last answered pause: none recorded`.
  - Size (R12): `LISTS`, `_holder` and `_item` of `stop_document.py` gain `budgets`, `earlier`, `units` and `events`, in that order after the six old ones; the worst case of every stop kind is the test of STD-AC12.
  - `why.sh` is not in this repository (a search found none), so no row removes a file; the operator removes it at merge.
  - Idle states (a thread with no counter charged, no log, no answered pause) are scenarios of SDR-B1, SDR-B6, SDR-B8 and are covered by R1, R3, R5; `why` is repeatable and stores nothing, so an upgrade has nothing to migrate (R13).

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The document gives the budgets used with limit and cause, the four costliest units largest first with the left-out count, and the session count; a fact the log or row lacks is not recorded | SDR-B1, SDR-B2, SDR-B3, SDR-AC1, SDR-AC2 |
| R2 | AC 1 | The document gives the engine version, the newest segment and the sequence number of the newest record | SDR-B4, SDR-B5, SDR-AC3 |
| R3 | AC 1 | The document gives the last six records of the detail document's kinds, newest first, scrubbed and clipped, and the exact `events --since` command that prints the oldest of them first | SDR-B6, SDR-B7, SDR-AC4, STD-B20 |
| R4 | AC 2 | The document gives the gate verdict of the newest attempt with its route target, the repeat cause, and two earlier attempts of the visit, one line each, with the older ones counted | SDH-B1, SDH-B2, SDH-B3, SDH-AC1, SDH-AC2 |
| R5 | AC 2 | For a thread that is not paused the document gives the unit, item, kind and reason of the last answered pause, or says none was recorded | SDR-B8, SDR-AC5 |
| R6 | AC 3 | A criterion graded `N/A` is not listed in `unmet` and is counted in `attempt.judge.not_applicable` | STD-B15, STD-AC7 |
| R7 | AC 3 | A gate with no step whose check ran a command gives the command that prints that check's full output | STD-B23, STD-AC15 |
| R8 | AC 3 | A pause inside a sub-workflow's child gives the command that prints the child's check output, or `not recorded` when another unit of the same name shares the folder, and never another check's output | STD-B14, STD-B27, STD-AC19 |
| R9 | AC 4 | A stopped thread names the unit the stop recorded, also when a parallel unit wrote a later record | STD-B7, STD-AC4 |
| R10 | AC 4 | A thread whose checkpoint cannot be read prints one `unreadable` line naming the error, exits 0, prints no traceback, and in JSON holds `schema_version`, `thread_id`, `workflow`, `state` and `error` only | STD-B26, STD-AC18 |
| R11 | AC 5 | `schema_version` stays 1 and STD-B1 names every key; the text and JSON forms hold the same facts, a missing fact shows as `not recorded` or null | STD-B1, STD-B18, STD-B19, STD-AC1, STD-AC9 |
| R12 | AC 5 | The text form stays at most 4,000 characters for every stop kind with the new lists, each list left out from its end in the order of STD-B21, and the counts are in both forms | STD-B21, STD-B22, STD-AC11, STD-AC12, STD-AC13 |
| R13 | AC 5 | `why` writes nothing and starts no process, no record of the run changes, each new test carries its criterion's id, at least one test for each of AC 1 to 4 reads state a real run wrote, and the engine suite, `ruff check src tests` and `mypy` pass | STD-B3, STD-AC2, SDR-AC1, SDR-AC2, SDR-AC3, SDR-AC4, SDR-AC5, SDH-AC1, SDH-AC2 |

## 2. Phases

### Phase 1: A document that is right or says it cannot be built

Goal: a stopped thread names the unit its checkpoint recorded, and `why` on an unreadable checkpoint prints one `unreadable` line and exits 0 with no traceback (AC 4); each case has a test, the unit case on a thread a real run stopped while a parallel unit wrote a later record.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R9, R13 | `plugins/tempergraph/engine/tests/test_why_run_facts.py` | STD-AC4 | New file. Builds, in the file, a workflow with a parallel block whose second unit writes a record after the unit that ends the thread; a real run through the stand-in executors stops the thread (retry budget spent); `build` names the unit the checkpoint's stop recorded, not the unit of the last record, and `fit` leaves the model with that unit | ✓ 2026-12-08 |
| 1.2 | test | R10, R13 | `plugins/tempergraph/engine/tests/test_why_verb.py` | STD-AC18 | A paused thread whose checkpoint read fails: the test patches `stop_document._snapshot` to raise (as `test_std_ac10` patches `stop_document.status_row`, `_snapshot` and `records`); `why` exits 0, prints one line holding `unreadable` and the error class name, no traceback; `--json` holds `schema_version`, `thread_id`, `workflow`, `state` `unreadable` and `error` only; an unknown thread still exits 2; no existing test of the file pins a changed signature | ✓ 2026-12-08 |
| 1.3 | code | R9 | `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` | | `_unit_item`: for a `stopped` thread the unit is `run.stopped.unit` of the snapshot, else the last of `run.path.units` (as `resume` falls back), else none, and the branch returns there with `(None, None)` when neither is held: remove the fall-through of a `stopped` thread into the `_Fold` of the log (lines 253-257 now return `fold.last_unit` for it), so the fold's last unit is never the unit of a stopped thread; the fold stays only for the other states that reach it (a paused thread with no pending gate); the item stays none; it takes the snapshot as a new argument and `assemble` passes it (the only caller; no test calls `_unit_item`) | |
| 1.4 | code | R10, R11 | `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` | | `build` catches the error of the status-row and snapshot reads and returns `thread_id`, `workflow`, state `unreadable` and `error` (the class name only); `_lines` prints one line for it; `fit` returns an `unreadable` model as it is, like a running one; `to_json` keeps `schema_version` first | ✓ 2026-12-08 |
| 1.5 | code | R10 | `plugins/tempergraph/engine/src/tempergraph/cli/main.py` | | `cmd_why`: an `unreadable` model is written in both forms and the verb exits 0; a `none` state still raises the usage error (exit 2); an error raised after both reads succeeded is not caught (exit 1) | ✓ 2026-12-08 |

### Phase 2: Lists with no noise and no dead end

Goal: `N/A` criteria leave `unmet` and are counted in `not_applicable`; a gate with no step gives its full-output command; a child's pause gives the child's output command or `not recorded` (AC 3), proved on real runs for the gate with no step and for the pause inside a child.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 2.1 | test | R6, R11, R13 | `plugins/tempergraph/engine/tests/test_stop_document.py` | STD-AC7 | A judgement with an `N/A` criterion: `unmet` omits it and `judge.not_applicable` counts it, in both forms and the text line; update the two tests that compare `attempt.judge` as a whole dict (`test_std_ac7_a_failed_check_after_a_command...` giving `{"met": 1, "total": 3, ...}` and `test_std_ac7_a_spent_retry_budget...` giving `{"met": 1, "total": 1, "unmet": []}`) to hold `not_applicable` 0 | |
| 2.2 | test | R7, R13 | `plugins/tempergraph/engine/tests/test_why_run_facts.py` | STD-AC15 | A real run pauses at a gate with no step whose check ran a command (the spec is built in the file): the document's `check.output` is `tempergraph logs <thread> --kind check --session <unit>.1`, running that command through the `logs` verb prints the check folder's output, and a gate whose check ran no command keeps `output` null (as `test_std_ac15_a_real_pause_at_a_gate_with_no_step...` in `test_stop_document.py` still holds) | |
| 2.3 | test | R8, R13 | `plugins/tempergraph/engine/tests/test_why_run_facts.py` | STD-AC19 | A real run pauses inside a sub-workflow's child (child workflow built in the file): `output` is the command that prints the child's check output and its output equals the child folder's; when another check record of another scope names the same unit, `output` is null, the text says `output: not recorded`, and no other check's output is named | |
| 2.4 | code | R6 | `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` | | `_attempt`: `judge.unmet` lists the criteria whose status is neither `MET` nor `N/A`; `judge.not_applicable` counts those graded `N/A`; `_lines` prints the count on the judged line | |
| 2.5 | code | R7 | `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` | | `_gate_check`: when the check folder `checks/<unit>/1` holds output, `output` is `tempergraph logs <thread> --kind check --session <unit>.1` (the folder test the newest-attempt path uses), else null; it takes the thread id and the state root as new arguments and `_attempt` passes them (its only caller) | |
| 2.6 | code | R8 | `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` | | `_attempt` for a child's unit: `output` is the logs command of the child's folder under the parent thread, and null when a check record of another scope (the parent's own, or another child's) names the same unit; `_lines` prints `output: not recorded` for a child's check with a null `output` | |

### Phase 3: The run facts and the attempt history

Goal: the model holds `budgets`, `units`, `cost.sessions`, `run`, `events`, `events_command`, `last_pause`, `attempt.gate`, `attempt.repeat_cause` and `attempt.earlier`, in both forms, with each fact not recorded shown as such (AC 1, AC 2), proved on threads a real run stopped, among them one stopped on its fourth attempt and one stopped after a resume and after a pause answered with `retry`.
Weight: heavy (many-tests)

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 3.1 | test | R1, R2, R3, R13 | `plugins/tempergraph/engine/tests/test_why_run_facts.py` | SDR-AC1 | A real run stopped on its fourth attempt (retry budget): `budgets` names each counter once with limit and cause, `units` lists the four costliest largest first with the left-out count, `cost.sessions` is the status row's session count, in both forms | |
| 3.2 | test | R2, R3, R13 | `plugins/tempergraph/engine/tests/test_why_run_facts.py` | SDR-AC3 | A real run stopped after a resume: `run` holds the engine version, the newest segment and the sequence number of the newest record; `events` holds the last six records newest first, scrubbed and clipped; `events_command` is the exact `events --since` command and printing it shows the oldest listed record first (SDR-AC4) | |
| 3.3 | test | R4, R13 | `plugins/tempergraph/engine/tests/test_why_run_facts.py` | SDH-AC1 | A real run stopped on its fourth attempt: `attempt.gate` holds the verdict with its route target, `attempt.repeat_cause` the cause, `attempt.earlier` the two earlier attempts of the visit one line each, older ones counted; a gate with no attempt gives null, null, empty and the text `no gate verdict recorded` (SDH-AC2) | |
| 3.4 | test | R5, R13 | `plugins/tempergraph/engine/tests/test_why_run_facts.py` | SDR-AC5 | A real run paused, answered with `retry` and stopped again: `last_pause` holds the unit, item, kind and reason of the answered pause; a thread with no answered pause reads `last answered pause: none recorded`; a thread with no counter, log or pause reads each fact as not recorded (SDR-AC2) | |
| 3.5 | test | R1, R4, R11, R13 | `plugins/tempergraph/engine/tests/test_stop_document.py` | STD-AC8 | Assemble-level tests with hand-built records for each new key and for each fact missing; update the tests that compare a whole dict the change widens: `cost` in `test_std_ac8_cost_holds_the_reported...` and `test_std_ac8_a_row_with_no_cost_figure...` (add `sessions`, null when the row lacks it) and the whole `attempt` of `test_std_ac15_a_failed_check_of_a_gate_with_no_attempt...` (adds `gate`, `repeat_cause`, `earlier`); `check_same_facts` still holds for each | |
| 3.6 | code | R1 | `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` | | `assemble` adds `budgets` (each counter once as `<unit>.retries` and `<unit>.loops.<target>`, limit and cause from the `budget` record, other recorded counters under `<unit>.<counter>`) and `cost.sessions` from `cost.counters.sessions` of the row | |
| 3.7 | code | R1 | `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` | | `assemble` adds `units`: the four costliest units largest first from the folded log, and the count left out | |
| 3.8 | code | R2, R3 | `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` | | `assemble` adds `run` (engine version, newest segment, newest sequence number), `events` (last six records of the detail document's kinds, newest first, scrubbed, clipped) and `events_command` (`tempergraph events <thread> --since <seq>` that prints the oldest of them first) | |
| 3.9 | code | R4 | `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` | | `_attempt` adds `gate`, `repeat_cause` and `earlier` (the two entries before the newest in the visit, a contest's own slot, a skipped one left out, with the older count); a gate with no attempt gives null, null and an empty list | |
| 3.10 | code | R5 | `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` | | `assemble` adds `last_pause` for a thread that is not paused: the newest `pause` record before a `human` record, paired by `unit` and `child`, a child's unit as `<child>/<unit>`, a map's item from the pause; none when none | |
| 3.11 | code | R11 | `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` | | `_lines` prints each new fact with the words `not recorded`, `none recorded`, `no gate verdict recorded` and `last answered pause: none recorded`, so the text and JSON hold the same facts | |

### Phase 4: The bound, the two forms and the read-only contract

Goal: `fit` counts and leaves out the four new lists in the order STD-B21 gives, the text form of every stop kind stays within 4,000 characters in the worst case of STD-AC12, the two forms hold the same facts, and the read-only and no-process checks run over threads whose documents hold the new facts (AC 5).
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 4.1 | test | R11, R12 | `plugins/tempergraph/engine/tests/test_stop_document.py` | STD-AC12 | The worst case of every stop kind (300 failed criteria, full budgets, units, events, earlier attempts, last pause; extend `stopped_doc` and `test_std_ac12_a_thread_stopped_on_each_stop_kind...`) stays at most 4,000 characters; the left-out counts of `budgets`, `earlier`, `units` and `events` are in both forms and in the order of STD-B21 (STD-AC13); `schema_version` stays 1 and the two forms hold the same facts (STD-AC9) | |
| 4.2 | test | R13 | `plugins/tempergraph/engine/tests/test_why_verb.py` | STD-AC2 | `why` in both forms on real threads whose documents hold the new facts (stopped after retries, paused after an answer): no file of the state root or the home changes, no executor call, no process started; extends `test_std_ac2_why_changes_no_file...` | |
| 4.3 | test | R13 | `plugins/tempergraph/engine/tests/test_read_only_contract.py` | OVR-AC5 | `test_verbs_on_a_state_root_with_no_lost_runner_start_nothing` adds `why` (text and `--json`) for the finished and the paused thread to its verbs, expecting exit 0, and keeps its checks (no session, no loop child, no tree change) | |
| 4.4 | code | R12 | `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` | | `LISTS`, `_holder` and `_item` gain `budgets`, `earlier`, `units` and `events`, in that order after the six old ones; `fit` leaves each out from its end and counts it in `left_out`; `_lines` prints the new counts on the last line | |

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_stop_document.py tests/test_why_verb.py tests/test_why_run_facts.py tests/test_spec_budget.py tests/test_contract_tables.py tests/test_read_only_contract.py`
- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/tempergraph/engine/tests/test_why_run_facts.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_stop_document.py tests/test_why_verb.py tests/test_why_run_facts.py tests/test_spec_budget.py tests/test_contract_tables.py tests/test_read_only_contract.py` |
| AC 2 | `plugins/tempergraph/engine/tests/test_why_run_facts.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_stop_document.py tests/test_why_verb.py tests/test_why_run_facts.py tests/test_spec_budget.py tests/test_contract_tables.py tests/test_read_only_contract.py` |
| AC 3 | `plugins/tempergraph/engine/tests/test_why_run_facts.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_stop_document.py tests/test_why_verb.py tests/test_why_run_facts.py tests/test_spec_budget.py tests/test_contract_tables.py tests/test_read_only_contract.py` |
| AC 4 | `plugins/tempergraph/engine/tests/test_why_verb.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_stop_document.py tests/test_why_verb.py tests/test_why_run_facts.py tests/test_spec_budget.py tests/test_contract_tables.py tests/test_read_only_contract.py` |
| AC 5 | `plugins/tempergraph/engine/tests/test_stop_document.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_stop_document.py tests/test_why_verb.py tests/test_why_run_facts.py tests/test_spec_budget.py tests/test_contract_tables.py tests/test_read_only_contract.py` |

## 4. Docs to update

- None. The four stop specs already state every behaviour (discovery wrote them) and no other document names a key of the stop document: `engine-cli.spec.md` names the verb only, and the guides name `why` only for the machine's turn wait, which does not change. `why.sh` is not in this repository. The engine's changelog and release data are bookkeeping files the release step writes.
