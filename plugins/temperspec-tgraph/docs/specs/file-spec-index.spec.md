# File-to-spec index

## Purpose

The file-to-spec index tells a check which specs own a file that a run touches, which tests pin the file and which specs depend on its owners, so that a gate can check a plan or a change against the specs of the files it changes and not only against the specs a step chose to name. A spec *owns* a file when a task row of the plan names the file with an id the spec defines, or when a test that carries an id the spec defines reads the file; a test *carries* an id as [CRT-B1](criterion-tests.spec.md) states. A test *reads* a file when its text names the file by path or, for a Python file, by its module name. A *dependent spec* of a file names one of the file's owners under `## Depends on`, which is the "used by" of the capability list (CAPL-B4). A spec *names* a file when the text of one of its behaviours or scenarios holds the file's path from the repository root or from the folder that holds the spec's `docs` folder, or, for a Python file, its module name as FSI-B3 reads it, and *names an identifier*, the name of a function, a class or a method that a source file defines, when a code span of that text holds the name. A run *touches* a file when it is a changed source file ([JRD-B1](judge-reading.spec.md)), and an identifier when its definition in a changed source file has a line that the run added or removed. The index is one shared reading for every check that needs it: the plan check's verification list ([verification list](verification-list.spec.md)), the plan judge's architecture evidence (ABH-B23) and the code check's lead below. The plan step, the code step and the owner who reads a gate's evidence depend on it. Part of the [overview](overview.spec.md), where its criterion is `ts-code-covered`.

## Depends on

- `criterion-tests.spec.md`: what makes a test carry a criterion's id (CRT-B1)
- `capability-list.spec.md`: the specs that name a spec under `Depends on` (CAPL-B4)
- `plan-rows.spec.md`: the task row, its file and its cells (PRW-B1)
- `judge-reading.spec.md`: the changed source files of a run (JRD-B1)

## Does not own

- What the code gate's judge is told to do with the statement of a related spec: `judge-places.spec.md`
- What the plan check asks of the verification list: `verification-list.spec.md`
- What the plan judge does with the architecture of the files a plan changes: `architectural-behaviours.spec.md`
- Which spec edits are collateral (`ts-collateral`): `overview.spec.md`

## Behaviours

### FSI-B1 The index is computed when a check reads it

WHEN a check of the workflow reads the specs of a file THE workflow SHALL compute the file-to-spec index at that check from the repository's specs, the plan's task rows and the ids its test files carry, and write it to no file.

- GIVEN a run whose plan check and code check both read the index WHEN the run ends THEN no file of the repository holds the index and no spec holds a line the steps did not write
- GIVEN a spec a step edits after the plan check WHEN the code check reads the index THEN it reads the spec as edited

### FSI-B2 A plan row makes the specs of its ids owners of its file

WHEN a task row of the plan names a file and its Proves cell, or the `Spec ids` cell of a requirement it names, holds an id that a spec defines THE index SHALL list that spec as an owner of the file, through the row (PRW-B1).

- GIVEN a code row for `src/a.py` that names R1, whose Spec ids cell holds an id that `a.spec.md` defines WHEN the index is read for `src/a.py` THEN `a.spec.md` owns it through the row
- GIVEN a row whose cells and requirements hold no id that a spec defines WHEN the index is read for its file THEN the row makes no owner

### FSI-B3 A test that names a file reads it

WHEN a test file names a file by its path from the repository root, by its path from the folder that holds the test's own test folder, or, for a Python file, by its module name from the folder above its package THE index SHALL list the test as a reader of the file.

- GIVEN `tests/test_config.py` that holds `from tool.config import load` and a file `src/tool/config.py` WHEN the index is read for the file THEN the test is its reader
- GIVEN `pkg/tests/test_a.py` that holds `"outcome.json"` and a file `pkg/outcome.json` WHEN the index is read for the file THEN the test is its reader
- GIVEN a test that names neither the file's path nor its module WHEN the index is read for the file THEN the test is no reader of it

### FSI-B4 The specs whose ids a reader carries own the file

WHEN a test that reads a file, or the file itself when it is a test, carries an id that a spec defines (CRT-B1) and lies below the folder that holds that spec's `docs` folder THE index SHALL list that spec as an owner of the file, through that test.

- GIVEN `src/a.py` read by `tests/test_a.py`, which carries an id that `a.spec.md` defines WHEN the index is read for `src/a.py` THEN `a.spec.md` owns it through `tests/test_a.py`
- GIVEN a reader that carries no id any spec defines, or only an id of a spec whose `docs` folder lies in another component WHEN the index is read THEN the reader makes no owner

### FSI-B5 A test over the spec files tests the form of each spec below its folder

WHEN a test file holds a file pattern over spec files (a pattern ending `*.spec.md`) and lies under the folder that holds a spec's `docs` folder THE index SHALL list the test as a test of that spec's form.

- GIVEN `pkg/docs/specs/a.spec.md` and `pkg/tests/test_budget.py` that globs `"*.spec.md"` WHEN the index is read for the spec THEN the test is a test of its form
- GIVEN the same test and a spec `other/docs/specs/b.spec.md` WHEN the index is read for that spec THEN the test is no test of its form

### FSI-B6 A dependent spec is read-only context

WHEN a spec names an owner of a file under its `## Depends on` (CAPL-B4) THE index SHALL list it as a dependent spec of the file, which a check gives a judge as context to read and names in no finding as a spec to edit.

- GIVEN `b.spec.md` whose Depends on names `a.spec.md`, the owner of `src/a.py` WHEN the index is read for `src/a.py` THEN `b.spec.md` is a dependent spec of the file, marked read-only in the evidence
- GIVEN a spec that names no owner of the file under Depends on WHEN the index is read THEN it is no dependent spec of the file

### FSI-B7 The related specs of a gate include the specs that depend on an edited spec

WHEN a gate's evidence lists the related specs of the specs a run edited THE check SHALL list each spec that names an edited spec under `## Depends on`, beside the specs an edited spec links and the specs the plan names, except the specs that FSI-B12 counts as left out.

- GIVEN an edited `a.spec.md` and an unedited `b.spec.md` whose Depends on names it WHEN the code check runs THEN its evidence lists `b.spec.md` among the related specs
- GIVEN an unedited spec whose Depends on names no edited spec and that no edited spec links WHEN the code check runs THEN it is not among the related specs

### FSI-B8 A check hands on only the entries of the files the run touches

WHEN a check gives a judge entries of the index THE check SHALL give the entries of the files the plan's task rows name or the run changed, and no other entry.

- GIVEN a repository with the files `src/a.py` and `src/b.py`, each owned by a spec, and a plan whose rows name `src/a.py` only WHEN the plan check runs THEN its evidence holds the entry of `src/a.py` and none of `src/b.py`

### FSI-B9 A changed file that an untouched spec's test reads is a lead

WHEN a file the run changed, other than a test or a document, has an owner through a test, and the run did not touch that spec (it did not edit it, the plan's front matter does not name it and no cell of the plan's rows or requirements names an id it defines) THE code check SHALL report a `maybe` finding of `ts-code-covered` that names the spec, the file and the test, for the first 8 such pairs of a file and a spec in the order of the changed paths, and fail nothing for it.

- GIVEN a changed `src/a.py` read by `tests/test_a.py`, which carries an id of `other.spec.md`, a spec the run did not touch WHEN the code check runs THEN a `maybe` finding names `other.spec.md`, `src/a.py` and `tests/test_a.py`, and no failure follows from it
- GIVEN the same file and a plan whose front matter names `other.spec.md`, or a changed file that no test reads WHEN the code check runs THEN it reports no lead for the file
- GIVEN changed files that make 9 pairs of a file and a spec the run did not touch WHEN the code check runs THEN it reports 8 findings, those of the first 8 pairs in the order of the changed paths, and fails nothing

### FSI-B10 The outcome check counts the collateral spec edits

WHEN the outcome check runs THE check SHALL record the number of specs it reports under `ts-collateral` as the fact `collateral-edits`.

- GIVEN a run that edited two specs, one with no change to a behaviour or a criterion WHEN the outcome check runs THEN the fact `collateral-edits` is `1`
- GIVEN a run that edited no spec WHEN the outcome check runs THEN the fact `collateral-edits` is `0`

### FSI-B11 Each related spec has a statement of what it names

WHEN the code check lists a related spec in its evidence THE check SHALL give a statement for that spec: either the ids of the behaviours, and the lines of the spec, that name a file, a module or an identifier the run touched, or, when no behaviour or scenario of the spec names one and the check decided every changed file, that the spec names none, with the numbers of touched files, modules and identifiers and of behaviours it searched, or, when the check could not decide, that it could not, and why. An identifier is touched when a function, method or class has a line the run added or removed inside its range, in the old or the new text (a body-only edit, an edit inside a method with its class, a removed body line and a new definition all count). The check cannot decide a changed source file in a language it does not parse, a Python file that does not parse or cannot be compared with its base, a Python file beyond the 200 it parses, or a spec it cannot read.

- GIVEN a related spec whose behaviour `X-B3` holds, on its line 41, the path of a changed source file ([JRD-B1](judge-reading.spec.md)) WHEN the code check lists the spec THEN its statement gives `X-B3` and line 41
- GIVEN a related spec whose behaviour holds in a code span the name of a function that a changed source file defines, with a line of the definition that the run added WHEN the code check lists the spec THEN its statement gives the id of that behaviour and the line
- GIVEN a related spec none of whose behaviours or scenarios names a touched file, module or identifier WHEN the code check lists the spec THEN its statement says that it names none and gives the numbers of touched files, modules and identifiers and of behaviours it searched
- GIVEN a behaviour whose code span names a function that the run changed only inside its body, or a method that the run changed with its class named too WHEN the code check lists the spec THEN its statement gives that behaviour, and a function with only a removed body line counts the same
- GIVEN a changed source file in a language the check does not parse, or a Python file with a syntax error, and a related spec that names no touched file, module or decided identifier WHEN the code check lists the spec THEN its statement says that the check could not decide and never that the spec names none, and the spec is a place that a reader or the judge reads

### FSI-B12 The evidence says how many related specs it left out

WHEN the evidence of the code check lists fewer related specs than the check found for the change THE check SHALL say in the evidence how many related specs it left out.

- GIVEN a change with 9 related specs and evidence that lists 6 WHEN the code check runs THEN the evidence says that 3 were left out
- GIVEN a change with 9 related specs and evidence that lists all 9 WHEN the code check runs THEN the evidence says nothing of related specs left out
- GIVEN a run that edited no spec and a plan that names 8 specs, of which the evidence lists 5 WHEN the code check runs THEN the evidence says that 3 were left out

### FSI-B13 A long statement keeps every behaviour and counts its names

WHEN the statement of a related spec, with the touched names of the behaviours it lists, would be longer than 4,000 characters THE check SHALL give the id and the lines of every behaviour it lists and, in place of their touched names, the number of different touched names followed by the word `names`.

- GIVEN a related spec whose 3 behaviours name the changed file `src/a.py` WHEN the code check lists the spec THEN its statement gives each id, its lines and `src/a.py`, and no number of names
- GIVEN a related spec whose behaviours name the changed file `src/a.py` and a function the run touched, so many that the statement with those names would be longer than 4,000 characters WHEN the code check lists the spec THEN its statement gives the id and the lines of every one of those behaviours, no touched name and the number 2 followed by `names`

## Acceptance criteria

- FSI-AC1 (FSI-B1): A plan check that reads the index on a fixture repository leaves the repository's files as it found them, and a check after a spec is edited reads the spec as edited
- FSI-AC2 (FSI-B2): The index of a fixture plan lists the spec that defines an id of a row's Proves cell or of its requirement's Spec ids cell as an owner of the row's file through the row, and a row with no such id makes no owner
- FSI-AC3 (FSI-B3): The index lists a fixture test as a reader of a Python file whose module it imports and of a file whose path from the test's project folder it names, and lists no reader for a test that names neither
- FSI-AC4 (FSI-B4): The index lists the spec of an id that a reader carries as an owner of the file through that reader, and a reader that carries no id, or only an id of a spec of another component, makes no owner
- FSI-AC5 (FSI-B5): A fixture test that globs `*.spec.md` is a test of the form of a spec below the folder that holds its `docs` folder, and of no spec of another folder
- FSI-AC6 (FSI-B6): A spec whose Depends on names an owner of a file is a dependent spec of the file and is marked read-only in the evidence, and a spec that names no owner is not
- FSI-AC7 (FSI-B7): A gate's related specs list an unedited spec whose Depends on names an edited spec, and not a spec that neither names nor is linked by an edited spec
- FSI-AC8 (FSI-B8): The plan check's evidence holds the index entry of a file the plan's rows name and none of a file they do not name
- FSI-AC9 (FSI-B9): The code check reports a `maybe` finding of `ts-code-covered` naming the spec, the file and the test for a changed file that a test of an untouched spec reads, fails nothing for it, reports at most 8 for a run and none when the plan names the spec or no test reads the file
- FSI-AC10 (FSI-B10): The outcome check's fact `collateral-edits` holds the number of specs reported under `ts-collateral`, and `0` for a run that edited no spec
- FSI-AC11 (FSI-B11): In a fixture run of the package through its public run entry, a change whose related specs include one that names a changed source file and one that names none gives the judge's input a statement for each: for the first, the ids of the behaviours and the lines of the spec that name the file, and for the second, that it names none, with the numbers of touched files, modules and identifiers and of behaviours searched
- FSI-AC12 (FSI-B12): The evidence of the code check of a fixture change says how many related specs it left out when it lists fewer than the check found, says nothing of related specs left out when it lists all it found, and says the same of the specs the plan names when the run edited no spec
- FSI-AC13 (FSI-B13): The statement of a fixture related spec whose touched names would make it longer than 4,000 characters gives the id and the lines of every behaviour it lists and, in place of the names, the number of different touched names followed by `names`, and the statement of a fixture related spec within 4,000 characters gives the touched names of each behaviour and no number of names
