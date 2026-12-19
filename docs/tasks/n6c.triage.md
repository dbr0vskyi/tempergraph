# Triage: n6c

## Task

`batch-queue/tasks/n6c-this-repository-declares-what-makes-the-base-proof-enforce-here.md`: this repository's own `tempergraph.commands.json` declares source folders, one-file test commands, helpers and failure exit codes, so the code gate's base proof can fail a vacuous test here; a repository test fails when a test folder has no declaration.

## Acceptance criteria

1. `tempergraph.commands.json` declares, in the keys the package reads (`python_path`, `test_file_commands`, `test_helpers`, and the "ran and failed" form `n6b` defines): the source folders the tests import from (at least the engine's source folder; the run reads how each package's modules are found and lists what a base run needs, or says why a folder is not listable); for each test folder with a runner the command that runs one file of it, from the folder where its tests run and starting with a declared `commands` entry; the helper files and folders outside the test folders (the `conftest.py` beside the engine's tests, each package's `pytest.ini`); and the exit codes of that runner that mean tests ran and one failed. Observable through the package's own readers: for a changed file in each such folder they give a command whose last word is the file, a changed helper is laid over the base, and a base run of an added test that imports a module the change adds still counts as proof (PTB-B4, as on trunk).
2. A test of the repository, beside `test_long_commands_declaration.py`, reads this repository's file and its tracked folders and fails when a folder named `tests` outside the case fixtures has no command covering it and is not named, with its reason, in the test's own short list of folders that have no runner (today: the monitor's). Must-fail fixtures both ways: a scratch tree with an added test folder that no entry covers fails the test; a declared command, helper or source folder that names no path of the tree fails it.
3. Everything else as on the base: `commands` and `long_commands` unchanged; `prepare` writes no file for this repository (RCM-B7); the existing tests pass. Existing tests change by one rule: only one that pins this file's exact content may change; each is listed in the report with its reason.

## Intent

- Goal: the code gate's base proof (`ts-code-without`) can fail a vacuous test in this repository, and a new test folder cannot be added without the declaration noticing.
- In scope: the declaration in `tempergraph.commands.json` (`python_path`, `test_file_commands`, `test_helpers`, `test_file_failures`); one new repository test beside `test_long_commands_declaration.py` with its two must-fail fixtures; listing in the report, per test folder, the declared command and how the run checked it.
- Out of scope: any change to the package's or the engine's code; per-test decisions; Q70 and Q71; running the monitor's tests; a base run inside the run; changes to `commands` and `long_commands`; a spec change.
- Assumptions:
  - A1: `n6b` has landed, since RCM-B15 (`test_file_failures`) and PTB-B15 are in the package's specs. If wrong: the "ran and failed" key does not exist and the run must stop and say so, as the task orders.
  - A2: The task changes no spec behaviour: RCM-B12 to RCM-B15 and PTB-B2, PTB-B3, PTB-B9 already state what the file declares and how the readers use it. If wrong: a spec update row appears and the route changes.
  - A3: A change note is needed only if a file of the package changes. None is expected, so none is written. If wrong: one `0.9.1.json` line (the task's `0.9.0.json` read as `changes/0.9.1.json`) is added.
  - A4: The new test names no workflow package: it reads package folders from the repository's file and from `git ls-files`, so EWB-B2 and EWB-B3 hold. If wrong: the engine suite's neutrality check fails.

## Existing documents

- `plugins/temperspec-tgraph/docs/specs/repository-commands.spec.md`: RCM-B12 to RCM-B15 define the keys `test_file_commands`, `test_helpers`, `python_path`, `test_file_failures`; RCM-B7 says prepare leaves the file alone
- `plugins/temperspec-tgraph/docs/specs/proving-tests-at-the-base.spec.md`: PTB-B2, PTB-B3, PTB-B4, PTB-B9, PTB-B14 and PTB-B19 say how the declarations are read and what the base proof does with them
- `plugins/tempergraph/engine/tests/test_long_commands_declaration.py`: the precedent for a test that reads the repository's own file
- `tempergraph.regenerations.json`: the `python_path` entries (`plugins/tempergraph/engine/src`) are the precedent for source folders
- `plugins/tempergraph/docs/specs/command-run-environment.spec.md`: CRE-B7, the folders put first on the import path

## Architectural behaviours

- EWB-B2: meets. The new test sits in the engine's tests and must hold no package's name or identifier; it takes folders from the repository's file and `git ls-files`. The monitor's folder is a mod, not a workflow package.
- EWB-B3: meets. The test finds folders by listing the tree, not from a typed list of packages; its short list names only folders without a runner.
- PNT-B1: meets. No prompt, brief, rule or check of the package changes.

## Uncertainties

- U1 data: which source folders each package's tests need on the import path (the package's `pytest.ini`, its own modules, the engine's `src`). Detail: read from each package's `pytest.ini` and imports. Route: plan
- U2 existing behaviour: the exit codes of `pytest` that mean a test failed (1 expected) and how `pytest.ini` or `conftest.py` interact with a base run's working folder. Detail: confirmed from the readers and a read of each runner. Route: plan
- U3 terms: "a folder named `tests` outside the case fixtures" taken as a tracked folder with that final name, excluding paths under `evals/`; the monitor's folder is the only exemption. Detail: the plan fixes the exact exclusion rule. Route: plan

## Gaps

None

## Owner decisions

None

## Route

- Deliver: code
- Route: plan
