# Proving tests at the base

## Purpose

What the code gate does so that a criterion is not passed with a test that would pass without the run's change: it runs each test file that proves a criterion at the run's base commit with only the change's test-side files laid over the base, fails the check for a file that passes there, and reports a file whose base run cannot tell as not verified. A *proving test file* is the file of a task row of kind `test` of the plan; it proves the criteria that row's `Proves` cell names ([CRT-B1](criterion-tests.spec.md) says what proving is). The run's *change* is every file the run added or changed since its base commit. A *base run* of a proving test file is a run of its command at the run's base commit in a checkout that holds the base's files and, laid over them, the change's test-side files ([CRO-B1](../../../tempergraph/docs/specs/command-run-overlay.spec.md)). A base run *ran to its end* when its command started and ended with an exit code that counts as a result ([CHK-B12](../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md)). A base run's *last lines* are the last lines of its output that the run keeps. A base run *showed a test fail* when its exit code is not 0 and either its command has a reading that [RCM-B15](repository-commands.spec.md) gives and the run meets it, or its command has none and the run's last lines state a count of one or more failed tests. A base run *ran no test* when its last lines show what `ts-code-empty` ([code](code.spec.md)) reads as a command that ran no test: it ended at collection, at a usage error, with no test collected or with its interpreter naming a module it cannot find, with no count of passed or failed tests. A file *fails without the change* when PTB-B19 reports it so, and *passes without the change* when its base run ran to its end with exit code 0 and PTB-B13 does not apply to it. The evidence says *tests ran* `yes` for a run that showed a test fail or whose last lines state a count of passed tests, `no` for a run that ran no test and `not shown` for any other. A command *names* a file when one of its words is the file's path from the repository root or, after a leading `cd <folder> &&`, its path from that folder. A *guard row* is a task row of kind `test` whose `Guard` cell holds text ([PRW-B8](plan-rows.spec.md)). The owner who reads a retry's findings, the author of a plan and the maintainers of the code gate depend on it. Part of the [overview](overview.spec.md); the unit is [code](code.spec.md).

## Depends on

- `code.spec.md`: the gate criterion `ts-code-without`, which carries every finding of this capability, and the reading of a command that ran no test (`ts-code-empty`)
- `plan-rows.spec.md`: the `Guard` cell of a test row (PRW-B8)
- `repository-commands.spec.md`: how one test file is run, which files are helpers, which folders hold the source and how its runner ends when a test failed, as a repository declares them (RCM-B12 to RCM-B15)
- `criterion-tests.spec.md`: what proving a criterion is (CRT-B1)
- `../../../tempergraph/docs/specs/command-run-overlay.spec.md`: the files laid over the base checkout and the reuse of a run made with them (CRO-B1, CRO-B5)
- `../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: what counts as a run's result (CHK-B12) and a run at the base that cannot start (CHK-B19)
- `../../../tempergraph/docs/specs/command-turns.spec.md`: a command that is given no turn (TRN-B7)
- `../../../tempergraph/docs/specs/criterion-selection.spec.md`: the status N/A of a criterion that a check decided (CSL-B5)

## Does not own

- How the code gate compares a verification command that fails at the gate with the run's base commit: `code.spec.md`
- The keys of `tempergraph.commands.json` that say how one test file is run, which files are helpers, which folders hold the source and how a runner ends when a test failed: `repository-commands.spec.md`
- The `Guard` column of a plan's task table and how the planning steps are told to fill it: `plan-rows.spec.md`
- That a criterion has a test that carries its id and is not skipped: `criterion-tests.spec.md`
- How the starts and seconds of a base run are counted for the run: `verification-commands.spec.md`
- What the judge of the code gate is handed and told about the `Base proof:` line: `judge-reading.spec.md`
- The laying of files over a base checkout, the base checkout's removal and the key of a stored run: `../../../tempergraph/docs/specs/command-run-overlay.spec.md`

## Behaviours

### PTB-B1 A proving test file is run at the base with the change's test-side files laid over it

WHEN the code check reads a plan that holds a proving test file ([CRT-B1](criterion-tests.spec.md)) with a command (PTB-B3) THE code check SHALL run that command at the run's base commit with each test-side file of the run's change that the workspace holds laid over the base ([CRO-B1](../../../tempergraph/docs/specs/command-run-overlay.spec.md)) and no other file of the workspace.

- GIVEN a change that adds a test file and edits a source file WHEN the file's base run starts THEN its checkout holds the added test file and the source file as the base commit has it
- GIVEN a change that adds a test file and edits a documentation file WHEN the base run starts THEN its checkout holds the documentation file as the base commit has it
- GIVEN a test-side file that the run added and a later commit of the run deleted WHEN the base run starts THEN the file is not laid and the run is not refused for it

### PTB-B2 A test-side file is a test file or a declared helper

WHEN the code check chooses the files of the run's change to lay over the base THE code check SHALL take each file inside a folder named `tests`, `test`, `__tests__`, `spec`, `specs_test` or `e2e`, each file named `test_*`, `*_test.*`, `*.test.*`, `*Test.*`, `*Tests.*`, `*.spec.ts`, `*.spec.tsx`, `*.spec.js` or `*.spec.jsx`, and each file the repository declares as a helper ([RCM-B13](repository-commands.spec.md)), and no other.

- GIVEN a change that adds `tests/helpers.py` and `src/util.py` WHEN the check chooses the files to lay THEN it takes `tests/helpers.py` and not `src/util.py`
- GIVEN a change that adds `web/src/a.test.js` and `web/src/a.js` WHEN the check chooses THEN it takes the first only
- GIVEN a repository that declares the folder `fixtures` as a helper and a change that adds `fixtures/data.json` WHEN the check chooses THEN it takes that file

### PTB-B3 The command of a proving test file is the declared one or the proof table's

WHEN the code check needs the command of a proving test file THE code check SHALL use the command that [RCM-B12](repository-commands.spec.md) gives for it or, when that gives none, the command of a row of the plan's proof table that has the file as its test and names it, and SHALL start no base run for a file with neither.

- GIVEN a repository that declares `python -m pytest` as a way to run one test file and the proof-table command `pytest tests/test_a.py` for `tests/test_a.py` WHEN the check needs the command THEN it is `python -m pytest tests/test_a.py`
- GIVEN a repository that declares nothing and the proof-table command `cd web && npm test -- src/a.test.js` for `web/src/a.test.js` WHEN the check needs the command THEN it is that command
- GIVEN a repository that declares nothing and the proof-table command `pytest` for `tests/test_a.py` WHEN the check needs the command THEN the file has none and no base run starts for it

### PTB-B4 A proving test file that passes without the change fails the check

WHEN the proving test file of a row passes without the change, the row is no guard row and the repository declares `python_path` ([RCM-B14](repository-commands.spec.md)) THE code check SHALL fail `ts-code-without` ([code](code.spec.md)), naming the file and each criterion the row proves, with the words "passes without the change", so that the code step retries.

- GIVEN a new test file that asserts nothing about the run's change WHEN its base run exits 0 THEN the check fails, naming the file and its criterion, with "passes without the change"
- GIVEN a new test file that imports a module the change adds WHEN its base run exits non-zero and its last lines name the missing module as an import error THEN the check fails nothing for the file and its evidence reports the file `not verified`, saying that it ended at an import error
- GIVEN a proving test file that the change edits without changing a test, with an empty `Guard` cell, whose base run exits 0 WHEN the check runs THEN it fails for the file

### PTB-B5 A guard row is not asked to fail at the base

WHEN the row of a proving test file is a guard row ([PRW-B8](plan-rows.spec.md)) THE code check SHALL make no finding about the file's base run for the criteria that row proves, whatever exit code the run holds.

- GIVEN a guard row whose file passes at the base WHEN the code check runs THEN it makes no finding about the file for that row
- GIVEN the same file named by a second row with an empty `Guard` cell that proves another criterion WHEN the code check runs THEN it fails for that criterion

### PTB-B6 The evidence lists each guard row with its criterion

WHEN the plan holds a guard row THE code check SHALL list in its evidence, as an exemption, the row's file, each criterion the row proves and the text of its `Guard` cell.

- GIVEN a guard row for `tests/test_a.py` that proves `AC 2` and whose `Guard` cell says `session refresh` WHEN the code check runs THEN its evidence lists `tests/test_a.py`, `AC 2` and `session refresh` as an exemption
- GIVEN a plan with no guard row WHEN the code check runs THEN its evidence lists no exemption

### PTB-B7 A base run that did not run to its end is not verified

WHEN the base run of a proving test file did not run to its end (it was refused or did not start, was given no turn, was killed at its limit or by a signal, or its program could not start) THE code check SHALL report the file `not verified` in its evidence, with the reason, whatever exit code the run holds.

- GIVEN a base run that cannot start because a path to lay names no file of the workspace, or because the run has no base commit ([CHK-B19](../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md)) WHEN the code check reads it THEN it reports the file `not verified` with the reason the run holds
- GIVEN a base run that waited for its turn until the bound and started nothing ([TRN-B7](../../../tempergraph/docs/specs/command-turns.spec.md)) WHEN the code check reads it THEN it reports the file `not verified`
- GIVEN a base run killed at its limit, one ended by a signal and one whose program is missing, so that it has no exit code WHEN the code check reads them THEN it reports each `not verified`, with its reason, whatever exit code each holds

### PTB-B8 A file that is not verified is left to the landing review

WHEN the `Base proof:` line (PTB-B21) counts a proving test file `not verified` THE code check SHALL leave the proof that it fails without the change to the landing review, the owner's review of the run before it is landed: it makes no finding for the file, a `maybe` finding included, and the line says that the proof is made at the landing review.

- GIVEN a plan with one file that is `not verified` and one that passes without the change WHEN the code check runs THEN it fails for the second file, makes no finding for the first, and the `Base proof:` line leaves the first to the landing review

### PTB-B9 A pass at the base without declared source folders is not verified

WHEN the proving test file of a row that is no guard row passes without the change and the repository declares no `python_path` THE code check SHALL report the file `not verified`, saying that the base run may have used the changed source.

- GIVEN a repository with no `python_path` and a base run that exits 0 WHEN the code check runs THEN its evidence says `not verified` and that the run may have used the changed source, and the check fails nothing for the file
- GIVEN a repository whose `python_path` is an empty list and the same base run WHEN the code check runs THEN it fails for the file as PTB-B4 says
- GIVEN a repository with no `python_path` and a base run that showed a test fail WHEN the code check runs THEN the check makes no finding about the file and its evidence reports it `fails without the change` and not `not verified`

### PTB-B10 A base run is reused when nothing it depends on changed

WHEN the code check asks for a base run whose command, base commit, Python path, laid files, with their bytes, and commits its words name are those of an earlier base run of the run's thread THE code check SHALL start no process for it and take the earlier run's result ([CRO-B5](../../../tempergraph/docs/specs/command-run-overlay.spec.md)).

- GIVEN a visit of the code gate that made a base run and a later visit with the same test-side files WHEN the code check runs THEN no process starts for the base run
- GIVEN the same two visits and a test-side file that changed between them WHEN the code check runs THEN a process starts for the base run
- GIVEN the same two visits and a source file that changed between them, with no test-side file changed WHEN the code check runs THEN no process starts for the base run

### PTB-B11 The evidence names each base run as run, reused or not run

WHEN the code check has asked for the base run of a proving test file THE code check SHALL name the file in its evidence with `run` for a base run it started, `reused` for one it took from an earlier run and `not run` for one that did not start.

- GIVEN a base run that the check started WHEN the evidence is read THEN it names the file with `run`
- GIVEN the same file at a later visit with nothing changed WHEN the evidence is read THEN it names the file with `reused`
- GIVEN a base run that was refused WHEN the evidence is read THEN it names the file with `not run`

### PTB-B12 A run with no base run to make grades the criterion not applicable

WHEN the run is on the quick lane, the plan has no row of kind `test`, or no proving test file has a command THE code check SHALL grade `ts-code-without` not applicable and give the reason ([CSL-B5](../../../tempergraph/docs/specs/criterion-selection.spec.md)).

- GIVEN a repository that declares no way to run one test file and a proof table whose commands name no test file WHEN the code check runs THEN `ts-code-without` is not applicable, with the reason that no command runs one test file, and every other criterion gets the findings it gets without it
- GIVEN a run on the quick lane WHEN the code check runs THEN `ts-code-without` is not applicable, with the reason that the run is on the quick lane
- GIVEN a plan whose rows are of kind `code` and `docs` only WHEN the code check runs THEN `ts-code-without` is not applicable, with the reason that the plan has no test row

### PTB-B13 A base run that ran no test is not verified

WHEN the base run of a proving test file ran to its end, ran no test and PTB-B14 does not apply to it THE code check SHALL report the file `not verified`, saying that it ran no test, whatever exit code the run holds and whatever the repository declares for its runner.

- GIVEN a base run that exits 5 and whose last lines say that no tests ran, or one that exits 4 with a usage line WHEN the code check reads it THEN it reports the file `not verified`, saying that it ran no test
- GIVEN a base run that exits 0 and whose last lines say that no tests ran WHEN the code check reads it THEN it reports the file `not verified` and not `passes without the change`

### PTB-B14 A base run that ended at an import error is not verified

WHEN the base run of a proving test file ran to its end with a non-zero exit code and its last lines name an import error (the word `ImportError`, `ModuleNotFoundError` or `Cannot find module`) THE code check SHALL report the file `not verified`, saying that it ended at an import error, whatever the repository declares for its runner and whether or not a test also failed.

- GIVEN a new test file that imports a module the change adds and a base run whose last lines name `ModuleNotFoundError` WHEN the code check reads it THEN it reports the file `not verified`, saying that it ended at an import error, and fails nothing for it
- GIVEN a test file that uses a helper the repository does not declare ([RCM-B13](repository-commands.spec.md)) and a base run whose last lines name `ImportError` WHEN the code check reads it THEN it reports the file `not verified` in the same words
- GIVEN a base run that exits 1 on a failed assertion and whose last lines name no import error WHEN the code check reads it THEN this behaviour does not apply to it

### PTB-B15 A plan's command with an argument that is not the file is not verified

WHEN the command that PTB-B3 takes from the plan's proof table for a proving test file has, after the command the repository declares that it starts with, a word other than the file's path (written from the folder a leading `cd` names, a folder that holds the file) and other than a lone `--` before that path THE code check SHALL start no base run for the file and report it `not verified`, saying that the plan's command carries an argument that is not the file.

- GIVEN a repository that declares `pytest` and declares no command for one test file, and the proof-table command `pytest -k session tests/test_a.py` for `tests/test_a.py` WHEN the code check needs the command THEN no base run starts and the file is `not verified`, saying that the plan's command carries an argument that is not the file
- GIVEN the same repository and the proof-table command `pytest tests/test_a.py tests/test_b.py`, where the change adds `tests/test_b.py` WHEN the code check needs the command THEN no base run starts and the file is `not verified` in the same words
- GIVEN the same repository and the proof-table command `cd other && pytest tests/test_a.py` for `tests/test_a.py`, where `other/tests/test_a.py` exists at the base WHEN the code check needs the command THEN no base run starts and the file is `not verified` in the same words, as that path from that folder is another file
- GIVEN a repository that declares `npm test` and the proof-table command `cd web && npm test -- src/a.test.js` for `web/src/a.test.js` WHEN the code check needs the command THEN the base run starts with that command

### PTB-B16 A repository with no declared source folders is told once that a base run sees its environment's source

WHEN the code check asks for a base run in a repository that declares no `python_path` ([RCM-B14](repository-commands.spec.md)) THE code check SHALL state once in its evidence, whatever the number of base runs, "A base run sees whatever source its command's environment gives it."

- GIVEN a repository with no `python_path` and two proving test files WHEN the code check asks for their base runs THEN its evidence holds the sentence once
- GIVEN a repository whose `python_path` is an empty list WHEN the code check asks for a base run THEN its evidence does not hold the sentence

### PTB-B17 The evidence says how each base run ended and what it showed

WHEN the code check has asked for the base run of a proving test file that has a command THE code check SHALL say, in the file's evidence line, the declared command of the run, the number of files laid over the base, its exit code (`none` when it did not start), whether tests ran (`yes`, `no` or `not shown`) and its verdict (`fails without the change`, `passes without the change` or `not verified` with its reason), and no argument beyond that command and no text of the run's output.

- GIVEN a base run made with the declared command `python -m pytest`, three files laid over, exit code 1 and a count of one failed test WHEN the evidence is read THEN the file's line holds `python -m pytest`, three files, exit 1, tests ran `yes` and `fails without the change`
- GIVEN a base run that exits 5 and says that no tests ran, made with the proof-table command `pytest tests/test_a.py` WHEN the evidence is read THEN the file's line holds `pytest`, exit 5, tests ran `no` and `not verified` with the reason that it ran no test, and holds no line of the run's output

### PTB-B18 A failed verification command starts no base run

WHEN a verification command of the plan fails in the code check, whatever the reason and a command judged environmental included, THE code check SHALL grade `ts-code-without` not applicable, with the reason that a verification command failed ([CSL-B5](../../../tempergraph/docs/specs/criterion-selection.spec.md)), so that it starts no base run of a proving test file in that check.

- GIVEN a verification command that exits 1 at the gate and a proving test file that has a command WHEN the code check runs THEN no process starts for the file's base run and `ts-code-without` is not applicable, with the reason that a verification command failed
- GIVEN a verification command that fails with the same exit code at the run's base commit, so that the check judges it environmental, and the same proving test file WHEN the code check runs THEN no base run of the file starts and `ts-code-without` is not applicable
- GIVEN the plan of the first scenario at a later visit in which every verification command exits 0 WHEN the code check runs THEN its base runs are made or reused as PTB-B10 says

### PTB-B19 A file fails without the change when a test ran and failed

WHEN the base run of a proving test file ran to its end, showed a test fail and neither PTB-B13 nor PTB-B14 applies to it THE code check SHALL report the file `fails without the change`.

- GIVEN a repository that declares no reading for the file's command and a base run that exits 1 and whose last lines state `1 failed, 2 passed` WHEN the code check reads it THEN it reports the file `fails without the change`
- GIVEN a repository that declares exit code 1 for the file's command ([RCM-B15](repository-commands.spec.md)) and a base run that exits 1 WHEN the code check reads it THEN it reports the file `fails without the change`
- GIVEN a base run that exits 1, states `1 failed` and names `ModuleNotFoundError` in its last lines WHEN the code check reads it THEN it does not report the file `fails without the change`, as PTB-B14 says

### PTB-B20 A failing run that shows no failed test is not verified

WHEN the base run of a proving test file ran to its end with a non-zero exit code, showed no test fail and neither PTB-B13 nor PTB-B14 applies to it THE code check SHALL report the file `not verified`, saying that nothing shows a test ran.

- GIVEN a repository that declares no reading for the file's command and a base run that exits 1 whose last lines state no count of failed tests, only `1 error` WHEN the code check reads it THEN it reports the file `not verified`, saying that nothing shows a test ran, and fails nothing for it
- GIVEN a repository that declares exit code 1 for the file's command and a base run that exits 3 whose last lines state `1 failed` WHEN the code check reads it THEN it reports the file `not verified` in the same words

### PTB-B21 The evidence counts the proof of all files in one line

WHEN the code check asks for base runs THE code check SHALL put in its evidence one line that begins `Base proof:` and gives the number of proving test files that fail without the change, that pass without it and that are not verified, counting once, by its verdict, each file that a row with an empty `Guard` cell proves, and then name each file not verified with its reason.

- GIVEN three such files whose base runs show a test fail, a pass without the change and no test run, and a fourth that has no command WHEN the code check runs THEN its evidence holds `Base proof: 1 fail without the change, 1 pass, 2 not verified` and names the third and the fourth, each with its reason
- GIVEN a file that only a guard row proves WHEN the code check runs THEN no count holds it and the evidence lists it as an exemption (PTB-B6)
- GIVEN a later visit that takes every base run from the earlier visit (PTB-B10) WHEN the code check runs THEN its counts are those of the earlier visit

## Acceptance criteria

- PTB-AC1 (PTB-B1): In a fixture run of the code gate whose change adds a test file and a declared helper file, edits a source file and a documentation file and deletes a test-side file that it had added, the base run of the proving test file starts in a checkout that holds the added test file and the helper file, holds the source file and the documentation file as the base commit has them, and is refused for no deleted file
- PTB-AC2 (PTB-B2): The files taken from a fixture change that adds `tests/helpers.py`, `src/util.py`, `web/src/a.test.js`, `web/src/a.js` and a file inside a declared helper folder are `tests/helpers.py`, `web/src/a.test.js` and that file, and no other
- PTB-AC3 (PTB-B3): In fixture runs the base run of `tests/test_a.py` uses the declared command with the file's path as its last word when the repository declares one, uses the proof-table command that names the file when it declares none, and starts none when the proof-table command names no file
- PTB-AC4 (PTB-B4, PTB-B8): A fixture change whose new test file asserts nothing about it fails `ts-code-without`, naming the file and its criterion with the words "passes without the change"; a fixture change whose new test file imports a module the change adds passes `ts-code-without` on the first visit with no finding for the file, reports the file `not verified`, saying that it ended at an import error, and says in its `Base proof:` line that the proof of the file is made at the landing review, so that the judge's input holds that line and no finding that asks for a base proof; and a proving test file whose only change leaves its tests as the base has them, with an empty `Guard` cell, fails it when its base run exits 0
- PTB-AC5 (PTB-B5, PTB-B6): A fixture plan with a guard row whose file passes at the base gets no finding for that row and lists the file, the criterion and the text of the `Guard` cell as an exemption in the evidence, the same file named by an unmarked row that proves another criterion fails for that criterion, and a plan with no guard row lists no exemption
- PTB-AC6 (PTB-B7, PTB-B8): In fixture runs a base run that is refused, one killed at its limit, one ended by a signal, one whose program is missing and one given no turn are each reported `not verified` with a reason in the evidence and draw no finding, while a file beside them in the same plan that passes without the change fails the check
- PTB-AC7 (PTB-B9): In a fixture run whose repository declares no `python_path`, a base run that exits 0 is reported `not verified` with the evidence that it may have used the changed source and draws no failing finding, a base run that showed a test fail draws no finding and is reported `fails without the change`, not `not verified`, and with `python_path` declared, even as an empty list, a base run that exits 0 fails the check as PTB-B4 says
- PTB-AC8 (PTB-B10, PTB-B11): In a fixture run whose code gate is visited twice with the same test-side files, the first visit names the proving test file with `run` and the second with `reused` and starts no process for its base run; a test-side file changed between the visits starts a process, a source file changed between them starts none, and a refused base run is named `not run`
- PTB-AC9 (PTB-B12): A fixture run on the quick lane, one whose plan has no row of kind `test` and one whose repository gives no command for any proving test file each grade `ts-code-without` not applicable with the reason, and in each the other criteria have the findings they have when no base run is asked for
- PTB-AC10 (PTB-B13, PTB-B14): In fixture runs of the code gate a base run that exits 5 and says that no tests ran, one that exits 4 with a usage line and one that exits 0 and says that no tests ran are each reported `not verified`, saying that it ran no test; a base run whose last lines name an import error, for a module the change adds and for a helper the repository does not declare, is reported `not verified`, saying that it ended at an import error; and none of the four draws a failing finding
- PTB-AC11 (PTB-B19, PTB-B20): In fixture runs a base run that exits 1 with a count of failed tests, and one whose exit code meets the reading its command declares, are reported `fails without the change` and draw no finding; a base run that exits non-zero and shows no failed test, with or without a declared reading, is reported `not verified`, saying that nothing shows a test ran, and draws no failing finding
- PTB-AC12 (PTB-B15): In fixture runs a proof-table command that adds `-k` before the file, one that adds the path of a second file and one that runs in a folder that does not hold the file, start no base run and the file is reported `not verified`, saying that the plan's command carries an argument that is not the file; a repository that declares a command for one test file has that command run; and a proof-table command whose only other word is a lone `--` before the file's path starts its base run
- PTB-AC13 (PTB-B16, PTB-B17): The evidence of a fixture run gives, for each proving test file that has a command, its declared command, the number of files laid over, its exit code, whether tests ran and its verdict, and holds no argument of the run and no line of its output; it holds the sentence about the source a command's environment gives once for a repository with no `python_path` and not for one that declares it, even as an empty list
- PTB-AC14 (PTB-B21): The evidence of a fixture run holds one `Base proof:` line whose counts of files that fail without the change, pass and are not verified are those of the files' verdicts, with a file that has no command counted as not verified and a file that only a guard row proves counted in none, names each file not verified with its reason, and holds the same counts at a later visit that reuses every base run
- PTB-AC15 (PTB-B18): A fixture run of the code gate with a verification command that exits non-zero, and one with a command that fails with the same exit code at the base commit, each start no process for the base run of a proving test file and grade `ts-code-without` not applicable with the reason that a verification command failed, and the same plan at a later visit whose commands exit 0 makes or reuses its base runs
