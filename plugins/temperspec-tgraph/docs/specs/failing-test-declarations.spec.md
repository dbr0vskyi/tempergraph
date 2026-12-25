# Failing test declarations

## Purpose

How a repository declares, in an entry of `test_file_failures` of its `tempergraph.commands.json`, how the names of the failing tests in the output of a verification command are read and how failing tests are run by name. The code check and the outcome check read the declarations to tell which tests failed and to run them by name. The owners of repositories that declare them depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `repository-commands.spec.md`: the commands a repository declares (RCM-B1), how one test file is run (RCM-B12) and how a test file's runner ends when a test failed (RCM-B15)

## Does not own

- What a gate does with the failing names and with a run of named tests: `failing-test-comparison.spec.md`
- Which commands a run may use and how a test file is run: `repository-commands.spec.md`

## Behaviours

### RCM-B16 A repository declares how the failing test names of a command's output are read

WHEN a verification command starts with a command listed under `test_file_commands` (the first such command, when several are) and that command's `test_file_failures` entry gives a `names` pattern THE code check and the outcome check SHALL read the failing test names of a run of the command as the texts that the pattern's one capture group captures on the lines of the run's whole output that it matches, each name counted once however many lines give it.

- GIVEN a file whose `test_file_commands` list `python -m pytest` and whose `test_file_failures` entry for it gives the `names` pattern `^FAILED (\S+)` WHEN the code check reads a run of `python -m pytest -q tests` that prints `FAILED tests/test_a.py::test_x - boom` and `FAILED tests/test_b.py::test_y - boom` THEN its failing names are `tests/test_a.py::test_x` and `tests/test_b.py::test_y`, and a run of `python3 -m pytest` is read by no pattern
- GIVEN the same entry WHEN a run prints `FAILED tests/test_a.py::test_x - boom` on its first line, 200 lines of other text and the same line a second time THEN its failing names hold `tests/test_a.py::test_x` once
- GIVEN a `names` pattern in an entry for `pytest` while `test_file_commands` does not list `pytest` WHEN a verification command `pytest -q` fails THEN the repository declares no reading of failing test names for it
- GIVEN an entry whose `pattern` matches text that holds a whole number, such as `2 failed` WHEN the check reads a run THEN that number is used as the count of failing tests: a run that names fewer tests than it is not run by name ([FTC-B7](failing-test-comparison.spec.md)); a `pattern` whose match holds no number cannot be checked this way

### RCM-B17 A names pattern that cannot be read declares nothing

WHEN the `names` value of a `test_file_failures` entry is not text, is empty, is not a valid regular expression or does not have exactly one capture group THE code check and the outcome check SHALL read the entry as giving no `names` pattern, and SHALL read its `exit_codes` and `pattern` as [RCM-B15](repository-commands.spec.md) says.

- GIVEN entries whose `names` are `^FAILED (\S+` (not a valid regular expression), `^FAILED \S+` (no capture group), `^(FAILED) (\S+)` (two groups) and `7` (not text) WHEN the code check reads a failing verification command of each THEN each declares no reading of failing test names
- GIVEN an entry that gives `exit_codes` `[1]` and an invalid `names` WHEN the code check reads a run of a test file made with that command that exits 1 THEN the run shows a test fail as RCM-B15 says

### RCM-B19 A repository declares how failing tests are run by name

WHEN a `test_file_failures` entry with a `names` pattern and a declared end of a failed test ([RCM-B15](repository-commands.spec.md)) gives a `run_named` text that holds `{names}` as a word of its own once THE code check and the outcome check SHALL run failing tests of a verification command of that entry by name with that text, each name as one word in place of `{names}` and the entry's command in place of `{command}`, in the folder a leading `cd <folder> &&` names, save as RCM-B22 says.

- GIVEN an entry for `python -m pytest` with `exit_codes` `[1]` and `run_named` `{command} -n 0 {names}` WHEN a test `tests/test_a.py::test_x` of `python -m pytest tests` is run by name THEN `python -m pytest -n 0 tests/test_a.py::test_x` runs, without `tests`
- GIVEN such an entry for `cd web && npm test --` with `run_named` `{command} {names}` WHEN a test `a` is run by name THEN `npm test -- a` runs in the folder `web`

### RCM-B20 A named run that cannot be used declares none

WHEN a `run_named` value is not text, does not hold `{names}` as a word of its own exactly once, is in an entry with no `names` pattern or with no declared end of a failed test ([RCM-B15](repository-commands.spec.md)), or gives a command that starts with no command listed under `commands` THE code check and the outcome check SHALL read the entry as declaring no run of named tests.

- GIVEN entries whose `run_named` is `7`, `{command}`, `{command} {names} {names}` and `{command} --only={names}` WHEN the code check reads them THEN each declares no run of named tests
- GIVEN an entry whose `run_named` is `make one {names}` while `commands` list no command it starts with WHEN the code check reads it THEN the entry declares no run of named tests, and its `names` pattern is read as RCM-B16 says
- GIVEN an entry with `names` and `run_named` and neither `exit_codes` nor `pattern` WHEN the code check reads it THEN the entry declares no run of named tests

### RCM-B22 A command with further words is not run by name

WHEN a verification command holds, after the command of `test_file_commands` that it starts with (RCM-B16), a word that, cut before its first `::`, is not the path of an existing file or folder written from the folder the command runs in THE code check and the outcome check SHALL read the command as having no run of named tests.

- GIVEN an entry for `python -m pytest` that declares a run of named tests and a folder `tests` WHEN the code check reads `python -m pytest -W error tests` THEN that command has no run of named tests, and `python -m pytest tests` has one
- GIVEN the same entry and a file `tests/test_a.py` WHEN the code check reads `python -m pytest tests/test_a.py::test_x` THEN that command has a run of named tests
- GIVEN a folder `tests` and `test_file_commands` that list `python -m pytest -W error` with an entry that declares `run_named` `{command} {names}` WHEN a test `a` of `python -m pytest -W error tests` is run by name THEN `python -m pytest -W error a` runs

## Acceptance criteria

- RCM-AC16 (RCM-B16): For a repository whose `test_file_commands` list `python -m pytest` and whose `test_file_failures` entry for it gives the `names` pattern `^FAILED (\S+)`, the code check reads the names `tests/test_a.py::test_x` and `tests/test_b.py::test_y` from a run of `python -m pytest -q tests` that prints a `FAILED` line for each, reads a name printed on the first line of a long output and a second time at its end as one name, reads no names for `python3 -m pytest`, and reads none for a command that `test_file_commands` does not list
- RCM-AC17 (RCM-B17): An entry whose `names` is not a valid regular expression, has no capture group, has two, or is not text declares no reading of failing test names, and the same entry's `exit_codes` and `pattern` are read as [RCM-AC15](repository-commands.spec.md) says
- RCM-AC19 (RCM-B19): For a repository whose entry for `python -m pytest` gives `exit_codes` `[1]`, a `names` pattern and `run_named` `{command} -n 0 {names}`, the code check runs a failing test of `python -m pytest tests` by name as `python -m pytest -n 0` followed by the name, and for such an entry of `cd web && npm test --` with `{command} {names}` it runs `npm test --` and the name in the folder `web`
- RCM-AC20 (RCM-B20): Entries whose `run_named` is not text, holds no `{names}`, holds it twice or inside a word or gives an undeclared command, and entries with no `names` pattern or with neither `exit_codes` nor `pattern`, declare no run of named tests, and their other values are read as [RCM-AC15](repository-commands.spec.md) and RCM-AC16 say
- RCM-AC22 (RCM-B22): For a repository whose entry for `python -m pytest` declares a run of named tests, the code check reads `python -m pytest -W error tests` as having none and `python -m pytest tests tests/test_a.py::test_x` as having one when the folder and the file exist, and, where the first `test_file_commands` command is `python -m pytest -W error` with an entry that declares `run_named` `{command} {names}`, runs a test of `python -m pytest -W error tests` by name as `python -m pytest -W error` followed by the name
