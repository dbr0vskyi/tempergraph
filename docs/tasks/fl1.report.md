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
| `now` stop record (`test_stop_now_reaches_sessions.py`) | 2.5 s between taking the request and recording it | failed: no `stop_requested` record within the 2 s window (the clock) | passed |
| `status`, `wait`, detail change nothing (`test_durability.py`) | none | new test, no old form | |
| Hook criterion states no seconds (`conftest.py`) | none | a text test; its old form also read RDD-AC2, no dependency on time or side files | |

Two injections differ from the plan's:

- Hook: with the plan's 1 s sleep the old form passed, since a healthy run takes about 2 s here and K is 5. The 30 s wait stands for waiting for a processor.
- Stop: with the 2.5 s delay placed before the check reads the request, the old form passed by chance (a check already stalled took the request soon after it was written). The new form failed there: the check that took the request had begun before the session's process group was alive, so "began while the group was alive" was false. The row above uses the delay after the take. A check that stalls for seconds before it reads the request can therefore still turn the new form red.

### Repeats: not complete

| Test | Alone | Beside a busy process on every core |
|---|---|---|
| Slowest tests (PTS-AC7) | 50 of 50 (1399 s) | not run |
| `status`, `wait`, detail change nothing | 50 of 50 | 50 of 50 |
| `now` stop record | 50 of 50 | 50 of 50 |
| Preview writes no state | not run | not run |
| Run detail (RDD-AC2, AC23, AC24) | not run | not run |
| Hook failure, cases `session`, `person_turn`, `usage`, `end` | 50 of 50 each | not run |
| Hook failure, case `engine_call`; hook criterion | not run | not run |

"Alone" was not strict: the PTS-AC7 series shared the machine with the other runs of this session (the faults above and the engine repeats) and, for one series of 100 engine tests, with the four busy processes. The other "alone" series ran beside the PTS-AC7 series.

The full set does not fit one session of 3600 s. Quiet durations of one run: preview 17.6 s; detail about 11 s (100 builds), 8 to 15 s (bytes, two cases) and about 25 s (instructions), the last three worked out from runs with the 2 s sleep; PTS-AC7 about 30 s; hook 2.3 to 3.3 s for each of 5 cases; stop 1.4 s; durability 0.4 s. 50 repeats of the three tests of AC 3 alone come to about 80 minutes, and about twice that again under load.

### Search of both test folders

Searched for `monotonic`, `perf_counter`, `duration_s`, `waited`, `hash_tree`, `stat_tree`, `rglob`, and for calls of `within_calibration`.

- Upper bounds on measured seconds: the places of the plan's list were found again. `plugins/temperspec-tgraph/tests` holds none.
- Not in the plan's list: `test_command_turn_queue.py:334` (`16 <= waited_s <= 17`) runs on a fake clock, so it is no limit. `test_command_turn_worker.py:183` (`waited_s < turn_wait_s`) has a bound of 3600 s, which only tells a finished wait from a hung one: kept.
- Folder comparisons: `stat_tree` in the package is the guard of the real folders (`test_package_suite_isolation.py`). The `hash_tree` sites of the engine were not audited one by one again; the plan's classing is relied on.
- The quiet duration of each place in the plan's list (`--durations=0`) was not measured.
