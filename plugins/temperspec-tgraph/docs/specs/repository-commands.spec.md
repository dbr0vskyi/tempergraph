# Verification commands from the repository

## Purpose

Which commands a run may use to verify its work: the commands a plan lists under Verification, the commands after `Verify:` in a quick-lane triage note, the commands the code gate and the outcome check run, and the commands the code step's session may run in its shell. A repository may also list, under `collect_commands` in the same file, the commands that print its tests, which the phase check, the code check and the outcome check run to read the repository's test collection (RCM-B10, RCM-B11). They come from the repository and not from a list fixed in the workflow, so a repository of any language can use the workflow. A repository declares them in `tempergraph.commands.json` at its root, the file the engine reads for a step or check that lists `@repository` ([CHK-B11](../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md)); the engine's workflow audit reads that entry as the commands the audited repository declares and not as a program ([AUD-B17](../../../tempergraph/docs/specs/workflow-audit.spec.md), [AUD-B18](../../../tempergraph/docs/specs/workflow-audit.spec.md), [AUD-B19](../../../tempergraph/docs/specs/workflow-audit.spec.md)), which the package's model-free authoring check depends on. Read-only `git` (`git --version`, `git status`, `git diff`, `git log` and `git show`) is allowed in every repository, whatever the file says. For a Python repository that has no such file, prepare writes one that declares the Python commands the workflow allowed before it read the file, so a Python repository keeps the commands it had. The owners of repositories that are not Python, who declare their own commands, and the owners of Python repositories, whose runs keep their commands, depend on it. A file inside a folder of copies or fixtures does not count as the repository's own, as in the [project note](project-note.spec.md). In the same file a repository may declare how one test file is run, which files are test-side helpers, which folders its tests import the source from and how its runner ends when a test failed; the code check reads them to run a proving test file at the run's base commit and to read its result (RCM-B12 to RCM-B15). In an entry of `test_file_failures` a repository may also declare how the names of the failing tests in the output of a verification command are read, which the code check and the outcome check read to compare a failure with the run's base commit (RCM-B16, RCM-B17; [failing test comparison](failing-test-comparison.spec.md)). A repository may also declare the paths of the tests that a run never runs, which the plan check and the expand check read (RCM-B18). Part of the [overview](overview.spec.md), where `ts-verify` is the criterion about verification commands; the units it touches are [prepare](prepare.spec.md), [triage](triage.spec.md), [plan](plan.spec.md), [expand](expand.spec.md) and [code](code.spec.md).

## Depends on

- `../../../tempergraph/docs/specs/command-run-environment.spec.md`: the folders a run at the base puts first on the Python import path (CRE-B7)

## Does not own

- What the code check does with how one test file is run, with the helpers, with the source folders and with the reading of a runner's end that a repository declares: `proving-tests-at-the-base.spec.md`
- What a gate judges from the failing test names that a declared reading gives: `failing-test-comparison.spec.md`
- What the plan check and the expand check do with a test that a run never runs: `verification-list.spec.md`

## Behaviours

### RCM-B1 A command the repository declares is accepted

WHEN a verification command starts with a command that the repository declares in `tempergraph.commands.json` THE checks that read verification commands (the triage, plan, expand, code and outcome checks) SHALL accept it.

- GIVEN a repository with a `package.json`, no Python project file and a `tempergraph.commands.json` that declares `npm test` and `npm run lint` WHEN a plan lists `npm test -- --run` THEN the plan check reports no refusal for it
- GIVEN that repository WHEN a plan lists `cd web && npm run lint` THEN the plan check reports no refusal for it
- GIVEN that repository WHEN the expand check reads a plan that lists `npm test` THEN it reports no refusal for the command
- GIVEN that repository WHEN the triage check reads a quick-lane note whose `Verify` line is `npm test` THEN it reports no refusal for the command

### RCM-B2 A command no declaration covers is refused

WHEN a verification command neither starts with a command that the repository declares nor is a read-only git command THE checks that read verification commands (the triage, plan, expand, code and outcome checks) SHALL refuse it with a finding that names `tempergraph.commands.json`.

- GIVEN a repository with a `package.json`, no Python project file and a `tempergraph.commands.json` that declares `npm test` WHEN a plan lists `pytest` THEN the plan check fails for `pytest` with a finding that names `tempergraph.commands.json`
- GIVEN a repository with no `tempergraph.commands.json` WHEN a plan lists `make test` THEN the plan check fails for `make test` with a finding that names `tempergraph.commands.json`
- GIVEN a repository whose `tempergraph.commands.json` is not valid JSON WHEN a plan lists `make test` THEN the plan check fails for it with a finding that names `tempergraph.commands.json`
- GIVEN the repository of the first scenario WHEN the expand check reads a plan that lists `pytest` THEN it fails for `pytest` with a finding that names `tempergraph.commands.json`
- GIVEN the repository of the first scenario WHEN the triage check reads a quick-lane note whose `Verify` line is `pytest` THEN it fails with a finding that names `tempergraph.commands.json`
- GIVEN the repository of the first scenario WHEN the code gate runs a plan that lists `pytest` THEN it fails for `pytest` with a finding that names `tempergraph.commands.json`

### RCM-B3 Read-only git is accepted in every repository

WHEN a verification command is `git --version`, `git status`, `git diff`, `git log` or `git show`, with or without arguments, THE checks that read verification commands (the triage, plan, expand, code and outcome checks) SHALL accept it whether or not the repository declares it.

- GIVEN a repository with no `tempergraph.commands.json` WHEN a plan lists `git status` and `git diff --stat` THEN the plan check reports no refusal for either
- GIVEN a repository whose `tempergraph.commands.json` declares only `npm test` WHEN a plan lists `git log -1` THEN the plan check reports no refusal for it
- GIVEN a repository with no `tempergraph.commands.json` WHEN the code gate runs a plan that lists `git --version` THEN it runs the command and passes `ts-code-verify`

### RCM-B4 The gates that run commands run a declared command

WHEN the code gate or the outcome check runs a plan's verification commands THE gate SHALL run each command that starts with a command the repository declares, in the folder a leading `cd <folder> &&` names.

- GIVEN a repository with no Python project file whose `tempergraph.commands.json` declares `sh check.sh`, a plan that lists `sh check.sh` and a `check.sh` that exits 0 WHEN the code gate runs THEN `ts-code-verify` passes and its evidence names the command as run
- GIVEN the same repository and a `check.sh` that exits 1 WHEN the code gate runs THEN `ts-code-verify` fails and its finding names `sh check.sh` and exit code 1
- GIVEN a repository whose `tempergraph.commands.json` declares `sh check.sh`, a plan that lists `cd tools && sh check.sh` and a `tools/check.sh` that exits 0 only if its working folder is `tools` WHEN the code gate runs THEN `ts-code-verify` passes
- GIVEN the repository of the first scenario WHEN the outcome check runs THEN `ts-verify` passes

### RCM-B5 The code step's session may run the declared commands

WHEN the code step starts THE code step SHALL let its session run the read-only git commands and the commands the repository declares in `tempergraph.commands.json`.

- GIVEN a repository with a `package.json` whose `tempergraph.commands.json` declares `npm test` and `npm run lint` WHEN the code step starts THEN its session may run `npm test`, `npm run lint` and the read-only git commands, and may not run `pytest`
- GIVEN a repository with no `tempergraph.commands.json` WHEN the code step starts THEN its session may run the read-only git commands and no other verification command
- GIVEN a Python repository whose `tempergraph.commands.json` prepare wrote WHEN the code step starts THEN its session may run `pytest`, `python -m pytest`, `python3 -m pytest`, `ruff check`, `ruff format --check`, `mypy` and the read-only git commands

### RCM-B6 Prepare writes the file for a Python repository

WHEN prepare runs in a repository that holds a Python project file (a file named `pyproject.toml`, `setup.py`, `setup.cfg`, `requirements.txt` or `Pipfile`, in the repository root or in a folder that is not a folder of copies or fixtures) and has no `tempergraph.commands.json` at its root THE prepare step SHALL add that file to the run's branch, declaring as `schema_version` 1 and a `commands` list `pytest`, `python -m pytest`, `python3 -m pytest`, `ruff check`, `ruff format --check` and `mypy`.

- GIVEN a repository whose root holds `pyproject.toml` and no `tempergraph.commands.json` WHEN prepare runs THEN the run's branch holds `tempergraph.commands.json` at the repository root with `schema_version` 1 and the `commands` `pytest`, `python -m pytest`, `python3 -m pytest`, `ruff check`, `ruff format --check` and `mypy`, in that order
- GIVEN a repository whose only Python project file is `plugins/a/engine/pyproject.toml` WHEN prepare runs THEN the file is written at the repository root and not in `plugins/a/engine/`
- GIVEN a repository whose only Python project file is a `requirements.txt` in its root WHEN prepare runs THEN the file is written at the repository root
- GIVEN the file prepare wrote WHEN a plan lists `python3 -m pytest tests -q`, `ruff format --check src` and `mypy` THEN the plan check reports no refusal for them
- GIVEN two Python repositories WHEN prepare writes the file in each THEN the two files are byte for byte the same

### RCM-B7 Prepare leaves an existing file as it is

WHEN a repository already has `tempergraph.commands.json` at its root THE prepare step SHALL leave it unchanged.

- GIVEN a Python repository whose `tempergraph.commands.json` declares only `make check` WHEN prepare runs THEN the file is byte for byte as it was and no change to it is committed
- GIVEN a repository with a `pyproject.toml` whose `tempergraph.commands.json` is not valid JSON WHEN prepare runs THEN the file is byte for byte as it was
- GIVEN a repository that is not Python whose `tempergraph.commands.json` declares `npm test` WHEN prepare runs THEN the file is byte for byte as it was

### RCM-B8 Prepare writes no file for a repository that is not Python

WHEN a repository holds no Python project file outside the folders of copies and fixtures and has no `tempergraph.commands.json` at its root THE prepare step SHALL write none.

- GIVEN a repository with only a `package.json` WHEN prepare runs THEN the repository has no `tempergraph.commands.json`
- GIVEN a repository whose only `pyproject.toml` is in `evals/case/` WHEN prepare runs THEN the repository has no `tempergraph.commands.json`
- GIVEN a repository whose only `setup.py` is in `node_modules/pkg/` WHEN prepare runs THEN the repository has no `tempergraph.commands.json`

### RCM-B9 A file prepare wrote is not a change of the run

WHEN prepare wrote `tempergraph.commands.json` and the file still holds what prepare wrote THE code gate SHALL list the file as written by prepare and not among the changes of the run.

- GIVEN a quick-lane run in a Python repository whose `tempergraph.commands.json` prepare wrote, a triage note that names `src/a.py` and `tests/test_a.py`, and a change of those two files only WHEN the code gate runs THEN `ts-code-lane` passes
- GIVEN a run whose prepare wrote the file WHEN the code gate runs THEN its evidence lists `tempergraph.commands.json` as written by prepare and not among the changed paths or the changed source files
- GIVEN a run whose prepare wrote the file and a step that then added a command to it WHEN the code gate runs THEN the file is among the changed paths, and in the quick lane `ts-code-lane` fails naming it

### RCM-B10 A repository declares the commands that print its tests

WHEN a run that is not on the quick lane has a `tempergraph.commands.json` that lists commands under `collect_commands` THE phase check, the code check and the outcome check SHALL run each of them that starts with a command the repository declares under `commands`, in the folder a leading `cd <folder> &&` names, to read the repository's test collection.

- GIVEN a file whose `commands` list `python -m pytest` and whose `collect_commands` list `python -m pytest --collect-only -q` WHEN the code check runs THEN it runs the second command
- GIVEN a file whose `commands` list `python -m pytest` and whose `collect_commands` list `npm run list-tests` WHEN the code check runs THEN it does not run that command
- GIVEN a file whose `commands` list `npm test` and whose `collect_commands` list `cd web && npm test -- --list` WHEN the code check runs THEN it runs that command in the folder `web`

### RCM-B11 The lines a collection command prints are the collected tests

WHEN a collection command finishes with exit code 0 THE checks SHALL take each line of its output of the form `path::name` as one collected test, the file being the path relative to the folder the command ran in and the test being the name without a bracketed tail and without any part before a further `::`.

- GIVEN the output lines `tests/test_a.py::test_x` and `2 tests collected` WHEN a check reads them THEN the collection holds one test, `test_x` of `tests/test_a.py`
- GIVEN the output line `tests/test_a.py::TestSession::test_x[1]` WHEN a check reads it THEN the collection holds the test `test_x` of `tests/test_a.py`
- GIVEN the output line `tests/test_a.py::test_x` of a command that ran after `cd web &&` WHEN a check reads it THEN the collection holds the test `test_x` of `web/tests/test_a.py`

### RCM-B12 A repository declares how one test file is run

WHEN a repository's `tempergraph.commands.json` lists commands under `test_file_commands` THE code check SHALL run a test file with the first listed command that starts with a command declared under `commands` and holds the file, giving the file's path as the command's last word, written from the folder a leading `cd <folder> &&` names; a command holds the files inside that folder, or any file when it has no `cd`.

- GIVEN a file whose `commands` list `python -m pytest` and whose `test_file_commands` list `python -m pytest` WHEN the code check runs `tests/test_a.py` THEN it runs `python -m pytest tests/test_a.py`
- GIVEN a file whose `commands` list `npm test` and whose `test_file_commands` list `cd web && npm test --` WHEN the code check runs `web/src/a.test.js` THEN it runs `cd web && npm test -- src/a.test.js` in the folder `web`, and for `tests/test_a.py` it finds no command
- GIVEN a file whose `test_file_commands` list `make one` and whose `commands` list no command that `make one` starts with WHEN the code check looks for the command of a test file THEN it uses none of them

### RCM-B13 A repository declares its test-side helpers

WHEN a repository's `tempergraph.commands.json` lists paths under `test_helpers` THE code check SHALL treat each file at a listed path and each file inside a listed folder as a test file when it chooses the files to lay over the base commit for the base run of a proving test file, and SHALL ignore an entry that is no path inside the repository.

- GIVEN a file whose `test_helpers` list `conftest.py` and `fixtures` and a change that adds `conftest.py` and `fixtures/data.json` WHEN the code check chooses the files to lay THEN it chooses both
- GIVEN the same file and a change that adds `src/util.py` WHEN the code check chooses the files to lay THEN it does not choose `src/util.py`
- GIVEN a file whose `test_helpers` list `/etc/hosts`, `../x` and a number WHEN the code check reads it THEN it counts none of the three as a helper and goes on

### RCM-B14 A repository declares the folders its tests import the source from

WHEN a repository's `tempergraph.commands.json` has a list `python_path` of folders of the repository, an empty list included, THE code check SHALL start each base run of a proving test file with those folders of the base commit first on the Python import path ([CRE-B7](../../../tempergraph/docs/specs/command-run-environment.spec.md)), and with none when the list is empty.

- GIVEN a `python_path` of `["lib"]` and a module in `lib` that reads `base` at the base commit and `head` in the workspace WHEN the code check runs a proving test file at the base that prints the module's value THEN it prints `base`
- GIVEN a `python_path` of `["lib"]` and a base commit that holds no folder `lib` WHEN the code check starts a base run THEN no process starts and the run is refused
- GIVEN a `python_path` that is a text and not a list WHEN the code check reads it THEN the repository declares no `python_path`

### RCM-B15 A repository declares how a test file's runner ends when a test failed

WHEN a repository's `tempergraph.commands.json` gives under `test_file_failures`, for a command listed under `test_file_commands`, a list `exit_codes` of integers other than 0, a `pattern` (a regular expression) or both THE code check SHALL read a run of a test file made with that command as showing a test fail only when its exit code is listed, if `exit_codes` is given, and its last lines match the pattern, if `pattern` is given.

- GIVEN a file whose `test_file_commands` list `python -m pytest` and whose `test_file_failures` give `{"python -m pytest": {"exit_codes": [1]}}` WHEN the code check reads a run of `tests/test_a.py` made with that command THEN a run that exits 1 shows a test fail and one that exits 2 shows none
- GIVEN a file whose `test_file_commands` list `cd web && npm test --` and whose `test_file_failures` give for it `exit_codes` `[1]` and the `pattern` `Tests: +[1-9][0-9]* failed` WHEN a run of `web/src/a.test.js` exits 1 THEN it shows a test fail when its last lines hold `Tests: 2 failed, 5 passed` and none when they hold no such text, and a run that exits 0 with that text shows none
- GIVEN an entry whose `pattern` is no valid regular expression, an entry that gives neither `exit_codes` nor `pattern`, and an entry for a command that `test_file_commands` does not list WHEN the code check reads them THEN each declares nothing for a command

### RCM-B16 A repository declares how the failing test names of a command's output are read

WHEN a verification command starts with a command listed under `test_file_commands` (the first such command, when several are) and that command's `test_file_failures` entry gives a `names` pattern THE code check and the outcome check SHALL read the failing test names of a run of the command as the texts that the pattern's one capture group captures on the lines of the run's whole output that it matches, each name counted once however many lines give it.

- GIVEN a file whose `test_file_commands` list `python -m pytest` and whose `test_file_failures` entry for it gives the `names` pattern `^FAILED (\S+)` WHEN the code check reads a run of `python -m pytest -q tests` that prints `FAILED tests/test_a.py::test_x - boom` and `FAILED tests/test_b.py::test_y - boom` THEN its failing names are `tests/test_a.py::test_x` and `tests/test_b.py::test_y`, and a run of `python3 -m pytest` is read by no pattern
- GIVEN the same entry WHEN a run prints `FAILED tests/test_a.py::test_x - boom` on its first line, 200 lines of other text and the same line a second time THEN its failing names hold `tests/test_a.py::test_x` once
- GIVEN a `names` pattern in an entry for `pytest` while `test_file_commands` does not list `pytest` WHEN a verification command `pytest -q` fails THEN the repository declares no reading of failing test names for it

### RCM-B17 A names pattern that cannot be read declares nothing

WHEN the `names` value of a `test_file_failures` entry is not text, is empty, is not a valid regular expression or does not have exactly one capture group THE code check and the outcome check SHALL read the entry as giving no `names` pattern, and SHALL read its `exit_codes` and `pattern` as RCM-B15 says.

- GIVEN entries whose `names` are `^FAILED (\S+` (not a valid regular expression), `^FAILED \S+` (no capture group), `^(FAILED) (\S+)` (two groups) and `7` (not text) WHEN the code check reads a failing verification command of each THEN each declares no reading of failing test names
- GIVEN an entry that gives `exit_codes` `[1]` and an invalid `names` WHEN the code check reads a run of a test file made with that command that exits 1 THEN the run shows a test fail as RCM-B15 says

### RCM-B18 A repository declares the test paths a run never runs

WHEN a repository's `tempergraph.commands.json` lists paths under `tests_never_run` THE plan check and the expand check SHALL read each test file at a listed path, and each test file inside a listed folder, as a test that a run never runs, an entry that is no path below the repository's root naming no test.

- GIVEN a file whose `tests_never_run` list `tests/online` and `tests/test_remote.py` WHEN a check reads it THEN `tests/online/test_a.py` and `tests/test_remote.py` are tests a run never runs and `tests/test_local.py` is not
- GIVEN a file whose `tests_never_run` list `/etc/hosts`, `../x`, `.` and a number WHEN a check reads it THEN each of the four names no test
- GIVEN a `tests_never_run` that is a text and not a list, and a file with no such key WHEN a check reads them THEN neither declares a test a run never runs

## Acceptance criteria

- RCM-AC1 (RCM-B1): For a repository with a `package.json`, no Python project file and a `tempergraph.commands.json` that declares `npm test` and `npm run lint`, the plan check reports no refusal for a plan that lists `npm test -- --run` and `cd web && npm run lint`, the expand check none for a plan that lists `npm test`, and the triage check none for a quick-lane note whose `Verify` line is `npm test`
- RCM-AC2 (RCM-B2): For the same repository a plan that lists `pytest` fails the plan check, the expand check and the code gate, and a quick-lane note whose `Verify` line is `pytest` fails the triage check, each with a finding that names `tempergraph.commands.json`; a plan that lists `make test` fails the plan check the same way for a repository with no such file and for one whose file is not valid JSON
- RCM-AC3 (RCM-B3): `git status`, `git diff --stat` and `git log -1` give no refusal in the plan check for a repository with no `tempergraph.commands.json` and for one whose file declares only `npm test`, and the code gate runs `git --version` and passes `ts-code-verify` for a repository with no such file
- RCM-AC4 (RCM-B4): For a repository with no Python project file whose `tempergraph.commands.json` declares `sh check.sh`, the code gate passes `ts-code-verify` for a plan that lists `sh check.sh` when the script exits 0 and fails it, naming `sh check.sh` and exit code 1, when the script exits 1; it runs `cd tools && sh check.sh` in the folder `tools`; and the outcome check passes `ts-verify` for the passing script
- RCM-AC5 (RCM-B5): The commands the code step lets its session run are `npm test`, `npm run lint` and the read-only git commands, and not `pytest`, for a repository whose file declares `npm test` and `npm run lint`; the read-only git commands alone for a repository with no such file; and `pytest`, `python -m pytest`, `python3 -m pytest`, `ruff check`, `ruff format --check`, `mypy` and the read-only git commands for a Python repository whose file prepare wrote
- RCM-AC6 (RCM-B6): For a repository whose root holds `pyproject.toml`, for one whose only Python project file is `plugins/a/engine/pyproject.toml` and for one whose only one is a root `requirements.txt`, prepare adds `tempergraph.commands.json` at the repository root to the run's branch with `schema_version` 1 and the `commands` `pytest`, `python -m pytest`, `python3 -m pytest`, `ruff check`, `ruff format --check` and `mypy` in that order; the files of two such repositories are byte for byte the same, and the plan check reports no refusal for `python3 -m pytest tests -q`, `ruff format --check src` and `mypy` in each
- RCM-AC7 (RCM-B7): For a Python repository whose file declares only `make check`, for a repository with a `pyproject.toml` whose file is not valid JSON, and for a repository that is not Python whose file declares `npm test`, prepare leaves `tempergraph.commands.json` byte for byte as it was and commits no change to it
- RCM-AC8 (RCM-B8): For a repository with only a `package.json`, for one whose only `pyproject.toml` is in `evals/case/`, and for one whose only `setup.py` is in `node_modules/pkg/`, prepare writes no `tempergraph.commands.json`
- RCM-AC9 (RCM-B9): For a run whose prepare wrote the file, the code gate lists `tempergraph.commands.json` as written by prepare and not among the changed paths or the changed source files, and in the quick lane `ts-code-lane` passes for a change of only the files the triage note names; after a step edits the file, it is among the changed paths and `ts-code-lane` fails naming it
- RCM-AC10 (RCM-B10): For a repository whose file lists `python -m pytest` under `commands`, the code check runs `python -m pytest --collect-only -q` when `collect_commands` lists it, runs nothing for an entry that no listed command covers, and runs `cd web && npm test -- --list` in the folder `web` when `commands` lists `npm test`
- RCM-AC11 (RCM-B11): The collection read from the output lines `tests/test_a.py::test_x` and `2 tests collected` holds one test, `test_x` of `tests/test_a.py`; the line `tests/test_a.py::TestSession::test_x[1]` gives the test `test_x` of the same file, and the line `tests/test_a.py::test_x` printed by a command run after `cd web &&` gives the test of `web/tests/test_a.py`
- RCM-AC12 (RCM-B12): For a repository whose file lists `python -m pytest` under `commands` and `test_file_commands`, the code check runs `python -m pytest tests/test_a.py` for `tests/test_a.py`; for one whose `commands` list `npm test` and whose `test_file_commands` list `cd web && npm test --` it runs `cd web && npm test -- src/a.test.js` in the folder `web` for `web/src/a.test.js` and finds no command for `tests/test_a.py`; and it uses no entry that no listed command covers
- RCM-AC13 (RCM-B13): For a repository whose `test_helpers` list `conftest.py` and `fixtures`, the code check chooses a changed `conftest.py` and a changed file inside `fixtures` and not a changed `src/util.py`, and it counts none of the entries `/etc/hosts`, `../x` and a number
- RCM-AC14 (RCM-B14): In a scratch git repository whose folder `lib` holds a module that reads `base` at the base commit and `head` in the workspace, a base run of a proving test file with `python_path` `["lib"]` prints `base`; a `python_path` that names a folder the base commit lacks starts no process and is refused; an empty list puts no folder first; and a `python_path` that is no list declares none
- RCM-AC15 (RCM-B15): For a repository whose file lists `python -m pytest` under `test_file_commands` and gives exit code 1 for it under `test_file_failures`, the code check reads a run that exits 1 as showing a test fail and one that exits 2 as showing none; with a `pattern` also given, only a run whose exit code is listed and whose last lines match the pattern shows a test fail, and a run that exits 0 shows none; and an entry with an invalid pattern, with neither `exit_codes` nor `pattern`, or for a command that `test_file_commands` does not list declares nothing
- RCM-AC16 (RCM-B16): For a repository whose `test_file_commands` list `python -m pytest` and whose `test_file_failures` entry for it gives the `names` pattern `^FAILED (\S+)`, the code check reads the names `tests/test_a.py::test_x` and `tests/test_b.py::test_y` from a run of `python -m pytest -q tests` that prints a `FAILED` line for each, reads a name printed on the first line of a long output and a second time at its end as one name, reads no names for `python3 -m pytest`, and reads none for a command that `test_file_commands` does not list
- RCM-AC17 (RCM-B17): An entry whose `names` is not a valid regular expression, has no capture group, has two, or is not text declares no reading of failing test names, and the same entry's `exit_codes` and `pattern` are read as RCM-AC15 says
- RCM-AC18 (RCM-B18): For a repository whose `tests_never_run` list `tests/online` and `tests/test_remote.py`, the plan check and the expand check read `tests/online/test_a.py` and `tests/test_remote.py` as tests a run never runs and `tests/test_local.py` as one it runs, count none of the entries `/etc/hosts`, `../x`, `.` and a number, and read a `tests_never_run` that is no list, and a file with no such key, as declaring none
