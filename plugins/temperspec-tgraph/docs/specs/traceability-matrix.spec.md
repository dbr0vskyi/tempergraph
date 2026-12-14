# Traceability matrix

## Purpose

What the gates read to tell which test proves a criterion: a table that a check builds from the tests the repository's own collection lists. The checks that build it are the phase check (`ts-phs-proof`), the code check (`ts-code-proof`) and the outcome check (`ts-traced`), each for the criteria it *asks a test of*: the phase check and the code check ask one for each criterion that a test row of the plan proves, the outcome check for each criterion the run added or reworded in a spec and each criterion that proves a behaviour the run changed. For each such criterion the matrix names the behaviours it belongs to, each collected test that carries it, and what the check read of how the test enters the code. The *collection* of a repository is the tests listed by the lines that its declared collection commands print ([RCM-B10](repository-commands.spec.md), [RCM-B11](repository-commands.spec.md)); a test is *collected* when the collection lists it; the collection *can be read* when the repository declares at least one collection command, every declared command is run and finishes with exit code 0, and the lines they print list at least one test. A *criterion*, a test that *carries* or *proves* it, a *lead* and a *public entry point* are as [criterion tests](criterion-tests.spec.md) defines them. A test is *around the entry* when it is a lead and has *no lead found* when it is not; neither says whether the test starts at a public entry point, which only the code judge reads. The owner who reads a run, the maintainers of the gates and the code judge depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `criterion-tests.spec.md`: what carrying and proving a criterion is, and the leads a test can be (CRT-B5, CRT-B6)
- `repository-commands.spec.md`: the commands a repository declares to print its tests and the lines they print (RCM-B10, RCM-B11)

## Does not own

- Whether a test starts at a public entry point, which the code judge reads: `criterion-tests.spec.md`
- Which commands a run may use and how a refused command is reported: `repository-commands.spec.md`

## Behaviours

### TRM-B1 The matrix has a row for each collected test that carries a criterion

WHEN the phase check, the code check or the outcome check runs and the collection can be read THE check SHALL build a matrix with one row for each pair of a criterion it asks a test of and a collected test that carries the criterion, holding the criterion, the behaviours it belongs to, the test with its file, and how the test enters the code.

- GIVEN the spec criterion `CRT-AC1`, which names `CRT-B1`, and two collected tests whose names hold `CRT-AC1` WHEN the code check builds the matrix THEN it holds two rows, each with `CRT-AC1`, `CRT-B1`, the test and its file
- GIVEN a function that holds `CRT-AC1` in its name and that the collection does not list WHEN the code check builds the matrix THEN no row names that function
- GIVEN a criterion that no collected test carries WHEN the code check builds the matrix THEN the matrix has no row for it

### TRM-B2 A skipped test is marked

WHEN a collected test that carries a criterion has, on it or in the lines directly above it, a mark that skips it or expects it to fail THE check SHALL mark that test's row skipped.

- GIVEN a collected test with a skip mark above its name and `CRT-AC1` in its name WHEN the matrix is built THEN its row is marked skipped
- GIVEN the same test without the mark WHEN the matrix is built THEN its row is not marked skipped
- GIVEN a collected test with `CRT-AC1` in its name and a mark that expects it to fail WHEN the matrix is built THEN its row is marked skipped

### TRM-B3 A row names the behaviours of its criterion

WHEN a row names a criterion of a spec THE check SHALL give as the row's behaviours the ids in the brackets of that criterion in its spec, and none for a criterion of the task.

- GIVEN the criterion `CRT-AC15 (CRT-B5, CRT-B6)` of a spec WHEN a row names it THEN the row's behaviours are `CRT-B5` and `CRT-B6`
- GIVEN a plan test row that proves `AC 2` of the task WHEN a row names `AC 2` THEN the row's behaviours are none

### TRM-B4 A test that is a lead enters around the entry

WHEN the test of a row is a lead ([CRT-B5](criterion-tests.spec.md), [CRT-B6](criterion-tests.spec.md)) THE check SHALL give the row's entry as `around the entry` and name the replaced name or the file that makes the test a lead.

- GIVEN a collected test that the change adds and that patches a function `parse` which a source file of the change defines WHEN the matrix is built THEN its row's entry is `around the entry` and names `parse`
- GIVEN a collected test that the change adds, that writes `log.jsonl` by hand and that calls no function of the source file that writes it WHEN the matrix is built THEN its row's entry is `around the entry` and names `log.jsonl`

### TRM-B5 A test that is no lead has no lead found

WHEN the test of a row is no lead THE check SHALL give the row's entry as `no lead found`, which says only that neither CRT-B5 nor CRT-B6 reads a lead in the test.

- GIVEN a collected test that patches only a clock which no source file of the change defines WHEN the matrix is built THEN its row's entry is `no lead found`
- GIVEN a collected test that the change did not add or edit and that patches `parse` WHEN the matrix is built THEN its row's entry is `no lead found`
- GIVEN a matrix of any rows WHEN a person reads its entry column THEN no entry says that a test starts at a public entry point

### TRM-B6 A criterion is proved only by a row that is not skipped

WHEN a check builds the matrix THE check SHALL count a criterion as proved, in the tree it checks, only when a row of the matrix lists a test for it and the row is not marked skipped.

- GIVEN a repository whose collection can be read, a test row of the plan that proves `CRT-AC1`, and a source file that holds `CRT-AC1` in a comment but no collected test that carries it WHEN the code check runs THEN it fails, naming `CRT-AC1`
- GIVEN the same plan and a collected test in the row's file that is not skipped and whose name holds `CRT-AC1` WHEN the phase check or the code check runs THEN it makes no finding about `CRT-AC1`
- GIVEN a criterion that the run added to a spec and whose id only a comment of a file the collection does not list holds WHEN the outcome check runs THEN `ts-traced` fails, naming the criterion

### TRM-B7 A collection that cannot be read gives no matrix

WHEN the collection cannot be read THE check SHALL build no matrix.

- GIVEN a repository whose `tempergraph.commands.json` lists no `collect_commands` WHEN the code check runs THEN it builds no matrix and reads the row's test file for the criterion's id as [CRT-B1](criterion-tests.spec.md) says
- GIVEN a repository whose collection command exits with code 2 WHEN the code check runs THEN it builds no matrix and reads the row's test file for the criterion's id as CRT-B1 says
- GIVEN a collection command whose output holds no line of the form that [RCM-B11](repository-commands.spec.md) reads WHEN the code check runs THEN it builds no matrix

### TRM-B8 A run on the quick lane builds no matrix

WHEN a run is on the quick lane THE check SHALL run no collection command and build no matrix, whatever its repository declares.

- GIVEN a quick-lane run whose triage note's `Tests` line names `tests/test_a.py` and a repository that declares a collection command WHEN the code check runs THEN it runs no collection command, builds no matrix, reads the id of each criterion in that test file as CRT-B1 says, and says in its evidence that the run is on the quick lane
- GIVEN the same run WHEN the outcome check runs THEN it builds no matrix and `ts-traced` asks that a test of the workspace that is not skipped name each criterion it asks a test of

### TRM-B9 The evidence says whether a matrix was built

WHEN the phase check, the code check or the outcome check ends THE check SHALL state in its check evidence that the matrix was built, with where to read it, or that it was not built, with the reason.

- GIVEN a repository whose collection can be read WHEN the code check ends THEN its evidence says that the matrix was built and where to read it
- GIVEN a repository that declares no collection command WHEN the code check ends THEN its evidence says that the matrix was not built because no collection command is declared
- GIVEN a collection command that exits with code 2 WHEN the code check ends THEN its evidence says that the matrix was not built and that the command exited with code 2

### TRM-B10 The matrix is a document of the run that a person can read

WHEN the check builds the matrix THE check SHALL write it as a table in a text document of the run, with a column for the criterion, one for its behaviours, one for the test with its file and one for the entry.

- GIVEN a collection that lists two tests that carry `CRT-AC1` WHEN the code check builds the matrix THEN the document holds a table with the columns criterion, behaviours, test and entry, and two rows for `CRT-AC1`
- GIVEN a code check that builds the matrix a second time on a changed tree WHEN a person reads the document THEN its rows are those of the second build

### TRM-B11 The matrix document is no change of the run

WHEN the check writes the matrix document THE run SHALL keep the document out of its commits and out of the changed paths that its checks and its check evidence list.

- GIVEN a run whose code check wrote the matrix document WHEN the checks that read the run's commits and changed paths run THEN none of them names the document
- GIVEN the same run WHEN the code check's evidence lists the changed paths THEN the document is not among them

### TRM-B12 Only the check writes the matrix

WHEN a step of the run has written a file at the place of the matrix document THE check SHALL read no row of that file.

- GIVEN a step that wrote a matrix document with a row for `CRT-AC1` and a collection that lists no test that carries `CRT-AC1` WHEN the code check runs THEN it fails, naming `CRT-AC1`

### TRM-B13 The seconds spent on the matrix are recorded for the run

WHEN a check runs the collection commands or builds the matrix THE check SHALL record the seconds it spent in the run's record of the time spent on the matrix, a collection that could not be read included.

- GIVEN a run whose phase check spent 2 seconds and whose code check spent 3 seconds on the matrix WHEN a person reads the run's record of the matrix time THEN it holds the 2 and the 3 seconds and a total of 5 seconds
- GIVEN a collection command that ran for 4 seconds and exited with code 2 WHEN the check ends THEN the 4 seconds are in the run's total

## Acceptance criteria

- TRM-AC1 (TRM-B1): In a stand-in run whose repository declares a collection command that lists two tests that carry `CRT-AC1`, the code check's matrix holds two rows for `CRT-AC1`, each with its behaviours, the test with its file and the entry, and holds no row for a function whose name holds the id and which the collection does not list
- TRM-AC2 (TRM-B2): In the same run, the row of a test with a skip mark above its name and the row of a test with a mark that expects it to fail are marked skipped, and the row of a test with neither mark is not
- TRM-AC3 (TRM-B3): The row of a criterion of a spec that names two behaviours holds both ids, and the row of the criterion `AC 2` of the task holds none
- TRM-AC4 (TRM-B4): A collected test that the change adds and that patches a function a source file of the change defines, and one that writes by hand a file a source file writes and calls none of that source file's functions, have the entry `around the entry`, naming the replaced name or the file
- TRM-AC5 (TRM-B5): A collected test that patches only a function no source file of the change defines, and a collected test the change did not add or edit, have the entry `no lead found`, and no entry of any matrix says that a test starts at a public entry point
- TRM-AC6 (TRM-B6): In a stand-in run whose collection can be read, the code check fails naming a criterion whose id is only in a comment of a file that holds no collected test that carries it, the phase check does the same for the criteria of its phase, the outcome check fails `ts-traced` naming a criterion the run added and that is named only so, and none of the three makes a finding about a criterion that a collected test, not skipped, carries
- TRM-AC7 (TRM-B7): For a repository with no `collect_commands`, for one whose collection command exits with code 2 and for one whose collection command prints no line of the form `path::name`, the code check, the phase check and the outcome check build no matrix and give, for the same files, the findings that they give in a repository that declares no collection command
- TRM-AC8 (TRM-B8): In a stand-in quick-lane run whose repository declares a collection command, neither the code check nor the outcome check runs a collection command or builds a matrix, the code check reads each criterion's id in the triage note's test files, `ts-traced` reads the test files of the workspace, and the code check's evidence says that the run is on the quick lane
- TRM-AC9 (TRM-B9): The code check's evidence says that the matrix was built and where to read it for a repository whose collection can be read, and that it was not built, with the reason, for a repository with no collection command and for one whose collection command exits with code 2
- TRM-AC10 (TRM-B10): The matrix document of a stand-in run is a text table with the columns criterion, behaviours, test and entry and one row for each pair of a criterion and a collected test that carries it, and a second build of the code check on a changed tree leaves the rows of that build
- TRM-AC11 (TRM-B11): In a stand-in run whose code check wrote the matrix document, `ts-committed` and `ts-code-commit` name no path of it, and the changed paths in the code check's evidence do not list it
- TRM-AC12 (TRM-B12): In a stand-in run in which a step wrote a matrix document with a row for a criterion that the collection lists no test for, the code check fails naming that criterion
- TRM-AC13 (TRM-B13): After a stand-in run whose phase check spent 2 seconds and whose code check spent 3 seconds on the matrix, the run's record holds both figures and a total of 5 seconds, and a collection command that ran 4 seconds and exited with code 2 adds those 4 seconds to the total
