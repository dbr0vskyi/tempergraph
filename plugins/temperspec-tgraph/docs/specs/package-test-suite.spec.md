# Package test suite

## Purpose

The package's own tests, started with `python -m pytest` in the package's folder (the folder that holds its `pytest.ini`), are what every change to the package must pass and what a gate runs again after each change, so the suite's wall time is paid by every run that edits the package. By default the suite spreads its tests over worker processes, at most four, and lists its slowest tests in its output; it runs in one process when asked, when the parallel runner is missing or when a start replaces the package's default options; it keeps each test to folders of its own, so that workers share no file; and a process that a test starts is no worker of the run that holds the test. The parallel runner is `pytest-xdist`: it is present when it is installed and not blocked with `-p no:xdist`, and missing otherwise. A worker prefix is the `[gw0]`, `[gw1]`, … that a verbose run on workers puts before a test line. The package's default options are the pytest options its configuration adds to every start, which `-o addopts=` replaces with none. Cache folders are `__pycache__`, `.pytest_cache`, `.mypy_cache` and `.ruff_cache`; the real home folder is the engine's `~/.tempergraph/`, and the real state root is the `.tempergraph/` folder of the repository the suite runs in. The package's developers and every gate that runs its tests depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `../../../tempergraph/docs/specs/test-suite.spec.md`: the home folder the engine gives each test (TST-B7), and the paths of a running thread and the shared files that a comparison of the real folders does not fail (TST-B19)
- Outside: pytest, whose `-n`, `-p` and `-o` options, summary line and slowest-tests list the suite uses
- Outside: `pytest-xdist`, the parallel runner, which is installed apart from pytest

## Does not own

- The engine's own suite, its workers and its cases that run each test file of the package in a process of its own: `../../../tempergraph/docs/specs/test-suite.spec.md`
- Which commands a run may list as verification commands: `repository-commands.spec.md`
- How a gate reads a failed test file from a command's exit code and output: `repository-commands.spec.md`
- How a gate reuses the stored run of a command: `verification-commands.spec.md`

## Behaviours

### PTS-B1 Parallel by default

WHEN `python -m pytest` starts in the package's folder with the package's default options, the parallel runner present and no worker option THE suite SHALL spread its tests over one worker process per processor the machine offers, at most four.

- GIVEN a machine with eight processors WHEN the command starts THEN four workers run the tests and the summary counts every test once
- GIVEN a machine with two processors WHEN the command starts THEN two workers run the tests

### PTS-B2 One process on request

WHEN `python -m pytest -n 0` starts in the package's folder THE suite SHALL run every test in the one process that pytest started.

- GIVEN `python -m pytest -n 0 -v` WHEN the suite runs THEN no test line carries a worker prefix and the summary counts the same tests as the default run

### PTS-B3 One process when the parallel runner is missing

WHEN `python -m pytest` starts in the package's folder with the parallel runner missing THE suite SHALL run every test in one process, with a line in its output that names `pytest-xdist`.

- GIVEN `python -m pytest -p no:xdist` WHEN the suite runs THEN no option is unknown, the tests run in one process and the output names `pytest-xdist`
- GIVEN the parallel runner present WHEN `python -m pytest` starts THEN no line of the output says that the runner is missing

### PTS-B4 One process when the default options are replaced

WHEN pytest starts on the package's tests with the package's default options replaced by none (`-o addopts=`) THE suite SHALL run every test in the one process that pytest started.

- GIVEN `python -m pytest -o addopts= -v` on one test file of the package, started in the package's folder WHEN it runs THEN no test line carries a worker prefix and no worker starts

### PTS-B5 The same tests pass and skip however they are spread

WHEN the suite runs on workers THE suite SHALL pass and skip the same tests as a run in one process.

- GIVEN a tree on which `-n 0` passes WHEN the default run starts THEN it passes and skips the same tests
- GIVEN any one test file of the package WHEN it runs alone THEN every test of it passes

### PTS-B6 A failed test is reported on workers as in one process

WHEN a test fails in a run of the suite on workers THE suite SHALL report the failure as a run in one process does: a summary line that ends the output and counts the failed tests as `N failed`, and exit code 1.

- GIVEN one failing test and four passing tests WHEN the suite runs on workers THEN the last line of the output holds `1 failed` and `4 passed` and the exit code is 1
- GIVEN five passing tests WHEN the suite runs on workers THEN no line of the output counts failed tests and the exit code is 0

### PTS-B7 The slowest tests are listed

WHEN a run of the suite started with the package's default options ends THE suite SHALL list in its output the 20 slowest tests it ran, each with its seconds.

- GIVEN a run on workers of 25 tests of different durations WHEN it ends THEN the output lists 20 tests, each with its seconds
- GIVEN the same run with `-n 0` WHEN it ends THEN the output lists 20 tests, each with its seconds

### PTS-B8 A process a test starts is no worker

WHEN a test of the package starts pytest as a child process THE suite SHALL keep the worker name and the worker count of the run that holds the test out of the child's environment, so that the child is not a worker of that run and runs on the workers its own start gives it.

- GIVEN a test on a worker that starts `python -m pytest -n 0` on a scratch test file that prints the names of the environment variables that begin `PYTEST_XDIST` WHEN the child ends THEN it printed none
- GIVEN a test on a worker that starts `python -m pytest -v` under the package's own pytest configuration on a scratch folder of test files, on a machine with two or more processors WHEN the child ends THEN its test lines carry at least two distinct worker prefixes

### PTS-B9 Each test keeps to its own folders

WHEN a test of the package runs on any worker THE suite SHALL give it a temporary folder and an engine home folder ([TST-B7](../../../tempergraph/docs/specs/test-suite.spec.md)) that no other test shares.

- GIVEN two tests running at the same time on two workers WHEN each reads its temporary folder and the engine's home folder THEN the two temporary folders differ and the two home folders differ
- GIVEN two tests running at the same time on two workers, each starting a run in a repository inside its own temporary folder WHEN both finish THEN each finds only its own run record

### PTS-B10 A full run leaves the real folders as they were

WHEN the suite runs in full THE suite SHALL change no file of the repository outside cache folders, of the real home folder or of the real state root, apart from the paths of a thread running beside it and the files every run shares ([TST-B19](../../../tempergraph/docs/specs/test-suite.spec.md)).

- GIVEN a full run with no run lock held at either moment WHEN it ends THEN no file of the repository outside cache folders, of the real home folder or of the real state root differs from before the run
- GIVEN a sample of test files of which one writes a file into the repository outside cache folders WHEN the sample runs on workers THEN the comparison of the folders fails and names that file
- GIVEN a run beside a running thread WHEN only paths of that thread's run and files every run shares changed in the real home folder or the real state root THEN the comparison passes

## Acceptance criteria

- PTS-AC1 (PTS-B1): Under the package's own pytest configuration, `python -m pytest -v` with no worker option, run over a folder of at least eight test files, prints test lines from at least two distinct workers on a machine with two or more processors, and from no more than four
- PTS-AC2 (PTS-B2): The same run with `-n 0` prints no worker prefix on any test line and counts the same tests as the default run
- PTS-AC3 (PTS-B3): The same run with `-p no:xdist` is not stopped by an option error, runs every test in one process and prints a line that names `pytest-xdist`, and the same run with the parallel runner present prints no line that says it is missing
- PTS-AC4 (PTS-B4): One test file of the package, started in the package's folder with `python -m pytest -o addopts= -v`, prints no worker prefix and starts no worker
- PTS-AC5 (PTS-B5): A sample of at least three test files of the package gives the same counts of passed, skipped and failed tests on workers as in one process
- PTS-AC6 (PTS-B6): A run on workers of a folder holding one failing test and four passing tests ends with a line that holds `1 failed` and `4 passed` and exits with code 1, and a run of five passing tests prints no count of failed tests and exits with code 0
- PTS-AC7 (PTS-B7): A run of 25 tests of different durations under the package's own pytest configuration prints a list of 20 tests, each with its seconds, on workers and with `-n 0`
- PTS-AC8 (PTS-B8): A pytest child that a test on a worker starts finds no environment variable whose name begins `PYTEST_XDIST`, and a child run under the package's own pytest configuration shows at least two distinct worker prefixes on a machine with two or more processors
- PTS-AC9 (PTS-B9): Two tests running at the same time on two workers get different temporary folders and different engine home folders, and each finds only the run record of the run it started
- PTS-AC10 (PTS-B10): After a sample of at least three test files of the package ran on workers with no run lock held at either moment, no file that git tracks or does not ignore outside cache folders, and no file of the real home folder or of the real state root, differs from before the run; when a test of the sample writes a file into the repository outside cache folders, the comparison fails and names the file
