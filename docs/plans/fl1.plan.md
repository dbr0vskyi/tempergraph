---
task: fl1
complexity: complex
status: stopped-by-operator
specs: [plugins/tempergraph/docs/specs/run-detail-reading.spec.md, plugins/tempergraph/docs/specs/durability-and-resume.spec.md, plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md, plugins/temperspec-tgraph/docs/specs/package-test-suite.spec.md, plugins/tempergraph/docs/specs/supervision-cost.spec.md, plugins/tempergraph/docs/specs/run-control.spec.md]
---

# Plan: tests that fail by chance stop depending on time and side files

## 0. Hand-off

- Triage note: `docs/tasks/fl1.triage.md`. Hand-off: `docs/tasks/fl1.handoff.md`.
- Specs read: the six in the front matter. No product code changes: discovery found no defect.
- Why this design: each test now holds still or counts what it used to race against. The checkpoint writer is held while two states are compared, work is counted, and durations are given by the test. The hook timing and the `now` stop record are still durations, as SCO-AC4 and RCT-AC14 say: each counts every wait of the code under test and sets aside only the busy machine.
- Opened beyond the reading list, for criterion 4 and RCT-AC14: `durability/control.py`, `run/runner.py`, `run/command_turn.py` (poll interval), `model/validate.py` (council rounds), `run-control.spec.md`, `supervision-cost.spec.md`, the engine tests named in the search below, `tempergraph.commands.json` and, for the platform CI runs on, `.github/workflows/ci.yml`.
- Also opened, to size the phases: `docs/tasks/fl1.report.md`, `durability/control.py` (`StopWatcher`), the phase step's session limit in `workflow/temperspec/__init__.py` and `phase-coding.spec.md` of the package.
- Complexity: `complex`. Seven test files need a row each (limit six), and phases 4 to 14 are long-running.
- Phase sizes: a phase session ends after 3600 s. The 50 rounds of every changed test take about 1 h 40 alone and twice that under load (quiet durations in the report), so phases 5 to 14 each hold at most about 2,300 s of expected test runs.

### For the expand step and the code step

- Every test passes at the base commit, so every test row has a `Guard` text naming what it guards.
- Row 2.4 is the one test row to build: its file holds a form that fails when the machine is busy. Rows 3.2 and later run only after 2.4.
- Rows 1.1, 2.2, 2.3 and 3.1 have empty marks, and their files already hold what they ask: row 2.5 changed the file of 1.1 and 2.2 after they were marked, and the text of 2.3 and 3.1 differs from the text they were marked with. Check each against its file, run the file's tests and mark the row, with no change to the file. Rows 1.2, 1.3, 2.1 and 2.5 keep their marks.
- Every row of `docs/tasks/fl1.report.md` has an empty mark, because later commits changed that file. Rows 3.2 and 4.1 ask for new text. Rows 5.1 to 14.1 run only the series the report lacks or shows as `not run`; where it lacks none, check the row's series are there and mark the row.
- The repeats table reads `not run` for the `now` stop test, the hook test and the hook criterion test; rows 5.1, 6.1 and 10.1 run them. Every other recorded series stands: its test does not change.
- Every test row also names R6. The new forms of the three named tests carry `AC 1`, `AC 2` and `AC 3` in a comment beside their spec ids; the other two changed tests of R5 carry `AC 4`.
- `tests/conftest.py`, `hash_state(root)`: `hash_tree(root)` less every `*-shm` file and every `*-wal` file of at most 32 bytes (no frame), as DUR-B24 says.
- `tests/test_self_check.py`: the test wraps `SqliteSaver.put` and `SqliteSaver.put_writes` so that both take one `threading.RLock`. The stand-in holds it from before its first hash until after its second, so no save of the run lands in between, whatever the machine or the library does. A write by the preview still shows: its own thread may re-enter the lock, and its check worker is another process. `Previewing` takes the lock as an optional argument (`test_shared_files.py` subclasses it). Compare with `hash_state`, keep today's exclusions, and assert that `checkpoints/demo.sqlite` is among the files compared.
- `tests/test_durability.py` (DUR-AC24): a paused thread, with a second writer (`open_saver`) opened before the drive and held, so the `-wal` holds records (assert over 32 bytes). Run `status`, `wait` and `detail`; after each, the `checkpoints` and `writes` rows (read through `open_readonly`) and `hash_state` are unchanged. Close the holder and repeat.
- `tests/test_detail.py`: `test_read_only_and_fast`, `DETAIL_K`, the `QUIET_*` values and the two scripted timing tests give way to three tests. RDD-AC2: `_running_thread`, with the run lock and a checkpoint writer held, built 100 times, `hash_state` unchanged. RDD-AC23: for the paused fixture lengthened by 5 000 `check` records, and for `test_lost_runner.kill` with `spec_of()`, count the bytes read: patch `io.open` and `builtins.open` so that a read of that `run.jsonl` goes through an `io.FileIO` subclass adding what `read`, `readinto` and `readall` return; assert size <= bytes <= 2 × size, and that one `read_text` counts exactly the size. RDD-AC24: count interpreter instructions of the calling thread (`sys.monitoring` `INSTRUCTION` events where it exists, else `sys.settrace` with `f_trace_opcodes`), garbage collection off, one build first to warm up; count at 5 000 added `check` records on `review` and at 10 000; assert the second is at most twice the first, and that the same counter gives a quadratic function a ratio over 2.
- `tests/conftest.py` and its importers: the test of the two criteria lines becomes `test_the_hook_criterion_states_a_multiple_and_no_seconds` (SCO-AC4 only; it fails on this tree today, because RDD-AC2 moved). The three helper tests are imported by `tests/test_supervision_cost.py`; `tests/test_detail.py` drops those imports.
- `tests/conftest.py`, `within_calibration`: the hook timing is wall-clock time, so a failing hook that blocks in any way counts (SCO-AC4 asks for its duration). It could fail by chance because one timing of each was compared and a burst of load could fall on the work alone. It now times the work, the calibration, the calibration and the work, in that order, and compares the shortest of each. A burst falls on one timing and the other stands; a load that starts or stops part way leaves one work timing on the quieter side; a delay the failing path pays on each run is in both. All four are always timed, so this is no rerun of a failed test.
- `tests/test_supervision_cost.py`: `test_hook_failure_is_safe` times with the default clock. `process_time` and the `time.sleep` sum go: processor time misses every blocking wait, and the sum caught only one kind.
- `tests/test_stop_now_reaches_sessions.py`: the `now` test bounds when the record lands, at the 2.0 s of RCT-AC14, less the seconds the `stop-watcher` thread waited for a processor (`/proc/self/task/<id>/schedstat`, second field, nanoseconds; CI runs on Linux). That field counts only time spent runnable and not running, so a sleep, a lock, a file wait or a busy loop of the product still counts. The request is written as a check of the watcher returns, the latest point of a poll interval, so a quiet run records after about 1 s and a late product fails on every run. The loop's own waits are recorded and each must be at most 1.0 s: reading `poll_s` alone would pass a loop that waits longer. The group is sampled by one `on_take` wrapper for each watcher, put in place once when the watcher is made, and that wrapper also names the taking check and notes what is measured of it. A returned request does not name it: every check after the taking returns it too, the run's main thread checks as well (`run/runner.py:342`), and the watcher's starved thread may end its check after the main thread's, or after `start` has returned. The two drain tests keep their observation window.
- `tests/test_package_suite_runner.py`: PTS-AC7 writes 25 empty tests and a plugin `given_durations.py` in a folder of its own, added to `PYTEST_PLUGINS` after `conftest` and to `PYTHONPATH`. Its `pytest_runtest_makereport` wrapper sets each report's `duration`: a distinct number of seconds per test for `call` (100 and up), 0 for `setup` and `teardown`. Assert that the `call` lines are exactly the 20 largest, each with its seconds, in falling order, on workers and with `-n 0`.

### Evidence for the report (one-off, nothing of it committed)

- The dependency of each test, both failures and passes, the repeat numbers and the search list go in `docs/tasks/fl1.report.md`, in a section `## Evidence`. The report's dependency table already holds the old forms' failures on purpose.
- The code step keeps `## Evidence` as the phases wrote it and puts `## Rows` before it.

### Repeats (rows 5.1 to 14.1)

- A series is 50 rounds of one test, or of the cases a row names, either alone or under load, with `-n 0`.
- Rounds: a temporary `@pytest.mark.parametrize("_round", range(B))` and `_round` argument on the test, `B` the batch size the row gives. Run `cd <folder> && python -m pytest -n 0 <file> -k <name>` 50 / `B` times, one after another (half as often for half a series), each shell call with a timeout of 600000 ms. A command must end within 540 s; if one does not, halve `B`. A command ended by the timeout is no failed round: run it again with the smaller batch.
- Alone: one command at a time, with nothing else of the session running.
- Under load: a temporary autouse module fixture in the same test file starts `os.cpu_count()` busy processes (`python -c`) and kills them in `finally`. Each also ends by itself when its parent is gone or after 600 s, so a killed command leaves none behind.
- The imported hook criterion test takes no `_round` argument: repeat it through a temporary parametrized wrapper in `test_supervision_cost.py`.
- Write each series into the report's repeats table as soon as it ends: rounds passed and seconds, and `25 + 25` where a series is spread over two phases. A later visit of a phase runs only what the report lacks.
- A round that fails is a finding against the changed test: record it, leave the row unmarked and end with `UPSTREAM plan:` naming the test and the failure.
- Before the session ends, remove every temporary edit: `git status` shows only the report and the plan changed.

### The search of criterion 4

- A limit on measured seconds is an upper bound that an assertion puts on a measured duration. It can fail the same way when the quiet machine already uses a quarter of it, or when the bound is a multiple of another measurement. Lower bounds, fake or scripted clocks, poll deadlines and child timeouts are no such limit.
- Changed: the three named tests, the hook timing and the `now` stop record. The last two remain upper bounds on measured seconds, because their criteria are durations. They cannot fail the same way: the hook compares the shortest of two timings of each, and the stop record sets aside the watcher's wait for a processor.
- Named and kept, because each bound is over four times the quiet time and only tells a finished thing from a hung one (file:line under the engine's `tests/`): `test_calibration_case_intake.py:836`, `test_central_stats_forget.py:143`, `test_checks.py:69`, `test_command_turn_checks.py:108-112`, `test_command_turn_declared.py:153`, `test_command_turn_holds.py:91,282`, `test_command_turn_overlap.py:113` (its bound also grows with the machine's measured start cost), `test_command_turn_runs.py:210`, `test_command_turn_worker.py:287`, `test_control.py:70`, `test_detached_cli.py:249,266`, `test_gate_normalising_step.py:368`, `test_launcher.py:139,163`, `test_outside_calls.py:182`, `test_repository_versions.py:594`, `test_reservations.py:184`, `test_script_cache.py:190`, `test_stop_now_claude.py:94`, `test_stop_now_cost.py:104`, `test_stop_now_reaches_sessions.py:99-138`, `test_workspace.py:340`. The package's tests hold none. The quiet times are judged from the code, not measured: the code step puts each named test's quiet duration (`--durations=0`) beside its reason.
- Folders with an open database: besides the preview test, only `test_shared_files.py:86-96` reads the state root during a run, and it asks whether each changed file is a shared one, which the database's files are. Other comparisons run after the writer closed (the runner closes it in a `finally`) or hold only a run lock. The two real-folder guards excuse shared files while a run lock is held.
- Row 4.1 repeats the search (`monotonic`, `perf_counter`, `duration_s`, `waited`, `hash_tree`, `stat_tree`, `rglob`) and adds to the report any place this list lacks, classed by the same rule.

### Open lines, settled

- U1: answered in the hand-off; R1.
- U2: in the package runner file only PTS-AC7 depends on time. The worker-prefix tests give each worker a file at the start, and the child limits are timeouts. pytest's list ranks phases, so setup and teardown are given 0.
- U3: the definition above. U4: every changed test is repeated.
- Comparing two moments of a live attempt: the held lock (R1).
- SCO-AC4 and RCT-AC14 are proved as worded, so no spec changes in the code step.
- The scripted-timer tests of `within_calibration` read no clock, so they are not repeated, apart from the criterion text test that the hook series already takes with it.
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
| R5 | AC 4 | The hook-failure timing and the `now` stop record no longer fail because the machine is busy, and still fail when the code under test is late, whatever it waits on | SCO-B11, SCO-AC4, RCT-B7, RCT-AC14 |
| R6 | AC 1, AC 3, AC 4 | For each changed test the report shows its old dependency failing and the new form passing, 50 repeats alone and under load, and the search with its reasons | CHK-AC6, RDD-AC2, PTS-AC7, SCO-AC4, RCT-AC14 |

## 2. Phases

### Phase 1: Reading changes no state

Goal: the preview and the read-only verbs are compared so that neither a save of the run nor a reader's side file turns a sound tree red.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 1.1 | test | R1, R2, R6 | `plugins/tempergraph/engine/tests/conftest.py` | DUR-AC24 | Add `hash_state(root)` beside `hash_tree`: the result of `hash_tree(root)` less every `*-shm` file and every `*-wal` file of at most 32 bytes (no frame), as DUR-B24 says, with that id in its docstring. `hash_tree` stays unchanged | ✓ 2026-12-24 | a reader's side files are no state, and every other file and folder of the tree is still compared |
| 1.2 | test | R1, R6 | `plugins/tempergraph/engine/tests/test_self_check.py` | CHK-AC6 | `Previewing` takes an optional `threading.RLock` argument (its existing subclasses and callers stay valid). `test_a_preview_writes_no_state_and_spends_no_budget` wraps `SqliteSaver.put` and `SqliteSaver.put_writes` with `monkeypatch` so that both take that lock; the stand-in holds it from before its first hash until after its second, so no save of the run lands in between. Both hashes use `hash_state` with today's exclusions (`tickets/`, `checks/`, `command_runs`), and the test asserts that `checkpoints/demo.sqlite` is among the files compared. The comment on the test reads `CHK-AC6, AC 1, AC 2, AC 3` | ✓ 2026-12-24 | a preview writes no state and spends no budget, shown while the run saves nothing |
| 1.3 | test | R2, R6 | `plugins/tempergraph/engine/tests/test_durability.py` | DUR-AC24 | New test: a paused thread, with a second writer (`open_saver`) opened before the drive and held so that the `-wal` holds records (assert it is over 32 bytes). Run `status`, `wait` and `detail`; after each, the `checkpoints` and `writes` rows read through `open_readonly` and `hash_state(root)` are unchanged. Close the holder and repeat the three reads with the same assertions | ✓ 2026-12-24 | `status`, `wait` and the run detail change nothing but a reader's side files |

### Phase 2: Counts instead of the clock

Goal: the detail is proved by counted bytes and instructions, and the hook failure and the `now` stop record by durations that a busy machine does not stretch.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 2.1 | test | R2, R3, R6 | `plugins/tempergraph/engine/tests/test_detail.py` | RDD-AC2, RDD-AC23, RDD-AC24 | Remove `test_read_only_and_fast`, `DETAIL_K`, the `QUIET_*` values, `test_a_machine_ten_times_slower_passes_the_timing`, `test_code_ten_times_slower_fails_the_timing` and the imports then unused (`CEILING_S`, `scripted_timer`, `within_calibration` and the three helper tests of `conftest.py`). Add three tests, each commented with its spec ids and `AC 1, AC 2, AC 3`. RDD-AC2 (RDD-B6): on `_running_thread` with the run lock and a checkpoint writer held, build the detail 100 times and assert `hash_state` unchanged. RDD-AC23 (RDD-B32): for the paused fixture lengthened by 5 000 `check` records, and for `test_lost_runner.kill` with `spec_of()`, patch `io.open` and `builtins.open` so that a read of that `run.jsonl` goes through an `io.FileIO` subclass adding what `read`, `readinto` and `readall` return; assert size <= bytes <= 2 × size, and that one `read_text` counts exactly the size. RDD-AC24 (RDD-B33): count interpreter instructions of the calling thread (`sys.monitoring` `INSTRUCTION` events where it exists, else `sys.settrace` with `f_trace_opcodes`), garbage collection off, one build first to warm up; count at 5 000 added `check` records on `review` and at 10 000; assert the second is at most twice the first, and that the same counter gives a quadratic function a ratio over 2 | ✓ 2026-12-24 | reading the detail changes no state, reads the log at most twice and does work that grows no faster than the log |
| 2.2 | test | R5, R6 | `plugins/tempergraph/engine/tests/conftest.py` | SCO-AC4 | `test_the_two_criteria_state_a_multiple_and_no_seconds` becomes `test_the_hook_criterion_states_a_multiple_and_no_seconds`, which reads the SCO-AC4 line of `supervision-cost.spec.md` only, with the same two assertions and the comment `SCO-AC4`; the comment above the helper tests names `test_supervision_cost.py` as the file that imports them | ✓ 2026-12-24 | the hook criterion states a multiple in the same process and no seconds |
| 2.5 | test | R5, R6 | `plugins/tempergraph/engine/tests/conftest.py` | SCO-AC4 | `within_calibration` calls and times `work`, `calibration`, `calibration`, `work`, in that order, with `timer`, and applies the ceiling and `k` to the shortest work time and the shortest calibration time; it returns what the last `work` returned, and its docstring says so and why. `scripted_timer(calibration_s, work_s)` answers the eight reads in that order, so the helper tests here and in `test_supervision_cost.py` keep their calls and messages. No other caller exists | ✓ 2026-12-24 | the helper passes a machine ten times slower and fails work ten times slower or over the ceiling |
| 2.3 | test | R5, R6 | `plugins/tempergraph/engine/tests/test_supervision_cost.py` | SCO-AC4 | Keep the import of the three helper tests of `conftest.py`. `test_hook_failure_is_safe` calls `within_calibration` with `k=HOOK_K` and no `timer`, and drops the `time.sleep` wrapper, `slept` and its assertion. `failing_hooks` and `healthy_hooks` run twice each, so every call takes a session id of its own (`F1`, `F2`, `H1`, `H2`): no run reads another's journal or transcript offset. `failing_hooks` patches `sco.append` inside `monkeypatch.context()`, so a healthy run after it has nothing injected. Assert the injected sessions are exactly the two failing ones. Add `test_one_slow_timing_does_not_fail_the_hook_timing`: a local timer that reports the first work timing as ten times the others passes with `HOOK_K`. Comments read `SCO-AC4, AC 4` | ✓ 2026-12-24 | a failing hook exits 0, says nothing and takes at most `HOOK_K` times the healthy calls, whatever it waits on |
| 2.4 | test | R5, R6 | `plugins/tempergraph/engine/tests/test_stop_now_reaches_sessions.py` | RCT-AC14 | Keep `processor_wait` and the `after_check` argument of `stop_when` as the file holds them. In `test_rct_ac14_a_now_request_is_recorded_when_taken`, the taking check is the one whose `on_take` ran, never the first appended check that returned a request. The wrapper of `StopWatcher.__init__` wraps the watcher's `_done.wait` to record each timeout asked, and puts one `on_take` wrapper on the watcher, once. That wrapper samples whether the group is alive, calls the original and then itself appends one entry to a list `takes`: the calling thread's name, that sample, `time.monotonic()` as the original returned (the landing time), the thread's `processor_wait` then less its `processor_wait` as its previous check ended (0.0 before its first), and whether the log holds `stop_requested`. The `check` wrapper appends to `checks` only when the check began and whether it came back empty, stores the thread's `processor_wait` by thread ident as the check ends and, on the `stop-watcher` thread, sets the event after that. Remove `at_take` and the search for the first check with a request. Assert, without reading the order of `checks`: at least one wait was asked and each is at most 1.0; `takes` holds exactly one entry; no check that began after `request_stop` returned came back empty; the entry's thread is `stop-watcher`, the group was alive and the record was in the log; the landing time less `returned`, less the entry's processor wait, is at most 2.0 (RCT-AC14), with the numbers in the message; one `stop_requested` record of mode `now`. The comment reads `RCT-AC14, AC 4` | ✓ 2026-12-24 | a `now` request is recorded once, while the session runs, within 2 s of the request, by a watcher that waits at most 1 s between checks |

### Phase 3: Given durations and the dependencies

Goal: the slowest-tests list is proved on durations the test gives, and the report says what each old form depended on.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 3.1 | test | R4, R6 | `plugins/temperspec-tgraph/tests/test_package_suite_runner.py` | PTS-AC7 | `test_pts_ac7_the_twenty_slowest_tests_are_listed_with_their_seconds` writes 25 empty tests and, in a folder of its own, a plugin `given_durations.py` whose `pytest_runtest_makereport` wrapper sets each report's `duration`: a distinct number of seconds per test for `call` (100 and up), 0 for `setup` and `teardown`. The plugin is added to `PYTEST_PLUGINS` after `conftest` and its folder to `PYTHONPATH`. It asserts that the `call` lines are exactly the 20 largest, each with its seconds, in falling order, on workers and with `-n 0`. The scratch files name no spec, record, id or folder of a repository a workflow runs on (PNT-B1). The comment on the test reads `PTS-AC7, AC 1, AC 2, AC 3`, with no `task AC 5`: the task's criteria are 1 to 4 | ✓ 2026-12-24 | a run lists its 20 slowest tests with their seconds |
| 3.2 | docs | R6 | `docs/tasks/fl1.report.md` | | In `## Evidence`, rewrite the `now` stop row of the dependency table and the three "Stop" notes under it from the runs below, stating only what the form of row 2.4 does; the hook row, the hook notes and every other row stay and are not measured again. All injected code is temporary and removed; the old form is the test at the run's base commit, and its recorded results stand (it fails beside 16 busy processes and passes under the first late-product sleep). Stop, load: once the request is written, pin the watcher's thread to one CPU at nice 19 (`os.setpriority` on its native id) beside busy processes pinned there; the new form passes 10 runs beside 8 and 10 beside 16. Stop, a late return: a 3 s sleep on the `stop-watcher` thread only, between `session_stop.request` and the return of `StopWatcher.check` in `durability/control.py`, so the main thread's check ends first and the watcher's has not ended when `start` returns; the new form passes. Stop, a late product, one at a time in `durability/control.py`: a 2.5 s sleep ahead of `take_stop`, a 2.5 s sleep between `take_stop` and `on_take`, and `self._done.wait(self.poll_s * 3)`; the new form fails under each. A new form that does not do what is said here, or a missing `schedstat` file, leaves this row unmarked and ends with `UPSTREAM plan:` naming it. The `now` stop, hook failure and hook criterion rows of the repeats table read `not run` until rows 5.1, 6.1 and 10.1 run them | ✓ 2026-12-24 | |

### Phase 4: The search

Goal: the report lists every other place of the two dependencies, each with its reason and its quiet figure.
Weight: heavy (large-context)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 4.1 | docs | R6 | `docs/tasks/fl1.report.md` | | In the search part of `## Evidence`: repeat the search of both test folders; give each upper bound of section 0's list its quiet duration (`-n 0 --durations=0`, a few files per command) beside its reason; class any place the list lacks by the same rule; and for each `hash_tree`, `stat_tree` and `rglob` comparison say whether a database writer is open during it. Where a test's duration is over a quarter of its bound, measure the bounded value itself (a temporary print). A place whose bounded value is over a quarter of the bound, or that compares a folder with an open database, can fail the same way: leave the row unmarked and end with `UPSTREAM plan:` naming it. The hook timing and the `now` stop record are changed places, not judged by the quarter rule: list each with section 0's reason it cannot fail the same way and its quiet figure (the ratio of the shortest timings, and the seconds from request to record). Where the report already holds the rest of the search, do not measure it again: keep it and bring the line numbers of the two changed test files up to date | dropped 2026-12-24 | The operator ended the run before this phase; the repeats are made in CI by the landing review, not by paid sessions. |

### Phase 5: Preview under load, stop and durability

Goal: the report holds the preview's series under load and both series of the stop and durability tests.
Weight: heavy (long-running)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 5.1 | docs | R6 | `docs/tasks/fl1.report.md` | | Run and record, as section 0 says: `test_a_preview_writes_no_state_and_spends_no_budget` under load (`B` 5); `test_rct_ac14_a_now_request_is_recorded_when_taken` alone and under load, and the test row 1.3 added to `test_durability.py` alone and under load (`B` 50) | dropped 2026-12-24 | The operator ended the run before this phase; the repeats are made in CI by the landing review, not by paid sessions. |

### Phase 6: Preview alone, hook under load

Goal: the report holds the preview's series alone and the hook test's series under load.
Weight: heavy (long-running)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 6.1 | docs | R6 | `docs/tasks/fl1.report.md` | | Run and record, as section 0 says: `test_a_preview_writes_no_state_and_spends_no_budget` alone (`B` 10); `test_hook_failure_is_safe`, all five cases, and `test_the_hook_criterion_states_a_multiple_and_no_seconds`, both collected from `test_supervision_cost.py`, under load (`B` 10) | dropped 2026-12-24 | The operator ended the run before this phase; the repeats are made in CI by the landing review, not by paid sessions. |

### Phase 7: Detail leaves the state unchanged

Goal: the report holds both series of the detail's state comparison.
Weight: heavy (long-running)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 7.1 | docs | R6 | `docs/tasks/fl1.report.md` | | Run and record, as section 0 says: `test_building_the_detail_leaves_the_state_root_unchanged` alone and under load (`B` 10) | dropped 2026-12-24 | The operator ended the run before this phase; the repeats are made in CI by the landing review, not by paid sessions. |

### Phase 8: Bytes read, paused thread

Goal: the report holds both series of the byte count on the paused, lengthened thread.
Weight: heavy (long-running)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 8.1 | docs | R6 | `docs/tasks/fl1.report.md` | | Run and record, as section 0 says: the `paused and lengthened` case of `test_the_detail_reads_the_run_log_at_most_twice` alone and under load (`B` 5) | dropped 2026-12-24 | The operator ended the run before this phase; the repeats are made in CI by the landing review, not by paid sessions. |

### Phase 9: Bytes read, lost runner

Goal: the report holds both series of the byte count on the thread whose runner is lost.
Weight: heavy (long-running)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 9.1 | docs | R6 | `docs/tasks/fl1.report.md` | | Run and record, as section 0 says: the `runner lost` case of `test_the_detail_reads_the_run_log_at_most_twice` alone and under load (`B` 5) | dropped 2026-12-24 | The operator ended the run before this phase; the repeats are made in CI by the landing review, not by paid sessions. |

### Phase 10: Instruction count under load, first half, and hook alone

Goal: the report holds the first 25 loaded rounds of the instruction count and the hook test's series alone.
Weight: heavy (long-running)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 10.1 | docs | R6 | `docs/tasks/fl1.report.md` | | Run and record, as section 0 says: rounds 1 to 25 of `test_the_detail_work_grows_no_faster_than_the_run_log` under load (`B` 5); `test_hook_failure_is_safe`, all five cases, and `test_the_hook_criterion_states_a_multiple_and_no_seconds`, from `test_supervision_cost.py`, alone (`B` 10) | dropped 2026-12-24 | The operator ended the run before this phase; the repeats are made in CI by the landing review, not by paid sessions. |

### Phase 11: Instruction count under load, second half, and slowest tests alone

Goal: the report holds 50 loaded rounds of the instruction count and the first 25 rounds of the slowest-tests list alone.
Weight: heavy (long-running)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 11.1 | docs | R6 | `docs/tasks/fl1.report.md` | | Run and record, as section 0 says: rounds 26 to 50 of `test_the_detail_work_grows_no_faster_than_the_run_log` under load (`B` 5); rounds 1 to 25 of `test_pts_ac7_the_twenty_slowest_tests_are_listed_with_their_seconds` alone (`B` 5) | dropped 2026-12-24 | The operator ended the run before this phase; the repeats are made in CI by the landing review, not by paid sessions. |

### Phase 12: Instruction count and slowest tests alone

Goal: the report holds the instruction count's series alone and 50 rounds of the slowest-tests list alone.
Weight: heavy (long-running)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 12.1 | docs | R6 | `docs/tasks/fl1.report.md` | | Run and record, as section 0 says: `test_the_detail_work_grows_no_faster_than_the_run_log` alone (`B` 5); rounds 26 to 50 of `test_pts_ac7_the_twenty_slowest_tests_are_listed_with_their_seconds` alone (`B` 5) | dropped 2026-12-24 | The operator ended the run before this phase; the repeats are made in CI by the landing review, not by paid sessions. |

### Phase 13: Slowest tests under load, first half

Goal: the report holds the first 25 loaded rounds of the slowest-tests list.
Weight: heavy (long-running)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 13.1 | docs | R6 | `docs/tasks/fl1.report.md` | | Run and record, as section 0 says: rounds 1 to 25 of `test_pts_ac7_the_twenty_slowest_tests_are_listed_with_their_seconds` under load (`B` 5) | dropped 2026-12-24 | The operator ended the run before this phase; the repeats are made in CI by the landing review, not by paid sessions. |

### Phase 14: Slowest tests under load, second half

Goal: the report holds 50 loaded rounds of the slowest-tests list, and every series of the repeats table is filled.
Weight: heavy (long-running)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 14.1 | docs | R6 | `docs/tasks/fl1.report.md` | | Run and record, as section 0 says: rounds 26 to 50 of `test_pts_ac7_the_twenty_slowest_tests_are_listed_with_their_seconds` under load (`B` 5). No cell of the repeats table then reads `not run`; say under the table that the spread series ran in two sessions with no change to the test file between them | dropped 2026-12-24 | The operator ended the run before this phase; the repeats are made in CI by the landing review, not by paid sessions. |

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/temperspec-tgraph && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `ruff check plugins/temperspec-tgraph/tests/test_package_suite_runner.py`

The engine's live checks under `plugins/tempergraph/engine/tests/live`, among them `test_self_check.py` which carries a CHK id, are not run because they need a signed-in `claude` and `tempergraph.commands.json` lists them as never run.

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/tempergraph/engine/tests/test_self_check.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 2 | `plugins/tempergraph/engine/tests/test_detail.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 3 | `plugins/temperspec-tgraph/tests/test_package_suite_runner.py` | `cd plugins/temperspec-tgraph && python -m pytest` |
| AC 4 | `plugins/tempergraph/engine/tests/test_stop_now_reaches_sessions.py` | `cd plugins/tempergraph/engine && python -m pytest` |

## 4. Docs to update

- None: the specs were written by discovery, and no document describes how these tests measure.
