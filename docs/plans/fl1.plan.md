---
task: fl1
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/run-detail-reading.spec.md, plugins/tempergraph/docs/specs/durability-and-resume.spec.md, plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md, plugins/temperspec-tgraph/docs/specs/package-test-suite.spec.md, plugins/tempergraph/docs/specs/supervision-cost.spec.md, plugins/tempergraph/docs/specs/run-control.spec.md]
---

# Plan: tests that fail by chance stop depending on time and side files

## 0. Hand-off

- Triage note: `docs/tasks/fl1.triage.md`. Hand-off: `docs/tasks/fl1.handoff.md`.
- Specs read: the six in the front matter. No product code changes: discovery found no defect.
- Why this design: each test now holds still or counts what it used to race against. The checkpoint writer is held while two states are compared, work is counted, and durations are given by the test.
- Opened beyond the reading list, for criterion 4 and RCT-AC14: `durability/control.py`, `run/runner.py`, `run/command_turn.py` (poll interval), `model/validate.py` (council rounds), `run-control.spec.md`, `supervision-cost.spec.md`, the engine tests named in the search below, and `tempergraph.commands.json`.
- Complexity: `complex`. Seven test files need a row each (limit six), and phase 3 is long-running.

### For the expand step and the code step

- Every test passes at the base commit, so every test row has a `Guard` text naming what it guards.
- Every test row also names R6. The new forms of the three named tests carry `AC 1`, `AC 2` and `AC 3` in a comment beside their spec ids; the other two changed tests of R5 carry `AC 4`.
- `tests/conftest.py`, `hash_state(root)`: `hash_tree(root)` less every `*-shm` file and every `*-wal` file of at most 32 bytes (no frame), as DUR-B24 says.
- `tests/test_self_check.py`: the test wraps `SqliteSaver.put` and `SqliteSaver.put_writes` so that both take one `threading.RLock`. The stand-in holds it from before its first hash until after its second, so no save of the run lands in between, whatever the machine or the library does. A write by the preview still shows: its own thread may re-enter the lock, and its check worker is another process. `Previewing` takes the lock as an optional argument (`test_shared_files.py` subclasses it). Compare with `hash_state`, keep today's exclusions, and assert that `checkpoints/demo.sqlite` is among the files compared.
- `tests/test_durability.py` (DUR-AC24): a paused thread, with a second writer (`open_saver`) opened before the drive and held, so the `-wal` holds records (assert over 32 bytes). Run `status`, `wait` and `detail`; after each, the `checkpoints` and `writes` rows (read through `open_readonly`) and `hash_state` are unchanged. Close the holder and repeat.
- `tests/test_detail.py`: `test_read_only_and_fast`, `DETAIL_K`, the `QUIET_*` values and the two scripted timing tests give way to three tests. RDD-AC2: `_running_thread`, with the run lock and a checkpoint writer held, built 100 times, `hash_state` unchanged. RDD-AC23: for the paused fixture lengthened by 5 000 `check` records, and for `test_lost_runner.kill` with `spec_of()`, count the bytes read: patch `io.open` and `builtins.open` so that a read of that `run.jsonl` goes through an `io.FileIO` subclass adding what `read`, `readinto` and `readall` return; assert size <= bytes <= 2 × size, and that one `read_text` counts exactly the size. RDD-AC24: count interpreter instructions of the calling thread (`sys.monitoring` `INSTRUCTION` events where it exists, else `sys.settrace` with `f_trace_opcodes`), garbage collection off, one build first to warm up; count at 5 000 added `check` records on `review` and at 10 000; assert the second is at most twice the first, and that the same counter gives a quadratic function a ratio over 2.
- `tests/conftest.py` and its importers: the test of the two criteria lines becomes `test_the_hook_criterion_states_a_multiple_and_no_seconds` (SCO-AC4 only; it fails on this tree today, because RDD-AC2 moved). The three helper tests are imported by `tests/test_supervision_cost.py`; `tests/test_detail.py` drops those imports.
- `tests/test_supervision_cost.py`: `test_hook_failure_is_safe` passes `timer=time.process_time` to `within_calibration`, so waiting for a processor does not count; SCO-AC4 ("timed in the same process") stays as worded. So that a delay by sleeping still fails, it also sums the seconds the failing run asks `time.sleep` for and asserts at most 2.0 (SCO-B11).
- `tests/test_stop_now_reaches_sessions.py`: the `now` test of RCT-AC14 drops `recorded_after < 2.0`. It wraps `StopWatcher.check` and asserts: the watcher's `poll_s` is at most 1.0; no check that began after `request_stop` returned came back empty before the one that took the request; that one ran on the `stop-watcher` thread, began while the session's process group was alive, and left the `stop_requested` record when it returned. So the record follows within one poll interval. The two drain tests keep their observation window.
- `tests/test_package_suite_runner.py`: PTS-AC7 writes 25 empty tests and a plugin `given_durations.py` in a folder of its own, added to `PYTEST_PLUGINS` after `conftest` and to `PYTHONPATH`. Its `pytest_runtest_makereport` wrapper sets each report's `duration`: a distinct number of seconds per test for `call` (100 and up), 0 for `setup` and `teardown`. Assert that the `call` lines are exactly the 20 largest, each with its seconds, in falling order, on workers and with `-n 0`.

### Evidence for the report (one-off, nothing of it committed)

- Before editing a test, make its old form fail: the preview with `SqliteSaver.put` sleeping 0.5 s; the detail with a 2 s sleep inside each build; PTS-AC7 with a teardown that sleeps 0.5 s; the hook test with a 1 s sleep in the failing run only; the `now` stop test with a 2.5 s delay in the watcher's check. Then run the new form under the same.
- Repeat every changed test 50 times, alone and beside load (`-n 0`): a temporary `parametrize("_round", range(50))`, and for load a temporary autouse module fixture that starts `os.cpu_count()` processes `python -c "while True: pass"` and kills them in `finally`.
- Put the dependency of each test, both failures and passes, the repeat numbers and the search list in `docs/tasks/fl1.report.md`, in a section `## Evidence`.

### The search of criterion 4

- A limit on measured seconds is an upper bound that an assertion puts on a measured duration. It can fail the same way when the quiet machine already uses a quarter of it, or when the bound is a multiple of another measurement. Lower bounds, fake or scripted clocks, poll deadlines and child timeouts are no such limit.
- Changed: the three named tests, the hook timing and the `now` stop record.
- Named and kept, because each bound is over four times the quiet time and only tells a finished thing from a hung one (file:line under the engine's `tests/`): `test_calibration_case_intake.py:836`, `test_central_stats_forget.py:143`, `test_checks.py:69`, `test_command_turn_checks.py:108-112`, `test_command_turn_declared.py:153`, `test_command_turn_holds.py:91,282`, `test_command_turn_overlap.py:113` (its bound also grows with the machine's measured start cost), `test_command_turn_runs.py:210`, `test_command_turn_worker.py:287`, `test_control.py:70`, `test_detached_cli.py:249,266`, `test_gate_normalising_step.py:368`, `test_launcher.py:139,163`, `test_outside_calls.py:182`, `test_repository_versions.py:594`, `test_reservations.py:184`, `test_script_cache.py:190`, `test_stop_now_claude.py:94`, `test_stop_now_cost.py:104`, `test_stop_now_reaches_sessions.py:99-138`, `test_workspace.py:340`. The package's tests hold none. The quiet times are judged from the code, not measured: the code step puts each named test's quiet duration (`--durations=0`) beside its reason.
- Folders with an open database: besides the preview test, only `test_shared_files.py:86-96` reads the state root during a run, and it asks whether each changed file is a shared one, which the database's files are. Other comparisons run after the writer closed (the runner closes it in a `finally`) or hold only a run lock. The two real-folder guards excuse shared files while a run lock is held.
- The code step repeats the search (`monotonic`, `perf_counter`, `duration_s`, `waited`, `hash_tree`, `stat_tree`, `rglob`) and adds to the report any place this list lacks, classed by the same rule.

### Open lines, settled

- U1: answered in the hand-off; R1.
- U2: in the package runner file only PTS-AC7 depends on time. The worker-prefix tests give each worker a file at the start, and the child limits are timeouts. pytest's list ranks phases, so setup and teardown are given 0.
- U3: the definition above. U4: every changed test is repeated.
- Comparing two moments of a live attempt: the held lock (R1).
- SCO-AC4 needs no rewording, so no spec changes in the code step.
- RDD-B6's 100 builds are its scenario, and the RDD-AC2 test does them.
- DUR-B24: a side file a reader creates or changes is not state, so `hash_state` leaves both out; OVR-B15's "create nothing" asks for no change here. DUR-B4's open modes are left as discovery wrote them.
- RDD-B33: it counts interpreter instructions, as it says. Council rounds are at most 3 (`model/validate.py:320`), so their rebuild does not grow with a real log. Items that add attempts are outside the behaviour.
- A counted test that fails on this tree shows a real defect. No row here fixes one: its row stays unmarked and the report names the defect.
- Reach (`stop_document.py`, `local_report.py`, the CLI verb, the nodes, the run log reader): no product code changes, so none is touched.
- PNT-B1: the package test's scratch files name no spec, record, id or folder of a repository a workflow runs on. No engine test names a workflow.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 2 | The check preview is shown to write no state, compared while the run saves nothing, a reader's side files apart | CHK-B17, CHK-B7, CHK-AC6, DUR-B24 |
| R2 | AC 2 | `status`, `wait` and the run detail are shown to change nothing but a reader's side files | DUR-B4, DUR-B24, DUR-AC24, RDD-B6, RDD-AC2 |
| R3 | AC 2 | Building the detail reads the log at most twice and its work grows no faster than the log, both counted | RDD-B32, RDD-AC23, RDD-B33, RDD-AC24 |
| R4 | AC 2 | The suite lists its 20 slowest tests with their seconds, on durations the test gives | PTS-B7, PTS-AC7 |
| R5 | AC 4 | The hook-failure timing and the `now` stop record no longer fail because the machine is busy | SCO-B11, SCO-AC4, RCT-B7, RCT-AC14 |
| R6 | AC 1, AC 3, AC 4 | For each changed test the report shows its old dependency failing and the new form passing, 50 repeats alone and under load, and the search with its reasons | CHK-AC6, RDD-AC2, PTS-AC7, SCO-AC4, RCT-AC14 |

## 2. Phases

### Phase 1: Reading changes no state

Goal: the preview and the read-only verbs are compared so that neither a save of the run nor a reader's side file turns a sound tree red.
Weight: light

### Phase 2: Counts instead of the clock

Goal: the detail, the hook failure and the `now` stop record are proved by counted bytes, instructions, sleeps and polls, or by processor time.
Weight: light

### Phase 3: Given durations and the evidence

Goal: the slowest-tests list is proved on durations the test gives, and the report holds the failures on purpose, the repeats and the search.
Weight: heavy (long-running)

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/temperspec-tgraph && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`

## 4. Docs to update

- None: the specs were written by discovery, and no document describes how these tests measure.
