Three tests that fail by chance prove the same thing without depending on the clock or on a database's side files, so that a random red never sends a run back (issues: none filed)

Ready (2026-12-24), small, one run, target 12 USD. TESTS ONLY, unless one of them turns out to show a real defect: then the defect is fixed, spec first, and the report says so. Folders: `plugins/tempergraph/engine/tests`, `plugins/temperspec-tgraph/tests`.

Start note (operator, 2026-12-24). Runs now take a suite's result from the repository's CI. A test that fails by chance there gives a live run a "failed" for a sound change: a whole attempt, hours of waiting. The operator has been rerunning these three by hand at landings. Do not raise a limit until it stops failing and do not mark a test as allowed to fail: find what each one depends on and remove that.

## Measured

- `tests/test_self_check.py::test_a_preview_writes_no_state_and_spends_no_budget` (engine): failed in the CI on 2026-12-24 with `changed: checkpoints/demo.sqlite-shm, checkpoints/demo.sqlite-wal`: the test compares the state folder before and during a preview, and the side files of a database opened by the run itself appear or change in between.
- `tests/test_detail.py::test_read_only_and_fast` (engine): a time measured beside a calibration, under load.
- `tests/test_package_suite_runner.py` (package; in the engine's CI through `tests/test_workflow_packages.py`): assertions on durations, among them `test_pts_ac7_the_twenty_slowest_tests_are_listed_with_their_seconds`.
- Seen again and again over two weeks at landings; each red costs about 20 to 45 minutes of CI at a landing and, since tonight, may cost a live run an attempt.

## Acceptance criteria

1. For each test the report says what it depended on, shown by making it fail on purpose (load, an injected delay, a side file written at the wrong moment), and that the new form passes under the same.
2. What each test proves stays proved: the preview still writes no state (whether a side file that a reader of the database leaves behind counts as state is decided from the specification and said there if it is silent); reading the detail still changes nothing and does not grow with the log beyond a stated amount of WORK, counted and not timed; the suite runner's list still names the slowest tests with their seconds, on durations the test gives it.
3. The three pass 50 times in a row in each of: alone; beside a process that takes every core. The report gives the numbers. (These repeats are made once by the step on these tests alone, not by the suite.)
4. A search of both test folders for the same two dependencies (a limit on measured seconds; a comparison of a folder that holds an open database) lists the other places; those that can fail the same way are changed too, or named with the reason why they cannot.

The fails-on-the-base proof here is criterion 1: the old form fails under the injected cause and the new form does not.

Version and notes: no change note unless a defect is fixed.

Verify: the repository's declared commands for the folders the change touches (`tempergraph.commands.json`).

Must not run beside: a run that edits one of these test files.
