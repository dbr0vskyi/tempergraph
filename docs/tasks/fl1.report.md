# Code report: fl1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | No test through a public entry point exists, because the criterion asks what this report says about one-off failures made on purpose, which are shown under Evidence and were not committed. |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_self_check.py::test_a_preview_writes_no_state_and_spends_no_budget` |
| AC 3 | partly | No test exists, because the task asks that the 50 repeats be made once and not by the suite. The operator ended the run before its repeat phases (4 to 14, now marked dropped in the plan): the series of the repeats table that read `dropped` were not made by the run, and the landing review made them in CI (section `Repeats in CI`). |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_stop_now_reaches_sessions.py::test_rct_ac14_a_now_request_is_recorded_when_taken` |

## Evidence

Measured on 2026-12-24 on the run's machine (Raspberry Pi, 4 cores, Python 3.13.5, pytest 9.2.0), with `-n 0`. All fault code, old-form copies, repeat parameters and load fixtures were temporary and are not committed.

### What each changed test depended on

| Test | Injected cause | Old form | New form, same cause |
|---|---|---|---|
| Preview writes no state (`test_self_check.py`) | `SqliteSaver.put` sleeps 0.5 s | failed: `demo.sqlite-shm` and `demo.sqlite-wal` differ between the two hashes (a save of the run and a reader's side files) | passed |
| Run detail (`test_detail.py`) | 2 s sleep in each build | failed: 12.398 s against a calibration of 0.535 s, 23.2 times, over K 8 (the clock) | the four new cases passed |
| Slowest tests (`test_package_suite_runner.py`) | 0.5 s teardown after every test | failed: all 20 listed lines were `teardown`, no `call` line (real durations) | passed |
| Hook failure (`test_supervision_cost.py`), `end` case | the first failing run pinned to one CPU beside 32 busy processes pinned there (waiting for a processor) | failed: 21.243 s against 2.096 s, 10.1 times, over K 5 | passed |
| `now` stop record (`test_stop_now_reaches_sessions.py`) | once the request is written, the watcher's thread at nice 19 on one CPU beside 16 busy processes (waiting for a processor) | failed: no `stop_requested` record within the 2 s window | passed: 10 of 10 beside 8 busy processes and 10 of 10 beside 16 |
| `status`, `wait`, detail change nothing (`test_durability.py`) | none | new test, no old form | |
| Hook criterion states no seconds (`conftest.py`) | none | a text test; its old form also read RDD-AC2, no dependency on time or side files | |

The hook test and the `now` stop record both depended on waiting for a processor. Old forms are those of the run's base commit.

- Hook, load: the old form passed beside 8 busy processes (5.129 s against 1.911 s) and beside 16 (10.080 s against 2.307 s), and failed beside 32. The new form passed at each of the three.
- Hook, a late product: with a 30 s `threading.Event().wait` in the failing append, the new form failed (31.958 s against 1.380 s, 23.2 times).
- Stop, load: the watcher's thread was pinned at nice 19 to one CPU, beside the busy processes pinned there, as soon as the request was written. The old form failed beside 16; beside 8 it recorded after 2.006 s (failed) in one run and after 1.082 s (passed) in another. The new form passed all 20 runs: it recorded 1.363 to 3.592 s after the request, of which 0.517 to 2.612 s were the watcher's wait for a processor, which leaves at most 0.997 s against the 2.0 s.
- Stop, a late return: with a 3 s sleep on the `stop-watcher` thread only, between `session_stop.request` and the return of `StopWatcher.check`, only the main thread's check had ended when `start` returned, and the new form passed.
- Stop, a late product, one temporary change at a time in `durability/control.py`: the new form failed under each. A 2.5 s sleep ahead of `take_stop` (recorded 3.494 s after the request), a 2.5 s sleep between `take_stop` and `on_take` (3.497 s), and `self._done.wait(self.poll_s * 3)` (waits of 3.0 s). The old form passed under the first sleep (0.752 s).

### Repeats

| Series | Alone | Beside a busy process on every core |
|---|---|---|
| Preview writes no state | 50 of 50, 872.80 s (5 batches of 10) | 50 of 50, 1,044.95 s (10 batches of 5) |
| `now` stop record | dropped | dropped |
| `status`, `wait`, detail change nothing | 50 of 50, 23.69 s | 50 of 50, 26.29 s |
| Hook failure, all five cases | dropped | dropped |
| Hook criterion states no seconds | dropped | dropped |
| Run detail leaves the state root unchanged | 50 of 50, 274.43 s (5 batches of 10) | 50 of 50, 397.01 s (5 batches of 10) |
| Run detail reads the log at most twice, `paused and lengthened` | 50 of 50, 336.49 s (10 batches of 5) | 50 of 50, 304.76 s (10 batches of 5) |
| Run detail reads the log at most twice, `runner lost` | 50 of 50, 511.33 s (10 batches of 5) | 50 of 50, 514.89 s (10 batches of 5) |
| Run detail work grows no faster than the log | 50 of 50, 826.70 s (10 batches of 5) | 25 + 25: rounds 1 to 25 passed, 418.72 s (5 batches of 5); rounds 26 to 50 passed, 298.78 s (5 batches of 5) |
| Slowest tests (PTS-AC7) | 25 + 25: rounds 1 to 25 passed, 697.88 s (5 batches of 5); rounds 26 to 50 passed, 694.88 s (5 batches of 5) | 25 + 25: rounds 1 to 25 passed, 873.65 s (5 batches of 5); rounds 26 to 50 passed, 846.23 s (5 batches of 5) |

The spread series (the loaded series of the work count, and both series of the slowest-tests list) each ran in two sessions, with no change to the test file between them.

The preview's series alone was preceded by one more batch of 10, which passed and whose time was not captured; it is not counted.

In rounds 1 to 25 of the slowest-tests list alone, the batches took 112.40, 110.37, 111.20, 146.43 and 217.48 s. The session ran nothing beside them; the cause of the rise was not looked into.

The series alone of the run detail's work count also took longer (826.70 s) than its loaded series (717.50 s). The session ran nothing beside it; the cause was not looked into.

The loaded series of the `paused and lengthened` byte count was also no slower than its series alone; each of its commands checked at its end that every busy process was still running. The cause was not looked into.

The loaded series of the `runner lost` byte count was also no slower than its series alone; each of its commands checked at its end that every busy process was still running. The cause was not looked into.

### Search of both test folders

Searched both folders for `monotonic`, `perf_counter`, `process_time`, `time.time`, `duration_s`, `waited`, `limit_s`, `deadline`, `timedelta`, `hash_tree`, `stat_tree`, `rglob`, for calls of `within_calibration`, and for assertions that bound the seconds left from below (which bounds the seconds spent from above).

Result: every bounded value found is under a quarter of its bound on the quiet machine, and no comparison outside the tests already changed or named can turn on an open database. No further place is changed.

#### Upper bounds on measured seconds

Quiet figures: `-n 0 --durations=0`, a few files per command. Where the whole test is under a quarter of the bound, the test's duration is given: the bounded value is part of it. Where it is not, the bounded value was measured with a temporary print, since removed (marked "value"). The commands of one group may have run side by side, which only raises a figure. Engine files are under `plugins/tempergraph/engine/tests/`.

All kept. "Hung" means the bound only tells a finished thing from a hung one.

| Place | Bound (s) | Quiet (s) | Why it cannot fail the same way |
|---|---|---|---|
| `test_calibration_case_intake.py:836` | 30 | under 4.9 (slowest test of the file) | hung |
| `test_central_stats_forget.py:143` | 15 | 2.38 (test) | hung |
| `test_checks.py:69` | 30 | under 3.4 (slowest of the file) | hung |
| `test_command_turn_checks.py:108,109,112` | 5 | under 0.5 (test) | over 10 times the quiet time |
| `test_command_turn_declared.py:153` | 5 | 1.08 (value) | over 4 times the quiet time |
| `test_command_turn_holds.py:91` | 5 | under 0.3 (test) | over 16 times |
| `test_command_turn_holds.py:282` | 5 | under 0.1 (value) | the waiter has the turn by the time the holder's process has ended |
| `test_command_turn_overlap.py:113` | 8 or more | 1.12 (value) | over 4 times, and the bound grows with the measured start cost |
| `test_command_turn_runs.py:210` | 120 | under 9.3 (slowest of the file) | hung |
| `test_command_turn_worker.py:287` | 5 | under 0.1 (value) | as `holds.py:282` |
| `test_control.py:70` | 15 | 1.77 (test) | hung |
| `test_detached_cli.py:249` | 30 | under 0.3 (test) | hung |
| `test_detached_cli.py:266` | 60 | 0.37 (test) | hung |
| `test_gate_normalising_step.py:368` | 30 | 2.03 (test) | hung |
| `test_launcher.py:139` | 10 | 1.75 (test) | over 5 times |
| `test_launcher.py:163` | 5 | 0.61 (test) | over 8 times |
| `test_outside_calls.py:182` | 20 | 0.54 (test) | hung |
| `test_repository_versions.py:594` | 10 | 0.82 (test) | over 12 times |
| `test_reservations.py:184` | 5 | 1.00 (test) | 5 times |
| `test_script_cache.py:190` | 5 | 0.001 (value) | a restored script runs nothing |
| `test_stop_now_claude.py:94` | 15 | 0.50 (value) | hung |
| `test_stop_now_cost.py:104` | 30 | under 4.7 (slowest of the file's tests) | hung |
| `test_stop_now_reaches_sessions.py:99-136` | 15 | under 1.5 (tests) | hung |
| `test_workspace.py:340` | 30 | under 0.6 (slowest of the file) | hung |

Places the plan's list lacks, classed by the same rule, all kept:

| Place | Bound (s) | Quiet (s) | Why it cannot fail the same way |
|---|---|---|---|
| `test_schedule_tick.py:104` | 1 | 0.0004 (value) | a held lock returns at once |
| `test_commands_left_to_the_gate.py:90` (`2 < limit_s` of 3 s left) | 1 spent | 0.0002 (value) | over 4,000 times |
| `test_command_turn_scripts.py:155` | 0.25 unexplained | under 0.001 (value) | the command and the wait are subtracted; only the gap between two clock reads is left |
| `plugins/temperspec-tgraph/tests/test_owner_pause.py:309,311` (seconds left of a deadline) | 120 spent | 1.12 and 0.26 (value) | hung |
| `test_command_turn_worker.py:183` (`waited_s < turn_wait_s`) | 3600 | under 4.4 (slowest of the file's tests) | hung |

No limit: `test_command_turn_queue.py:334` and `test_ci_suite_source_asks.py:96,107,127` run on a fake clock; `limit_s <=` in `test_check_time_limit.py` and `test_command_limit_from_recorded_durations.py` bounds a limit the engine gives, not seconds that passed. The package's only upper bound on seconds that passed is the deadline above (the plan's list said it holds none).

#### Folder comparisons

A writer of a state database is open while a run is inside it (the runner closes it in a `finally`, also when the run dies of an exception) and while a test holds a saver of `open_saver`. A comparison can turn on it only when a look is taken in that time. In the engine's tests `open_saver` is called in `test_durability.py`, `test_detail.py` and `test_calibration_case_intake.py:409` (closed at `:417`, in a test that compares no folder); the other looks taken while a run is in flight are those a stand-in or a check takes from inside it, named below.

The list covers the calls of `hash_tree`, `hash_state`, `stat_tree` and of every helper or inline expression that reads a folder by `rglob` or `os.walk` and is compared with a second look, and the listings by `iterdir` that are compared so. A single look (that a folder is empty, that no file holds a word, a copy of a fixture) compares no two moments and is not listed.

| Comparisons (engine tests unless "package") | Writer open | Verdict |
|---|---|---|
| `test_self_check.py:73,81` (`hash_state`) | yes, the run's | changed: the saves are held by a lock |
| `test_durability.py:121,127` (`hash_state`) | yes, a held saver | changed test: side files left out |
| `test_detail.py:413,416` (`hash_state`) | yes, a held saver | changed test: side files left out |
| `test_shared_files.py:83,88` (`hash_tree`, the second look inside the session) | yes, the run's | asks only that each changed file is a shared one; all of `checkpoints/` is |
| `test_shared_files.py:47-63` (a whole run between the looks), `:139-195` | no: the looks are before and after runs, or around a filing or the machine's turn | cannot |
| `test_wait_lock_release.py:66-119`, `test_wait_verb.py:76-323`, `test_wait_runner_frees_lock.py:100-105` | no: a run lock is held or released by the test, the runs have returned | cannot |
| `test_lost_runner.py:130-357`, `test_durability.py:82-85` | no: the run that "died" raised in process and closed its saver; the threads of `:280` are joined first | cannot |
| `test_durability.py:95-98` | no: `drive` closes its saver | cannot |
| every other `hash_tree` call of the engine's tests, among them `home_hash` (`test_schedule_*.py`), `_state` (`test_gate_normalising_views.py:69-171`), the `snapshot()` of `test_change_report.py:191-205` and `test_upgrade.py:77-86`, and `test_workspace.py:385` | no: both looks are around a verb or a call, after any run has returned or before any run | cannot |
| inline `rglob`: `test_cause_analysis.py:47,50` | no: no run, records written by the test | cannot |
| `snap`: `test_cause_analysis.py:516,530` | no: every analysis between the looks is refused before a session | cannot |
| `state_files`: `test_cause_analysis_cli.py:99-172`; `_files`: `test_gate_judgement_files.py:309,318` | no: around analysis verbs and calls, no run in flight | cannot |
| `_tree`, `_snapshot`: `test_gate_judgement_files.py:112-186` | no: the run folder and the judge's reading copy, which hold no database | cannot |
| `tree`, `all_paths`: `test_calibration_case_intake.py:190-635,1042-1046` | no: package and state root around intake calls, no run in flight | cannot |
| `hashes`: `test_command_turn_status.py:138-189`; `_tree`: `test_command_turn_holds.py:207-209` | no: a lock or a sleeping process is held, no run | cannot |
| `store_snapshot`: `test_aggregate_verb.py:261-279` | no: the aggregate store | cannot |
| `tree_hash` (`test_label_proposals.py`), `_snapshot` (`test_package_rewrite_load.py:50-53`, `test_scaffold.py:262-265`, `test_outside_layout.py:76-89`), `_evals` (`test_analysis_case_isolation.py`), `evals_bytes` (`test_proposal_case_isolation.py`), `snapshot` (`test_proposer_evals_restore.py`, `test_base_run_environment.py:117-124`) | no: package, evals, repository and work folders, which hold no database | cannot |
| `iterdir`: `test_command_run_overlay.py:466-469,600-611`, `test_analysis_case_isolation.py:211,218` | no database in the folders (base checkouts, repository, package) | cannot |
| `real_folders_snapshot` on folders a test made: `test_live_threads.py:157-163`, `test_suite_isolation.py:94-572` (except `:94-98`) | no: no run is in flight | cannot |
| real-folder guards: `conftest.py` `compare_real_folders` (the session hooks and `test_suite_isolation.py:94-98`), package `test_package_suite_isolation.py:160-177` | possibly, a live run beside the suite | while its run lock is held the shared files, databases among them, are excused |
| package `test_package_suite_isolation.py:189-220` | no: folders the test made | cannot |
| package `test_delivery_runs.py:222-231` | no: the run is refused before it starts | cannot |
| package `test_reading_first_attempt_count.py:94-98` | no: the thread's runs have returned | cannot |
| package `_digest`: `test_regeneration_declaration.py:145-160`, `test_file_spec_index.py:140-142` | no: repository files | cannot |

The example packages' tests (`release-notes-tgraph`, `doc-refresh-tgraph`) read no folder in these ways.

## Verification

What the phases' own runs showed. No phase ran a verification command of the plan in full; those are run by the final preview and the gate.

- `cd plugins/tempergraph/engine && python -m pytest`: the phases ran only the changed test files, which passed: `test_self_check.py` with `test_durability.py` (16 tests), `test_stop_now_reaches_sessions.py`, `test_detail.py` and `test_supervision_cost.py` together (74 tests), and `test_detail.py` again after the repeats (27 tests).
- `cd plugins/temperspec-tgraph && python -m pytest`: the phases ran only `tests/test_package_suite_runner.py`, which passed (8 tests).
- `cd plugins/tempergraph/engine && ruff check src tests`: the phases ran `ruff check` on single changed test files, which passed; on `plugins/temperspec-tgraph/tests/test_package_suite_runner.py`, which this command does not cover, it passed too.

The code step changed no source file, so no spec outside the plan's front matter was read for a behaviour the change could make false.

## Deviations

- Row 4.1: the plan's list of upper bounds lacked `test_schedule_tick.py:104`, `test_commands_left_to_the_gate.py:90`, `test_command_turn_scripts.py:155`, `test_command_turn_worker.py:183` and the package's `test_owner_pause.py:309,311`. All are classed and kept, so section 0's statement that the package's tests hold no such limit is wrong. Some timing commands may have run side by side, which only raises a figure. The verdicts rest on searches and on reading the doubtful tests, not on opening every listed test.
- Row 5.1: the loaded `now` stop series ran twice, the second time with an added assert that the busy processes were still alive; the later load fixtures carry it too.
- Row 6.1: one extra batch of 10 of the preview's series alone passed untimed and is not counted.
- Rows 7.1 to 9.1: loaded runs added `-rP -s` or an assert at the end to show that the busy processes were still running, and notes were added under the repeats table where a loaded series was no slower than the series alone.
- Row 10.1: the imported criterion test takes no `_round` argument, so it was repeated through a temporary wrapper in `test_supervision_cost.py`, since removed.
- Evidence: the phases recorded that the injected causes of the hook test and of the `now` stop test differ from the plan's; the causes used are stated there.
- Rows 4.1 to 14.1 of the plan are marked dropped, not done: the operator ended the run before them, for the reason that the repeats are made in CI by the landing review. The search and the series of the table above that hold numbers were measured by the run before it ended; a series that reads `dropped` was not. The code gate did not pass on the final form of the tests.

## Repeats in CI

Made by the landing review on `ubuntu-latest` (4 cores), Python 3.12, installed as the `suite` job of `ci.yml` is, from a temporary branch that is deleted: each changed test 50 rounds in a loop, one pytest process per round, alone and beside one busy process per core (`nproc`). These stand for the repeats of the dropped phases 4 to 14. Run 51592423722, head of `land/fl1` at the time `4211d63b3` plus the one temporary workflow commit.

| Test | New form, alone | New form, loaded | Old form (trunk), alone | Old form, loaded |
|---|---|---|---|---|
| Preview writes no state | 0 of 50 failed | 0 of 50 | 1 of 50 (`demo.sqlite-shm`, `demo.sqlite-wal` differ) | 0 of 50 |
| Reads change only side files (new test) | 0 of 50 | 0 of 50 | no old form | no old form |
| `now` stop record | 0 of 50 | 0 of 50 | 0 of 50 | 0 of 50 |
| Detail leaves state unchanged (new) / `test_read_only_and_fast` (old) | 0 of 50 | 0 of 50 | 0 of 50 | 0 of 50 |
| Detail reads the log at most twice, both cases | 0 of 50 each | 0 of 50 each | no old form | no old form |
| Detail work grows no faster than the log | 0 of 50 | 0 of 50 | no old form | no old form |
| Hook failure, five cases | 0 of 50 each | 0 of 50 each | 0 of 50 each | 0 of 50 each |
| Hook helper tests and the criterion text test | 0 of 50 each | 0 of 50 each | not in the old form | not in the old form |
| Slowest tests (PTS-AC7) | 0 of 50 | 0 of 50 | 0 of 50 | 0 of 50 |

On the CI machine the old forms failed once in 400 rounds of the five old tests (the preview, alone); the busy processes did not make any old form fail there. The new forms failed in none of 50 rounds of any of their tests, alone or loaded.

## Deliberate faults, new form against old (landing review)

One small fault at a time in a scratch copy of the source, never committed; each test file run alone with `-n 0`.

| Fault | Old form | New form |
|---|---|---|
| The preview writes a file into the state root | fails | fails |
| The preview writes a row into the checkpoint database | fails | fails |
| The detail writes a file into the state root | fails | fails (and the durability test fails) |
| The detail reads the run log 5 times | passes | fails (bytes read over 2n) |
| The detail does work that grows with the square of the log | passes | fails (instruction count over 2x) |
| The detail waits 2 s in every build | fails (34 times the calibration) | passes: not caught, see below |
| The `now` stop is recorded 2.5 s late | fails | fails |
| The stop watcher polls three times as slowly | fails | fails (wait of 3.0 s) |
| The suite lists 10 slowest tests | fails | fails |
| The suite lists none | fails | fails |
| A failing hook blocks 30 s on an event, or 3 s | not run on the old form | fails (58 times and 6.0 times the calibration, over K 5) |

A detail build that waits a constant time, or does work that grows only as fast as the log, is no longer caught: RDD-AC2 and RDD-B33 state read-only and growth, and the task asked for work counted and not timed. This is a narrower guard than the old multiple of a parse time.
