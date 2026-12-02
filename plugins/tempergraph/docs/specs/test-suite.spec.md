# Engine test suite

## Purpose

The engine's own tests, started with `python -m pytest` in the engine folder, are what every change to the engine must pass and what a gate runs again after each change, so the suite's wall time is paid by every run that edits the engine. By default the suite spreads its tests over a few worker processes, at most four; it runs in one process when asked or when the parallel runner is missing; it runs the own tests of each workflow package one test file to a case, so that workers share them; on request it runs one of several shares of its tests, so that several machines run the suite side by side; it keeps each test to its own folders so that workers share no file; it hides the sign-in of whoever started it from every test; and the engine's `dev` extra installs the runner. Developers and every workflow that changes the engine depend on it. Where the engine is installed, the tests of any package that imports the engine, and the code that runs outside the tests, start with a home folder of their own and the self-improvement loop off, wherever pytest starts; `-p no:tempergraph.pytest_plugin` switches that off. A suite result a gate already holds for the same tree is reused, not run again ([CHK-B13](check-contract-and-command-runs.spec.md)); a test session fails if any test leaves state in the real state root, apart from what the threads running beside it write there ([WSP-AC2](workspace-and-concurrency.spec.md)).

## Depends on

- `durability-and-resume.spec.md`: how a run lock is probed without being created (DUR-B4)
- `local-observability-store.spec.md`: the files every run shares in the state root and the home folder (LOS-B19, LOS-B20)
- `self-improvement.spec.md`: detached and best effort (SIL-B1)
- `workflow-package.spec.md`: the `tests` folder of a package (PKG-B11)
- `workspace-and-concurrency.spec.md`: the run lock a running thread holds (WSP-B9)
- Outside: pytest, whose `norecursedirs` setting says which sub-folders it skips when it collects a folder

## Does not own

- The files every run shares, and the layout of the state root and the home folder: `local-observability-store.spec.md`
- The run lock, and how an observer reads it: `durability-and-resume.spec.md`

## Behaviours

### TST-B1 Parallel by default

WHEN a developer runs `python -m pytest` in the engine folder with no worker option THE suite SHALL spread its tests over one worker process per processor the machine offers, at most four.

- GIVEN a machine with eight processors WHEN the command runs THEN four workers run the tests and the summary counts every test once
- GIVEN a machine with two processors WHEN the command runs THEN two workers run the tests

### TST-B2 One process on request

WHEN a developer runs the command with `-n 0` THE suite SHALL run every test in the one process that pytest started.

- GIVEN `python -m pytest -n 0 -v` WHEN the suite runs THEN no test line carries a worker prefix and the summary counts the same tests as the default run

### TST-B3 One process when the runner is missing

WHEN `pytest-xdist` is not installed THE suite SHALL run every test in one process, with a line in its output that names the missing runner and the `dev` extra that installs it.

- GIVEN an environment without `pytest-xdist` WHEN `python -m pytest` runs THEN no test is stopped by an unknown option, the tests run in one process, and the output names `pytest-xdist` and the `dev` extra

### TST-B4 The same result however the tests are spread

WHEN the suite runs on workers THE suite SHALL pass and skip the same tests as a run in one process.

- GIVEN a tree on which `-n 0` passes WHEN the default run starts THEN it passes and skips the same live tests
- GIVEN any one test file WHEN it runs alone THEN every test of it passes

### TST-B5 Each test keeps to its own folders

WHEN a test runs on any worker THE suite SHALL give it a temporary folder, a home folder and a state root that no other test shares.

- GIVEN two tests running at the same time on two workers, each starting a run in its own state root WHEN both finish THEN each finds only its own run record
- GIVEN a full run with no run lock held at either moment WHEN it ends THEN no file of the repository outside cache folders, of the real home folder or of the real state root differs from before the run
- GIVEN a full run beside a running thread WHEN a file of the repository outside cache folders differs from before the run THEN the run fails and names the file

### TST-B6 The runner comes with the dev extra

WHEN a developer installs the engine with its `dev` extra THE install SHALL provide `pytest-xdist` beside pytest.

- GIVEN `python -m pip install -e '.[dev]'` in the engine folder WHEN it ends THEN `python -m pytest` starts its workers with no further install

### TST-B7 A home folder of its own wherever a test starts

WHEN pytest runs a test that imports the engine, in an environment where the engine is installed, from whatever folder pytest was started in, THE engine SHALL start the test with a home folder that no other test uses and that is not the real home folder, with nothing written in the test's own package.

- GIVEN an environment where the engine is installed and a package folder holding one test that reads the engine's home folder, and no conftest WHEN `python -m pytest` starts in that folder THEN the test reads a temporary folder, not `~/.tempergraph/`
- GIVEN two tests of that folder WHEN each reads its home folder THEN the two folders differ
- GIVEN the same test WHEN `python -m pytest` starts in another folder and names the test's path THEN it reads a temporary folder there too

### TST-B8 The self-improvement loop is off wherever a test starts

WHEN pytest runs a test that imports the engine, in an environment where the engine is installed, from whatever folder pytest was started in, THE engine SHALL start the test with the self-improvement loop off ([SIL-B1](self-improvement.spec.md)), with nothing written in the test's own package.

- GIVEN an environment where the engine is installed and a package folder holding one test that imports the engine, and no conftest WHEN `python -m pytest` starts in that folder THEN the test finds `TEMPERGRAPH_LOOP` set to `off`
- GIVEN a test that sets `TEMPERGRAPH_LOOP` to `inline` itself WHEN a run ends in it THEN the loop runs in the test's process ([SIL-B1](self-improvement.spec.md))

### TST-B9 A home folder of its own for code outside the tests

WHEN pytest runs code that imports the engine outside any test (module code at import time, a fixture of session, module or class scope), in an environment where the engine is installed, from whatever folder pytest was started in, THE engine SHALL start that code with a home folder that no other pytest run and no test uses and that is not the real home folder, with nothing written in the package.

- GIVEN a package folder holding a test module that reads the engine's home folder at import time, and no conftest WHEN `python -m pytest` starts in that folder THEN it reads a temporary folder, not `~/.tempergraph/`
- GIVEN a session-scoped fixture that reads the engine's home folder WHEN the tests start THEN it has read a temporary folder, not `~/.tempergraph/`
- GIVEN code at import time that reads the engine's home folder and a test that reads its own WHEN pytest ends THEN the two folders differ

### TST-B10 The self-improvement loop is off for code outside the tests

WHEN pytest runs code that imports the engine outside any test (module code at import time, a fixture of session, module or class scope), in an environment where the engine is installed, from whatever folder pytest was started in, THE engine SHALL start that code with the self-improvement loop off ([SIL-B1](self-improvement.spec.md)), with nothing written in the package.

- GIVEN a package folder holding a test module that reads `TEMPERGRAPH_LOOP` at import time, and no conftest WHEN `python -m pytest` starts in that folder THEN it finds `off`
- GIVEN a session-scoped fixture that reads `TEMPERGRAPH_LOOP` WHEN the tests start THEN it has found `off`

### TST-B11 The isolation is switched off by blocking its plugin

WHEN pytest is started with `-p no:tempergraph.pytest_plugin` THE engine SHALL apply none of the isolation of TST-B7, TST-B8, TST-B9 and TST-B10.

- GIVEN an environment where the engine is installed and a package folder holding one test that reads the engine's home folder, and no conftest, with `TEMPERGRAPH_HOME` unset WHEN `python -m pytest -p no:tempergraph.pytest_plugin` starts in that folder THEN the test reads `~/.tempergraph/`
- GIVEN the same folder with `TEMPERGRAPH_LOOP` unset WHEN the same command runs THEN the test finds `TEMPERGRAPH_LOOP` unset
- GIVEN the same environment and folder WHEN `python -m pytest` starts with no option THEN the test reads a temporary folder

### TST-B12 The suite tests the checkout it runs from

WHEN a developer runs the suite in the engine folder of a checkout THE suite SHALL test the engine code of that checkout, in one process and on workers, whatever other copy of the engine the environment has installed.

- GIVEN an environment where another copy of the engine is installed WHEN `python -m pytest -n 0` runs in the engine folder of this checkout THEN every test imports the engine from this checkout
- GIVEN the same environment WHEN `python -m pytest` runs on workers THEN every test imports the engine from this checkout

### TST-B13 The caller's sign-in is out of sight

WHEN a test of the suite runs THE suite SHALL give it a user home folder that is a temporary folder and an environment with no credential variable of the caller and no variable that moves the sign-in folder, so that a test that needs a sign-in creates it. THE suite SHALL also unset the caller's engine variables that change what a run does (the state root, the declared caller and its application, the supervisor token, the session key, the autonomy level `TEMPERGRAPH_AUTONOMY`, the schedule token and the flusher mode), so that a test that needs one sets it. A `live` test keeps the caller's home folder and credentials: it runs the signed-in `claude`. Because the temporary home also hides the caller's global git configuration, the suite gives every test its own: an identity, `main` as the first branch, no commit signing and no automatic maintenance, so that git changes nothing in a repository in the background while a test compares it before and after a command.

- GIVEN a caller whose home folder holds a cached sign-in file of an executor WHEN a test asks the credential check which kinds that executor holds THEN it finds none
- GIVEN a caller whose environment sets `CLAUDE_CODE_OAUTH_TOKEN`, an API key name or `CLAUDE_CONFIG_DIR` WHEN a test reads its environment THEN none of the names is set
- GIVEN a test that writes a sign-in file under its own home folder WHEN it asks the credential check THEN the check finds that sign-in
- GIVEN a test that commits to a scratch repository and then compares its files before and after a refused command WHEN the caller's own git configuration switches automatic maintenance off or leaves it on THEN git writes nothing in the repository after the commit returns

### TST-B14 One case for each test file of a package

WHEN the suite is collected THE suite SHALL hold one case for each test file (`test_*.py` or `*_test.py`) of the `tests` folder of each workflow package ([PKG-B11](workflow-package.spec.md)), at any depth except under a sub-folder that pytest skips (by its `norecursedirs` setting: the package's own, or pytest's default list when the package sets none), found from the folder at that moment and named `package/file` for the package and the file's path in the folder.

- GIVEN a package whose `tests` folder holds three test files WHEN the suite is collected THEN it holds three cases of that package, one for each file
- GIVEN a fourth test file added to that folder WHEN the suite is collected THEN it holds four cases of that package, the new one named for the new file
- GIVEN a package that sets no `norecursedirs`, a test file under a sub-folder named `build` and one under a sub-folder named `unit` WHEN the suite is collected THEN the file under `unit` has a case and the file under `build` has none

### TST-B15 A case runs one file in a process of its own

WHEN a case of a package's own tests runs THE suite SHALL run its one file, and no other file, in a process of its own that has the engine's source and the package's `workflow` folder on its Python path and takes the package's own pytest configuration and none of the engine's.

- GIVEN a package with three test files WHEN the case of one file runs THEN only the tests of that file run
- GIVEN a test that imports the engine and a module of the package's `workflow` folder WHEN its case runs THEN both imports resolve
- GIVEN a package test marked with a name for which the engine registers no marker WHEN its case runs THEN no marker error stops it

### TST-B16 A failing file fails its case alone

WHEN a test of a package's test file fails THE suite SHALL fail the case of that file and no other case of the package, with the output of that file's run in the failure message.

- GIVEN a package with three test files, one of which holds a failing test WHEN the cases run THEN one case fails with that file's output in its message and the other two pass

### TST-B17 The cases hold the tests of the whole folder

WHEN the cases of a package run THE suite SHALL run in them the same tests that one run of the package's whole `tests` folder runs, each with the package's `conftest.py` and the helper modules of the folder loaded as that run loads them.

- GIVEN a package whose `conftest.py` sets a fixture that one of its tests needs WHEN the case of that test's file runs THEN the test passes
- GIVEN a package of the repository WHEN all its cases are collected THEN they name the same tests as one collection of its whole `tests` folder

### TST-B18 A running thread's paths

WHEN the suite compares the real state root and the real home folder before and after a run THE suite SHALL count a changed path as a running thread's exactly when it lies in the run folder of a thread whose run lock is held at either moment, or is one of that thread's lock files (the lock and the record beside it that names the process holding it), deciding from the locks alone, each probed as `status` probes it ([DUR-B4](durability-and-resume.spec.md)). A thread of the state root that a ticket of the improvement loop in the home folder names at either moment, waiting or claimed, counts as a thread whose run lock is held: the loop's child writes its review into the run folder after the run has ended.

- GIVEN a thread whose lock is held at the start and free at the end WHEN a file of its run folder changed THEN the path is a running thread's
- GIVEN a thread whose lock is held at neither moment WHEN a file of its run folder changed THEN the path is not a running thread's
- GIVEN a thread whose lock is free and that a claimed ticket of the improvement loop names at the start WHEN the loop's log in its run folder changed THEN the path is a running thread's
- GIVEN the suite run by the check of a gate, whose thread's engine holds its run lock while the check runs ([WSP-B9](workspace-and-concurrency.spec.md)) WHEN files of that thread change THEN they are a running thread's

### TST-B19 Beside a running thread only its paths and the shared files are excused

WHEN a run lock is held at either moment of the comparison THE suite SHALL fail the comparison, naming the path, for each changed path of the real state root or the real home folder that is neither a running thread's (TST-B18) nor a shared file ([LOS-B19](local-observability-store.spec.md), [LOS-B20](local-observability-store.spec.md)).

- GIVEN a held lock and a file written into the run folder of a thread whose lock is not held WHEN the run ends THEN the comparison fails and names the file
- GIVEN a held lock and a new file at the top level of the state root WHEN the run ends THEN the comparison fails and names the file
- GIVEN a held lock and rows the running thread appended to the ledger WHEN the run ends THEN the comparison passes

### TST-B20 A shared file that is excused is still read

WHEN a line that an excused shared file did not hold before the run contains the path of the suite's temporary base folder (the folder that holds the temporary folder of every test of the run, as the suite names it or as the file system resolves it) THE suite SHALL fail the comparison, naming the file.

- GIVEN a held lock and a row added to the machine index whose path lies under the temporary base folder WHEN the run ends THEN the comparison fails and names the machine index
- GIVEN a held lock and rows that other running threads added to the machine index and the ledger, naming other folders WHEN the run ends THEN the comparison passes

### TST-B21 One share of the suite on request

WHEN a developer runs the command with `--shard K/N`, where 1 ≤ K ≤ N, THE suite SHALL run only the K-th of N shares of the collected tests, the N shares together holding every test exactly once, on workers or in one process alike; any other value SHALL stop the run with a usage error that names the option.

- GIVEN twelve tests WHEN `--shard 1/3`, `--shard 2/3` and `--shard 3/3` run THEN each runs four of them and the three runs together run each test once
- GIVEN `--shard 4/3` WHEN the command starts THEN it stops with a usage error that names `--shard` and runs no test

## Acceptance criteria

- TST-AC1 (TST-B1): `python -m pytest -v` with no worker option prints test lines from as many workers (`gw0`, `gw1`, …) as the machine has processors, and from no more than four
- TST-AC2 (TST-B2): `python -m pytest -n 0 -v` prints no worker prefix on any test line and counts the same tests as the default run
- TST-AC3 (TST-B3): `python -m pytest -p no:xdist --collect-only -q` is not stopped by an option error, and its output names `pytest-xdist` and the `dev` extra
- TST-AC4 (TST-B4): The full suite passes, with the same skipped tests, in one process and on workers
- TST-AC5 (TST-B4): Each test file passes when it runs alone. The test that proves it runs the suite again file by file, so it runs only with `TEMPERGRAPH_SUITE_AUDIT=1` and is skipped otherwise, as `live` tests are
- TST-AC6 (TST-B5): Two tests running at the same time on two workers get different temporary folders, home folders and state roots
- TST-AC7 (TST-B5): After a full run with no run lock held at either moment, no file of the repository outside cache folders, of the real home folder or of the real state root differs from before the run
- TST-AC8 (TST-B6): The engine's `dev` extra lists `pytest-xdist`
- TST-AC9 (TST-B7): In a package folder with no conftest, two tests started by `python -m pytest` in that folder read two different temporary home folders, and neither is the real home folder
- TST-AC10 (TST-B8): In the same folder, a test finds `TEMPERGRAPH_LOOP` set to `off`
- TST-AC11 (TST-B7): After the tests of that folder have run, no file of the real home folder, the machine index included, differs from before the run
- TST-AC12 (TST-B9): In a package folder with no conftest, module code at import time and a fixture of each scope (session, module, class) each read a temporary folder as the engine's home folder, not the real home folder, and a test of that folder reads a different one
- TST-AC13 (TST-B9): Two pytest runs of that folder started at the same time read two different home folders in module code at import time
- TST-AC14 (TST-B10): In the same folder, module code at import time and a fixture of each scope (session, module, class) each find `TEMPERGRAPH_LOOP` set to `off`
- TST-AC15 (TST-B7, TST-B8): In an environment where the engine is installed, `python -m pytest` with no option, started in a package folder with no conftest, gives a test a temporary home folder and `TEMPERGRAPH_LOOP` set to `off`
- TST-AC16 (TST-B11): With `-p no:tempergraph.pytest_plugin` and neither `TEMPERGRAPH_HOME` nor `TEMPERGRAPH_LOOP` set, a test of that folder reads `~/.tempergraph/` and finds `TEMPERGRAPH_LOOP` unset
- TST-AC17 (TST-B12): In an environment where another copy of the engine is installed, `python -m pytest -n 0` in the engine folder of a checkout makes every test import the engine from that checkout
- TST-AC18 (TST-B12): In the same environment, the default run on workers makes every test import the engine from that checkout
- TST-AC19 (TST-B13): In a suite run whose caller has a cached sign-in file for each executor that keeps one, a config folder with one more and every credential variable set, a test finds a temporary user home folder, none of those variables, and no credential kind held for any executor; when the caller also exports the engine variables that change what a run does (the autonomy level among them), the test finds none of them; a test that writes a sign-in file under its own home folder finds it
- TST-AC20 (TST-B13): git in a test reads its global configuration from the test's temporary home folder, with an identity, `main` as the first branch, commit signing off, `maintenance.auto` false and `gc.auto` 0
- TST-AC21 (TST-B14): A fixture package with three test files gives three cases, each named `package/file`; a fourth file added to its `tests` folder gives a fourth case, with no edit of any test of the engine
- TST-AC22 (TST-B15): Each case of a fixture package starts one process that runs its one file and no other, with the engine's source and the package's `workflow` folder on its Python path
- TST-AC23 (TST-B16): On a fixture package with one failing file of three, one case fails with that file's output in its message and the other two pass
- TST-AC24 (TST-B17): For each package of the repository, the tests collected over all its cases equal those of one collection of its whole `tests` folder; on a fixture package whose `conftest.py` sets a fixture one of its tests needs, that test passes in its case
- TST-AC25 (TST-B18): For a fixture thread, a changed file of its run folder and each of its lock files are a running thread's when its lock is held at the start only or at the end only, and are not when its lock is held at neither moment
- TST-AC26 (TST-B18): A fixture thread whose lock is held, and whose record beside the lock names no live process as its holder, is a running thread
- TST-AC27 (TST-B18): A check that a fixture run executes finds the run's own thread to be a running thread
- TST-AC28 (TST-B5, TST-B19): With the lock of a fixture thread held, a file written into the run folder of a thread whose lock is not held, a new file at the top level of the state root and a changed file of the repository each fail the isolation test and the session, naming the file
- TST-AC29 (TST-B19): With the lock of a fixture thread held, a changed ledger and a file that a process other than the lock's holder wrote into the held thread's run folder fail neither the isolation test nor the session
- TST-AC30 (TST-B20): With the lock of a fixture thread held, a row added to the machine index that names a folder under the temporary base folder fails the isolation test and the session, naming the machine index
- TST-AC31 (TST-B14, TST-B17): On a fixture package with a test file under `build`, one under a sub-folder whose name starts with a dot and one under another sub-folder, its cases are named for exactly the files that hold the tests one collection of its whole `tests` folder yields
- TST-AC32 (TST-B14): On a fixture package whose pytest configuration sets `norecursedirs` to the name of one sub-folder, a test file under that sub-folder gets no case and a test file under `build` gets one
- TST-AC33 (TST-B21): On twelve tests, `--shard 1/3`, `--shard 2/3` and `--shard 3/3` each pass four, with `-n 0` and on two workers, and the three runs together pass each of the twelve once
- TST-AC34 (TST-B21): `--shard` with `0/3`, `4/3`, `2`, `a/b` or `1/0` stops the run with a usage error that names `--shard`
