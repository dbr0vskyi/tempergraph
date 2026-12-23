# Regeneration of generated files

## Purpose

What refreshes the files a repository generates, once the code step's session has ended and before the code gate or anything else reads the change: the *regeneration unit*, the part of the workflow with no session, runs the commands that the repository declares for its generated files (for a workflow package, its stamp, its diagram and its authoring record) when a file they read has changed in the run, and commits what they wrote. The commands run between the code step's session and its gate (RGN-B1), and the unit judges the pass after the code gate (RGN-B21). A *regeneration* is one entry of the repository's declaration: a command, the inputs it reads and the outputs it writes. A *generated file* is an output of a regeneration. The *regeneration report* is the unit's record of a pass: one row for each due regeneration the pass reached. A regeneration is *due* when one of its inputs has changed in the run (RGN-B6). A *bookkeeping path* is a file that the declaration lists under `bookkeeping`, or a file inside a folder it lists there, because a rule of the repository changes it with other files, such as the file that holds a version number (RGN-B17). The declaration is the repository's own, in `tempergraph.regenerations.json` at its root, beside the commands file that [repository commands](repository-commands.spec.md) owns ([the decision](../adr/the-regenerations-of-a-repository-are-declared-beside-its-commands.adr.md)). No step's session runs these commands, so no plan row builds a generated file. The code gate, the independent review ([independent review](independent-review.spec.md)) and the outcome gate ([outcome gate](outcome-gate.spec.md)) read the files the unit wrote. The owner who reads a run's pull request, the maintainers of a repository's generated files and the maintainers of the workflow depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `regeneration-failures.spec.md`: what the run does with a command the unit refuses (RGF-B8)
- `../../../tempergraph/docs/specs/security.spec.md`: how the engine starts a command, its words as a list with no shell (SEC-B5)
- `../../../tempergraph/docs/specs/command-run-environment.spec.md`: the folders a command run puts first on the Python import path, and when the engine refuses them (CRE-B3, CRE-B4)
- `../../../tempergraph/docs/specs/engine-identity.spec.md`: the engine build and source that the reports of the engine's verification commands name (EID-B3)
- Outside: git, for the paths a run changed since its base commit and for the unit's commit
- Outside: the commands a repository declares, which the unit starts

## Does not own

- How a regeneration that fails reaches the code step, and the pauses of a failure: `regeneration-failures.spec.md`
- The commands a step's session may run and a plan may list, and the file that declares them: `repository-commands.spec.md`
- The limits of the quick lane and the route that a quick note takes: `triage.spec.md`
- The code gate's measure of a quick-lane change, except for bookkeeping paths: `code.spec.md`
- Which content of the workflow a thread that started before the unit's place changed runs at a resume, and the refusal of a move to the registered content: `../../../tempergraph/docs/specs/thread-package-content.spec.md`
- Whether a later gate starts a process for a verification command that the code gate ran: `verification-commands.spec.md`

## Behaviours

### RGN-B1 The regenerations run before the code gate reads the tree

WHEN the code step's session has ended THE workflow SHALL run the due regenerations and commit what they wrote before the code gate reads the tree, whether the plan was built at once or one phase at a time and whatever the lane of the run.

- GIVEN a run that built its plan at once and a due regeneration WHEN the code step's session ends THEN the regeneration runs and its files are committed, then the code gate starts its first verification command on a tree that holds them
- GIVEN a run that built its plan one phase at a time WHEN the last phase item has ended and the code step's session ends THEN the regeneration runs once, after that session and after no phase item
- GIVEN a run in the quick lane and a due regeneration WHEN the code step's session ends THEN the regeneration runs and its files are committed, then the code gate starts its first verification command

### RGN-B2 The regeneration unit starts no session

WHEN the regeneration unit runs THE workflow SHALL start no model session for it.

- GIVEN a repository that declares a due regeneration and a count of the run's model sessions WHEN the unit runs THEN the count is the same before and after the unit
- GIVEN a repository that declares nothing and the same count WHEN the unit runs THEN the count is the same before and after the unit

### RGN-B3 A regeneration is a command with its inputs and outputs

WHEN the regeneration unit starts THE workflow SHALL read the regenerations of the repository from the list `regenerations` of `tempergraph.regenerations.json` at its root, each with a `name`, a `command`, `inputs` and `outputs` and, optionally, a `python_path`, the inputs and the outputs each a list of files and folders of the repository and the `python_path` a list of folders of the repository.

- GIVEN a file with `schema_version` 1 and one regeneration named `diagram` whose command is `make diagram`, whose input is `src` and whose output is `docs/diagram.md` WHEN the unit starts THEN it holds that one regeneration with that command, that input and that output
- GIVEN a file that lists two regenerations WHEN the unit starts THEN it holds both, in the order the file lists them
- GIVEN a regeneration whose `python_path` is `["lib/src"]` and one with no `python_path` WHEN the unit starts THEN the first holds that folder and the second holds none

### RGN-B4 A declaration that cannot be used pauses the run

WHEN `tempergraph.regenerations.json` exists and is not valid JSON, has a `schema_version` other than 1, or holds a regeneration that lacks a `name`, a `command`, `inputs` or `outputs`, or has a `bookkeeping` that is not a list of paths, or holds a regeneration whose `python_path` is not a list of folders of the repository or lists an empty or blank folder, an absolute path or a parent path THE regeneration unit SHALL pause the run at once, naming the file and what is wrong with it.

- GIVEN a file that is not valid JSON WHEN the unit starts THEN the run pauses, the pause names the file, and no trip back to the code step is made
- GIVEN a file with `schema_version` 2, a regeneration that lacks a `command`, a `bookkeeping` that is a string or a list that holds a number, or a regeneration whose `python_path` is a string, lists `/usr/lib`, lists `../lib` or lists an empty string WHEN the unit starts THEN the run pauses and names what is wrong
- GIVEN a repository with no `tempergraph.regenerations.json`, a file with no `bookkeeping`, or a regeneration with no `python_path`, an empty one or one that lists `lib/src` WHEN the unit starts THEN the run does not pause for the file

### RGN-B5 Prepare declares no regeneration

WHEN prepare runs THE prepare step SHALL write no file that declares regenerations, whatever files the repository holds.

- GIVEN a Python repository with no `tempergraph.regenerations.json` WHEN prepare runs THEN the repository has no such file
- GIVEN a repository that holds a `stamp.json` and a `diagram/` folder and no `tempergraph.regenerations.json` WHEN prepare runs THEN the repository has no such file
- GIVEN a repository whose `tempergraph.regenerations.json` declares one regeneration WHEN prepare runs THEN the file is unchanged

### RGN-B6 A regeneration runs when an input changed

WHEN an input of a regeneration is a path the run has changed since the run's base commit, or a folder that holds one, THE regeneration unit SHALL run that regeneration.

- GIVEN a regeneration whose input is the folder `plugins/a` and a run that changed `plugins/a/blueprint.json` WHEN the unit runs THEN the regeneration runs
- GIVEN the same regeneration and a run that changed only `plugins/b/blueprint.json` WHEN the unit runs THEN it does not run
- GIVEN a regeneration whose input is the file `plugins/a/outcome.json` and a run that changed only `plugins/a/outcome.json.bak` WHEN the unit runs THEN it does not run

### RGN-B7 An output is never an input of its own regeneration

WHEN a path is an output of a regeneration THE regeneration unit SHALL not count a change to that path as a change to an input of that regeneration, even where an input folder holds it.

- GIVEN a regeneration whose input is the folder `plugins/a` and whose output is `plugins/a/stamp.json`, and a run that changed only `plugins/a/stamp.json` WHEN the unit runs THEN the regeneration does not run
- GIVEN the same regeneration and a run that changed `plugins/a/stamp.json` and `plugins/a/blueprint.json` WHEN the unit runs THEN it runs

### RGN-B8 A run with nothing due passes with nothing run

WHEN the repository has no `tempergraph.regenerations.json`, or declares no regeneration, or declares none that is due (RGN-B6), THE regeneration unit SHALL pass with no regeneration command run, no file written and no commit made.

- GIVEN a repository with no `tempergraph.regenerations.json` WHEN the unit runs THEN no regeneration command starts, the workspace is unchanged, no commit is added and the run goes on
- GIVEN a file whose `regenerations` list is empty WHEN the unit runs THEN the same holds
- GIVEN a declared regeneration whose inputs the run did not change WHEN the unit runs THEN the same holds

### RGN-B9 A command is started as the engine starts any command

WHEN the regeneration unit runs a due regeneration THE workflow SHALL start its `command` in the run's workspace as the engine starts any command ([SEC-B5](../../../tempergraph/docs/specs/security.spec.md)): its words as a list, with no shell.

- GIVEN a due regeneration whose command is `make docs --quiet` WHEN the unit runs it THEN the program `make` starts with the arguments `docs` and `--quiet` and no shell starts
- GIVEN a run in a linked worktree and a due regeneration WHEN the unit runs it THEN the command starts in the worktree and every file of the main checkout holds what it held before

### RGN-B10 A command that needs a shell, an absolute path or a parent path is refused

WHEN a regeneration's `command` has a shell metacharacter, a parent path or an absolute path THE regeneration unit SHALL refuse it, starting nothing for it ([RGF-B8](regeneration-failures.spec.md) says what the run does).

- GIVEN a regeneration whose `command` is `make docs && make site` WHEN the unit is to run it THEN it is refused for the shell metacharacter and nothing starts
- GIVEN a regeneration whose `command` is `/usr/bin/make docs` WHEN the unit is to run it THEN it is refused for the absolute path and nothing starts
- GIVEN a regeneration whose `command` is `make -C ../other docs` WHEN the unit is to run it THEN it is refused for the parent path and nothing starts

### RGN-B16 The declaration alone names the commands the unit starts

WHEN the regeneration unit runs THE workflow SHALL take every command it starts for a regeneration from `tempergraph.regenerations.json` alone, whatever `tempergraph.commands.json` lists.

- GIVEN a `tempergraph.commands.json` that lists `make site` and a declaration whose only regeneration is due and has the command `make docs` WHEN the unit runs THEN `make docs` starts and `make site` does not
- GIVEN a `tempergraph.commands.json` that lists `make docs` and no `tempergraph.regenerations.json` WHEN the unit runs THEN no regeneration command starts

### RGN-B11 What the regenerations wrote is committed

WHEN every due regeneration has passed THE regeneration unit SHALL commit the files they wrote on the run's branch, as every step of the workflow commits its files, so that no file they wrote is left uncommitted.

- GIVEN a due regeneration whose command writes its output WHEN it passes THEN the run's branch holds a commit of the unit with the output and the workspace has no uncommitted change
- GIVEN a due regeneration whose command writes the same bytes the output holds WHEN it passes THEN the unit adds no commit

### RGN-B12 A failed pass leaves the workspace unchanged

WHEN a due regeneration fails THE regeneration unit SHALL leave the workspace and the run's branch unchanged, putting back every file that any regeneration wrote in that pass.

- GIVEN two due regenerations of which the first passes and writes a file and the second fails WHEN the unit ends THEN it made no commit and the file the first wrote holds what it held before the unit ran
- GIVEN a due regeneration that fails after it created a file that did not exist before WHEN the unit ends THEN that file does not exist

### RGN-B13 A file the regeneration wrote is not a change of the steps

WHEN a file that a regeneration declares as an output has been changed since the run's base commit only by commits of the regeneration unit THE phase gate and the code gate SHALL list it as written by the regeneration and not among the changed paths.

- GIVEN an output `stamp.json` that only the unit's commit changed and a code step that changed `src/a.py` WHEN the code gate hands its judge the evidence THEN it lists `stamp.json` as written by the regeneration and its changed paths hold `src/a.py` alone
- GIVEN the same output and a step that then edited it by hand WHEN the code gate hands its judge the evidence THEN `stamp.json` is among the changed paths
- GIVEN a run in the quick lane whose triage note names `src/a.py` and `tests/test_a.py`, a change of those two files and an output that only the unit's commit changed WHEN the code gate runs THEN it finds no changed file that the triage note does not name and does not send the run back to triage

### RGN-B14 The plan and expand briefs say a generated file gets no task row

WHEN the plan step and the expand step are briefed THE workflow SHALL tell each that a file the repository declares as an output in `tempergraph.regenerations.json` gets no task row.

- GIVEN the plan prompt WHEN it is read THEN it names `tempergraph.regenerations.json` and says that a file listed there as an output gets no task row
- GIVEN the expand prompt WHEN it is read THEN it says the same

### RGN-B15 The briefs say a stamp's revision and digests and a diagram are never edited by hand

WHEN the plan step and the expand step are briefed THE workflow SHALL tell each that the outcome revision and the digests that a stamp holds, and a diagram, are never edited by hand.

- GIVEN the plan prompt WHEN it is read THEN it says that the outcome revision and the digests of a stamp and a diagram are written by the regeneration and never edited by hand
- GIVEN the expand prompt WHEN it is read THEN it says the same

### RGN-B17 A bookkeeping path is no code file of the quick lane

WHEN a run in the quick lane changes a bookkeeping path, or its triage note names one under `Files:`, THE triage check and the code gate SHALL leave that path out of the count of code files and out of the test that the note names each changed code file.

- GIVEN a declaration that lists the file `VERSION` under `bookkeeping` and a quick-lane note whose `Files:` line names two code files and `VERSION` WHEN the triage check reads the note THEN it counts two code files
- GIVEN a declaration that lists the file `VERSION` and the folder `notes` under `bookkeeping`, and a quick-lane run that changed its two named code files, `VERSION` and `notes/entry` WHEN the code gate runs THEN it counts two code files and finds no changed file that the note does not name
- GIVEN the same change and a declaration with no `bookkeeping` list WHEN the code gate runs THEN it counts four code files and finds two changed files that the note does not name

### RGN-B18 A bookkeeping file's lines count toward the quick lane's lines

WHEN the code gate counts the changed lines of a run in the quick lane THE code gate SHALL count the changed lines of a bookkeeping file as it counts those of any other file.

- GIVEN a quick-lane run that changed two named code files and three bookkeeping files, with 120 changed lines in all WHEN the code gate runs THEN it does not fail for the lines
- GIVEN the same files with 230 changed lines in all WHEN the code gate runs THEN it fails for the lines, naming 230 and the limit

### RGN-B19 A regeneration with a python path starts its command on those folders

WHEN the regeneration unit runs a due regeneration whose entry holds a `python_path` THE workflow SHALL run its command with that `python_path` as the engine's command run takes it ([CRE-B3](../../../tempergraph/docs/specs/command-run-environment.spec.md), [CRE-B4](../../../tempergraph/docs/specs/command-run-environment.spec.md)).

- GIVEN a due regeneration whose `python_path` is `["tools/lib"]` and whose command prints the folder a module was imported from, a module that `tools/lib` of the workspace and a copy installed elsewhere both hold WHEN the unit runs it THEN the command prints the folder in the workspace
- GIVEN the same regeneration with no `python_path` WHEN the unit runs it THEN the command prints the folder of the copy installed elsewhere
- GIVEN a due regeneration whose `python_path` names a folder that the workspace does not hold WHEN the unit is to run it THEN nothing starts and the regeneration is refused ([RGF-B8](regeneration-failures.spec.md) says what the run does)

### RGN-B20 A row of the regeneration report names the engine and its source

WHEN the regeneration unit has run a due regeneration THE workflow SHALL record in its row of the regeneration report the `engine` and the `source` that the command's own JSON report gave ([EID-B3](../../../tempergraph/docs/specs/engine-identity.spec.md)), and `not reported` for each that the command did not give.

- GIVEN a due regeneration that passes and whose command prints an `author verify` report holding `engine` and `source` WHEN the unit has run it THEN its row holds both as the report gave them
- GIVEN a due regeneration whose command prints no JSON report WHEN the unit has run it THEN its row holds `not reported` as `engine` and as `source`
- GIVEN a command whose report holds `engine` and no `source` WHEN the unit has run it THEN its row holds that `engine` and `not reported` as `source`

### RGN-B21 The regeneration unit judges the pass after the code gate

WHEN the code gate has passed THE workflow SHALL run the regeneration unit before the independent review and before the outcome gate, the unit judging the pass that ran before the code gate ([RGF-B1](regeneration-failures.spec.md) and [RGF-B8](regeneration-failures.spec.md) say what the run does when a due regeneration failed or could not run).

- GIVEN a run whose due regeneration passed and whose code gate passed, on either arm or in the quick lane WHEN it goes on THEN the regeneration unit runs, then the review, then the outcome gate
- GIVEN a run whose due regeneration failed before the code gate and whose code gate passed WHEN it goes on THEN the run goes back to the code step as RGF-B1 says and the review does not run
- GIVEN a run in which nothing is due WHEN the code gate has passed THEN the regeneration unit passes at once, with no command started and no commit made

### RGN-B22 A pass that finds no content change leaves the tree as it was

WHEN every due regeneration passes and the files they would write hold the content they already hold, a time field apart, THE regeneration unit SHALL leave every generated file byte for byte as it was and make no commit, so that the tree the code gate's commands run on is the tree the code step left, and a command's earlier result stays reusable ([CRR-B1](../../../tempergraph/docs/specs/command-run-reuse.spec.md)). The engine's `author verify` is such a command ([AVR-B3](../../../tempergraph/docs/specs/author-verify-report.spec.md)).

- GIVEN a run whose code step changed a file inside the input folder of a declared `author verify` regeneration and no content of the package's records WHEN the pass has run THEN the run's branch holds no commit of the unit and the records' files are the files of the run's base
- GIVEN the same run whose code step changed the package's shape WHEN the pass has run THEN the unit commits the renewed records, each with a new time

## Acceptance criteria

- RGN-AC1 (RGN-B1): In a fixture run on each arm and in one in the quick lane, a due regeneration's commit is made after the code step's session and before the code gate starts its first verification command, and on the arm that builds the plan one phase at a time the regeneration runs once, after the code step's session and after no phase item
- RGN-AC2 (RGN-B2): A fixture run with a scripted executor that counts sessions holds the same count before and after the regeneration unit, for a due regeneration and for none
- RGN-AC3 (RGN-B3): A fixture declaration of two regenerations is read with the command, the inputs and the outputs of each, in the order the file lists them, and with the `python_path` of the one that has one and none for the other
- RGN-AC4 (RGN-B4): A fixture run pauses at the unit, naming the file, for a declaration that is not valid JSON, for one with `schema_version` 2, for one with a regeneration that lacks a `command`, for one whose `bookkeeping` is not a list of paths and for one whose `python_path` is not a list, lists an empty or blank folder, lists an absolute path or lists a parent path, and does not pause for a repository with no such file, for a file with no `bookkeeping` or for a regeneration with no `python_path`, an empty one or one that lists a folder of the repository
- RGN-AC5 (RGN-B5): Prepare writes no `tempergraph.regenerations.json` for a Python repository or for a repository that holds a stamp and a diagram, and leaves an existing one unchanged
- RGN-AC6 (RGN-B6): A regeneration runs for a changed file inside its input folder and for its changed input file, and does not run for a changed file of another folder or for a name that only begins like its input file
- RGN-AC7 (RGN-B7): A regeneration whose only changed path is one of its own outputs does not run, and runs when an input that is not an output changed too
- RGN-AC8 (RGN-B8): A fixture run with no declaration file, one with an empty list and one whose inputs did not change each pass the unit with no regeneration command started, the workspace unchanged and no commit added
- RGN-AC9 (RGN-B9): A fixture command starts with its words as a list and no shell, in the workspace, and in a linked worktree a tree digest of the main checkout is the same before and after
- RGN-AC10 (RGN-B10): A command with a shell metacharacter, one with an absolute path and one with a parent path are each refused and start nothing
- RGN-AC16 (RGN-B16): In a fixture repository whose `tempergraph.commands.json` lists a command that no regeneration holds, the unit starts that command in no run: with one due regeneration only that regeneration's command starts, and with no declaration file no regeneration command starts
- RGN-AC11 (RGN-B11): After a passing due regeneration the run's branch holds one commit of the unit with the files written and the workspace has no uncommitted change, and a regeneration that writes the same bytes its output holds adds no commit
- RGN-AC12 (RGN-B12): After a failing regeneration the unit has made no commit, and every file any regeneration wrote holds what it held before the unit ran or does not exist
- RGN-AC13 (RGN-B13): The evidence of the code gate and of a phase gate lists an output that only the unit's commits changed as written by the regeneration and not among the changed paths, and lists it among them after a step edited it, and a quick-lane run whose change is only the files the triage note names, beside such an output, is not sent back to triage
- RGN-AC14 (RGN-B14): The plan prompt and the expand prompt each name `tempergraph.regenerations.json` and say that a file listed there as an output gets no task row
- RGN-AC15 (RGN-B15): The plan prompt and the expand prompt each say that the outcome revision and the digests of a stamp and a diagram are never edited by hand
- RGN-AC17 (RGN-B17): A fixture quick-lane note that names two code files and a bookkeeping file under `Files:` is counted by the triage check as two code files, a fixture run that changed those two files, a bookkeeping file and a file inside a bookkeeping folder is counted by the code gate as two code files with no unnamed file, and the same run with no `bookkeeping` list is counted as four code files with two unnamed files
- RGN-AC18 (RGN-B18): A fixture quick-lane run whose bookkeeping files bring its changed lines over the limit fails the code gate for the lines, naming the number and the limit, and the same run under the limit does not fail for the lines
- RGN-AC19 (RGN-B19): In a stand-in run in a fixture repository whose engine source differs from the installed one in one self-test, a due regeneration whose `python_path` names the folder of that source passes, the same repository with the field removed fails the regeneration, and a `python_path` that names a folder the workspace does not hold starts nothing and refuses the regeneration
- RGN-AC20 (RGN-B20): A fixture regeneration whose command prints a report with `engine` and `source` leaves a row that holds both, and one whose command prints no JSON report, one that is refused and one whose report names no `source` leave `not reported` for each field the command did not give
- RGN-AC21 (RGN-B21): A fixture run on each arm and one in the quick lane enter the regeneration unit after the code gate and before the independent review and the outcome gate after the review, a run whose regeneration failed before the code gate is sent back to the code step before the review, and a run with nothing due passes the unit with no command started and no commit made
- RGN-AC22 (RGN-B22): A fixture run whose code step changes a file inside the input folder of a declared `author verify` regeneration, in a repository whose package records are current, finishes with no commit of the unit, no difference in the records' files from the run's base and a clean status; the same run whose code step swaps the order of two units commits the renewed records with a new `stamped_at` and `verify.at`
- [ ] ts-rgn-declaration The repository's declaration of regenerations is absent or usable
- [ ] ts-rgn-ran Every regeneration whose input the run changed ran to an end
- [ ] ts-rgn-passed No regeneration failed
