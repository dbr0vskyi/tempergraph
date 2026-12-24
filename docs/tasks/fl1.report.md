# Code report: fl1

## Evidence

Measured on 2026-12-24 on the run's machine (Raspberry Pi, 4 cores, Python 3.13.5, pytest 9.2.0), with `-n 0`. All fault code, old-form copies, repeat parameters and load fixtures were temporary and are not committed.

### What each changed test depended on

| Test | Injected cause | Old form | New form, same cause |
|---|---|---|---|
| Preview writes no state (`test_self_check.py`) | `SqliteSaver.put` sleeps 0.5 s | failed: `demo.sqlite-shm` and `demo.sqlite-wal` differ between the two hashes (a save of the run and a reader's side files) | passed |
| Run detail (`test_detail.py`) | 2 s sleep in each build | failed: 12.398 s against a calibration of 0.535 s, 23.2 times, over K 8 (the clock) | the four new cases passed |
| Slowest tests (`test_package_suite_runner.py`) | 0.5 s teardown after every test | failed: all 20 listed lines were `teardown`, no `call` line (real durations) | passed |
| Hook failure (`test_supervision_cost.py`), `end` case | 30 s wait in the failing run only, not through `time.sleep` | failed: 31.994 s against 2.095 s, 15.3 times, over K 5 (the clock) | passed |
| `now` stop record (`test_stop_now_reaches_sessions.py`) | 2.5 s delay in the watcher's check, after the request is taken and before it is recorded | failed: no `stop_requested` record within the 2 s window (the clock) | passed |
| `now` stop record, same test | 2.5 s delay in the watcher's check, before the request is taken | passed by chance (a check already stalled took the request soon after it was written) | **failed**: "found the session's process group alive" was false (a race in the test's wrapper, see below) |
| `status`, `wait`, detail change nothing (`test_durability.py`) | none | new test, no old form | |
| Hook criterion states no seconds (`conftest.py`) | none | a text test; its old form also read RDD-AC2, no dependency on time or side files | |

Two injections differ from the plan's:

- Hook: with the plan's 1 s sleep the old form passed, since a healthy run takes about 2 s here and K is 5. The 30 s wait stands for waiting for a processor.
- Stop, the delay after the take: the new form passed. Delay before the take: the new form failed, so a check that stalls before it reads the request can still turn it red. A temporary print showed why. The run's main thread also calls `StopWatcher.check` at a boundary (`run/runner.py:342`), and the test's wrapper swaps `watcher.on_take` for the length of each check. When a watcher check begins during a main-thread check and ends after it, the main thread restores the real `on_take` first, so the watcher records the request without the wrapper sampling the group. The product recorded the request; the fault is in the test.

### Repeats

| Series | Alone | Beside a busy process on every core |
|---|---|---|
| Preview writes no state | not run | not run |
| `now` stop record | not run | not run |
| `status`, `wait`, detail change nothing | not run | not run |
| Hook failure, all five cases | not run | not run |
| Hook criterion states no seconds | not run | not run |
| Run detail leaves the state root unchanged | not run | not run |
| Run detail reads the log at most twice, `paused and lengthened` | not run | not run |
| Run detail reads the log at most twice, `runner lost` | not run | not run |
| Run detail work grows no faster than the log | not run | not run |
| Slowest tests (PTS-AC7) | not run | not run |

### Search of both test folders

Searched for `monotonic`, `perf_counter`, `duration_s`, `waited`, `hash_tree`, `stat_tree`, `rglob`, and for calls of `within_calibration`.

- Upper bounds on measured seconds: the places of the plan's list were found again. `plugins/temperspec-tgraph/tests` holds none.
- Not in the plan's list: `test_command_turn_queue.py:334` (`16 <= waited_s <= 17`) runs on a fake clock, so it is no limit. `test_command_turn_worker.py:183` (`waited_s < turn_wait_s`) has a bound of 3600 s, which only tells a finished wait from a hung one: kept.
- Folder comparisons: `stat_tree` in the package is the guard of the real folders (`test_package_suite_isolation.py`). The `hash_tree` sites of the engine were not audited one by one again; the plan's classing is relied on.
- The quiet duration of each place in the plan's list (`--durations=0`) was not measured.
