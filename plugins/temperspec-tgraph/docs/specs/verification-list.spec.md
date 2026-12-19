# Verification list

## Purpose

What the plan check and the expand check ask of a plan's verification list: that it runs every test that pins what the plan changes, so that a run that edits a spec or a behaviour does not reach its landing with failing tests outside its own list. The *specs a plan edits* are the specs the run changed before the check (the git facts and the hand-off's `Changed documents`) and the spec files of its task rows. The *files a plan edits* are those specs and the files of its task rows. A verification command *runs* a test file when one of its words is a test runner (`pytest`, `unittest`, `test`, `jest`, `vitest`, `mocha`) and it names the file, or a folder that holds it, from the repository root or from the folder of its `cd`, or names no path and runs in a folder that holds the file. Which tests pin a file comes from the [file-to-spec index](file-spec-index.spec.md). A *never-run test* is a test file at a path that a repository declares a run never runs ([RCM-B18](repository-commands.spec.md)). The full suite of a repository is not part of this list: a run's list is checked, never widened to the suite. The plan step, the expand step and the owner who lands a run depend on it. Part of the [overview](overview.spec.md); the criteria are `ts-plan-pins` and `ts-plan-budget` of the [plan](plan.spec.md) and `ts-exp-pins` of [expand](expand.spec.md).

## Depends on

- `file-spec-index.spec.md`: the tests that carry a spec's ids, the tests of a spec's form and the readers of a file (FSI-B3, FSI-B4, FSI-B5)
- `repository-commands.spec.md`: the test paths that a repository declares a run never runs (RCM-B18)

## Does not own

- Which commands a plan may list at all, and which test paths a repository declares that a run never runs: `repository-commands.spec.md`
- What the code gate does with a verification command that fails: `code.spec.md`

## Behaviours

### VFL-B1 The tests that carry an edited spec's ids are in the list

WHEN a test file of the repository that is no never-run test carries an id that a spec the plan edits defines (FSI-B4) and no verification command of the plan runs that file THE check SHALL fail the plan's pins criterion, naming the spec and the test file.

- GIVEN an edited spec and `tests/test_session.py`, which carries an id of that spec, and the only command `pytest tests/test_other.py` WHEN the plan check runs THEN it fails `ts-plan-pins`, naming the spec and `tests/test_session.py`
- GIVEN the same spec and the command `pytest tests` WHEN the plan check runs THEN it makes no finding for `tests/test_session.py`

### VFL-B2 The tests of an edited spec's form are in the list

WHEN a test of the form of a spec the plan edits (FSI-B5) that is no never-run test is run by no verification command of the plan THE check SHALL fail the plan's pins criterion, naming the spec and the test file.

- GIVEN an edited `docs/specs/a.spec.md` and `tests/test_spec_budget.py` that globs `*.spec.md`, and a list that does not run it WHEN the plan check runs THEN it fails `ts-plan-pins`, naming `tests/test_spec_budget.py`
- GIVEN a plan that edits no spec WHEN the plan check runs THEN it asks for no test of a spec's form

### VFL-B3 A test that names an edited file is in the list or the plan says why not

WHEN a test file that is no never-run test names a file the plan edits by its path (FSI-B3), no verification command of the plan runs it and the plan names it nowhere else THE check SHALL fail the plan's pins criterion, naming the test and the file it reads.

- GIVEN a code row for `config/defaults.toml` and `tests/test_b.py` that reads `config/defaults.toml`, with a plan that names `tests/test_b.py` nowhere WHEN the plan check runs THEN it fails `ts-plan-pins`, naming `tests/test_b.py` and `config/defaults.toml`
- GIVEN a test that only imports the module of a code row's file WHEN the plan check runs THEN it makes no finding for the test
- GIVEN the same plan with a hand-off line that names `tests/test_b.py` and says why it is not run WHEN the plan check runs THEN it makes no finding for the test

### VFL-B4 The check lists the tests that pin each edited spec

WHEN the plan edits a spec THE check SHALL list in its evidence, for that spec, the test files that carry its ids and the tests of its form.

- GIVEN an edited spec carried by two test files and one test of its form WHEN the plan check runs THEN its evidence names the spec and the three files
- GIVEN a plan that edits no spec WHEN the plan check runs THEN its evidence lists no spec's tests

### VFL-B5 A spec the plan edits over the spec budget fails the plan

WHEN a spec the plan edits is over 400 lines or over 30,720 bytes when the plan check runs THE plan check SHALL fail `ts-plan-budget`, naming the spec and its size.

- GIVEN an edited spec of 30,800 bytes WHEN the plan check runs THEN it fails `ts-plan-budget`, naming the spec and 30,800 bytes
- GIVEN an edited spec of 30,720 bytes and 400 lines WHEN the plan check runs THEN `ts-plan-budget` passes

### VFL-B6 The expand check asks the same of an expanded plan

WHEN the expand check reads a plan THE expand check SHALL make the findings of VFL-B1 to VFL-B3 on the expanded plan under `ts-exp-pins`.

- GIVEN an expanded plan whose list does not run a test that carries an edited spec's id WHEN the expand check runs THEN it fails `ts-exp-pins`, naming the test
- GIVEN an expanded plan whose list runs every such test WHEN the expand check runs THEN `ts-exp-pins` passes

### VFL-B7 A complex plan's list is checked after expand

WHEN the plan check reads a complex plan THE plan check SHALL record `ts-plan-pins` not applicable, because the expand step writes that plan's verification list.

- GIVEN a complex plan with no verification command WHEN the plan check runs THEN `ts-plan-pins` is not applicable
- GIVEN a simple plan WHEN the plan check runs THEN `ts-plan-pins` is graded

### VFL-B8 A never-run test is listed as pinned by a test this run does not run

WHEN a never-run test ([RCM-B18](repository-commands.spec.md)) that no verification command of the plan runs carries an id that a spec the plan edits defines, tests the form of such a spec or names a file the plan edits THE plan check and the expand check SHALL list it in their evidence as pinned by a test this run does not run, naming the test and the spec or the file it pins.

- GIVEN a repository that declares the folder `tests/online`, a test in it that carries an id of an edited spec and no command that runs it WHEN the plan check runs THEN it makes no failing finding for the test and its evidence lists the test as pinned by a test this run does not run, naming the test and the spec
- GIVEN the same repository and an expanded plan WHEN the expand check runs THEN `ts-exp-pins` makes no failing finding for the test and its evidence lists it in the same words
- GIVEN the same test in the folder `tests/offline`, which the repository does not declare WHEN the plan check runs THEN it fails `ts-plan-pins`, naming the spec and the test

## Acceptance criteria

- VFL-AC1 (VFL-B1): The plan check fails `ts-plan-pins` on a fixture plan whose list does not run a test file that carries an id of an edited spec, naming the spec and the file, and makes no finding for that file when a command names its folder
- VFL-AC2 (VFL-B2): The plan check fails `ts-plan-pins` on a fixture plan that edits a spec and whose list does not run a test that globs `*.spec.md` below the spec's project folder, naming the test, and asks for none when the plan edits no spec
- VFL-AC3 (VFL-B3): The plan check fails `ts-plan-pins` for a fixture test that names the path of a code row's file and that the plan names nowhere, naming the test and the file, and makes no finding once the plan names the test or for a test that only imports the file's module
- VFL-AC4 (VFL-B4): The plan check's evidence names each spec the plan edits with the test files that carry its ids and the tests of its form
- VFL-AC5 (VFL-B5): The plan check fails `ts-plan-budget` on a fixture plan that edits a spec of more than 30,720 bytes, naming the spec and its size, and passes it for a spec within the budget
- VFL-AC6 (VFL-B6): The expand check fails `ts-exp-pins` on a fixture expanded plan whose list misses a test that carries an edited spec's id, and passes it when the list runs that test
- VFL-AC7 (VFL-B7): The plan check records `ts-plan-pins` not applicable on a fixture complex plan
- VFL-AC8 (VFL-B8): On a fixture repository that declares one folder, the plan check and the expand check make no failing finding for a test in it that carries an edited spec's id, for one that tests an edited spec's form and for one that names an edited file, when no verification command runs them, and each lists the three as pinned by a test this run does not run, naming the test and the spec or the file it pins, and a declared folder that holds no such test gives no such listing
- VFL-AC9 (VFL-B1, VFL-B2, VFL-B3): On the same fixture repository the plan check fails `ts-plan-pins` and the expand check fails `ts-exp-pins`, naming the test, for a test that carries an edited spec's id, one that tests an edited spec's form and one that names an edited file, each placed in a folder the repository does not declare
