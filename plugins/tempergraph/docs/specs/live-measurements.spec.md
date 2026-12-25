# Live measurements

## Purpose

A live measurement is a command that pays for model sessions to measure a workflow package: a live suite run (`evals run` of kind `judge`, `step` or `workflow`), a scoring of a gate's judge (`evals score`) and a seed grading (`author verify --judge-seeds`). This spec covers what a measurement keeps and tells while it runs, so that no result paid for is lost and none is read for more than it is. A suite run plans its trials when it starts, a trial of a `judge` suite being one judge session; a suite is finished in a run when each trial the run planned for it has a result. A round is one judge session that a scoring or a seed grading runs on a case: a repeat, a variant or one of a seed's two. What a measurement decides is owned by the specs below.

## Depends on

- `eval-suites.spec.md`: suite kinds and roles, the cap, result rows and `needs_person` (EVS-B8, EVS-B14, EVS-B16, EVS-B18)
- `judge-calibration.spec.md`: cases, labels, variants and scorings (JCL-B9, JCL-B13, JCL-B14)
- `case-workspaces.spec.md`: a seed pass and the installed files (CWS-B9)
- `blueprint-and-scaffold.spec.md`: the grading of judge seeds and its recorded passes (SCF-B19)
- `security.spec.md`: what may leave the machine (SEC-B9)

## Behaviours

### LVM-B1 A finished trial is recorded at once

WHEN a trial of a `step` or `workflow` suite run ends THE engine SHALL record its result row, with its cost, before the run starts its next trial ([EVS-B14](eval-suites.spec.md)).

- GIVEN a suite run of three trials WHEN the second has ended and the third has not started THEN the results hold two rows, each with its cost

### LVM-B2 Each judge session that grades a case is kept

WHEN a judge session of a scoring, of a `judge` suite run or of a seed grading ends THE engine SHALL keep in the state root, before it starts the next session, the grade of each criterion with the judge's evidence, place and fix, its confidence and remarks, the case, the round, the model, the session's cost and the digests that a score of its gate binds to ([JCL-B14](judge-calibration.spec.md)); each text of the judge is scrubbed, on one line and cut to 400 characters, as a run keeps a judgement's ([GJF-B1](gate-judgement-files.spec.md)).

- GIVEN a scoring of two repeats WHEN its first session has ended THEN the state root holds that session's grades and reasons, its case and its round
- GIVEN a judge whose evidence is 500 characters long WHEN its session ends THEN the kept evidence is at most 400 characters long
- GIVEN a session whose answer cannot be read WHEN it ends THEN its record says so beside the status that each criterion counts as

### LVM-B3 No kept text leaves the state root

WHEN the engine writes to a workflow package, files an issue or opens a pull request THE engine SHALL put in it no text of what a measurement kept, neither a judge's words nor what a trial was given or returned ([SEC-B9](security.spec.md)).

- GIVEN a judge whose evidence holds a marker text WHEN a scoring ends THEN no file of the package holds the marker

### LVM-B4 The reasons of a pair graded otherwise can be read

WHEN a person asks with `evals reasons <workflow> <gate>` for the reasons behind a gate's gradings THE engine SHALL print, with no model call, each pair of a case and a criterion that got a status other than its expected one in the gate's latest scoring of each risk level or in its latest seed grading, finished or not, with the case, the round, the expected and the given status and the judge's evidence, place, fix, confidence and remarks.

- GIVEN a seed expected `UNMET` and graded `MET` in one of its two rounds WHEN asked THEN that pair and round are printed with the judge's reasons
- GIVEN a scoring whose judge gave a case's label ([JCL-B9](judge-calibration.spec.md)) in every round WHEN asked THEN no pair of that case is printed
- GIVEN a variant of a case graded contrary to what the variant expects ([JCL-B13](judge-calibration.spec.md)) WHEN asked THEN that pair is printed

### LVM-B5 A suite a stopped run did not finish reads as interrupted

WHEN `evals report` reads a live suite run that no process is running THE engine SHALL show each suite not finished in it as `interrupted`, with its finished trials, their number out of the number planned for it and the run's cost.

- GIVEN a run of three trials whose process was killed after the second WHEN reported THEN it reads `interrupted`, two of three, with the cost of those two
- GIVEN a run killed during its first trial WHEN reported THEN it reads `interrupted`, none of three
- GIVEN a `step` run of units `a` and `b` killed after every trial of `a` ended WHEN reported THEN `b` reads `interrupted` and `a` shows its result

### LVM-B6 Rates of an unfinished suite are partial

WHEN `evals report` shows a rate of a suite that is not finished in its latest run THE engine SHALL show it as a partial rate, never as the suite's result.

- GIVEN a `regression` suite cut short by its cap with every finished trial `passed` WHEN reported THEN its rate is labelled partial and the suite is not `passed`
- GIVEN a `regression` suite cut short after a `failed` trial WHEN reported THEN it reads `interrupted`, not `failed`

### LVM-B7 A suite of a run in progress reads as running

WHEN `evals report` reads a live suite run that a process is running THE engine SHALL show each suite not finished in it as `running`, with its finished trials, their number out of the number planned for it and the run's cost so far.

- GIVEN a run whose second of three trials is under way WHEN reported THEN it reads `running`, one of three

### LVM-B8 A gate of a judge suite with sessions missing is partial

WHEN `evals report` or `evals run` shows a gate and risk level of a `judge` suite run that lacks some of its planned judge sessions THE engine SHALL show that gate and level as partial, together with its state as interrupted or running (LVM-B5, LVM-B7).

- GIVEN a `judge` run killed during the scoring of its second gate WHEN reported THEN the first gate shows its figures and the second reads partial

### LVM-B9 An interrupted run is continued

WHEN a person continues an interrupted suite run with `evals run <workflow> --continue <run id>` THE engine SHALL run only the planned trials that have no result, under the same run id and with the run's kind, role, unit, trial count and executor.

- GIVEN a run of three trials killed after the second WHEN continued THEN only the third runs and the run holds three results under its id
- GIVEN an interrupted `judge` run WHEN continued THEN no judge session it already holds is run a second time
- GIVEN a case added to the package since the run started WHEN the run is continued THEN its planned trials run and the added case does not

### LVM-B10 The cap covers both parts of a run

WHEN a run is continued THE engine SHALL count what the run already spent against its cap ([EVS-B14](eval-suites.spec.md)), which is the one given to the continuation and else the run's own.

- GIVEN a run stopped at a cap it had spent WHEN continued with no cap THEN no session starts
- GIVEN that run WHEN continued with a higher cap THEN its remaining trials start while the whole cost stays under the new cap

### LVM-B11 A changed subject is not continued

WHEN a run is continued after a change to a planned case, or to the prompt, model (executor, alias, the model the alias names or effort) or judge (brief, model, effort, criteria or the engine's judge instructions) of what it measures (each planned unit of a `step` run, each unit and the outcome judge of a `workflow` run, each planned gate's judge alone of a `judge` run), or to the files that the package installs into a case's workspace ([CWS-B1](case-workspaces.spec.md)), THE engine SHALL refuse with exit 2, starting no session and naming what changed.

- GIVEN an interrupted `step` run WHEN the step's prompt is edited and the run is continued THEN it exits 2 naming the prompt
- GIVEN an interrupted `workflow` run WHEN a criterion of its outcome judge is edited and the run is continued THEN it exits 2 naming that judge
- GIVEN an interrupted `judge` run WHEN a step's prompt is edited and the run is continued THEN its planned judge sessions run
- GIVEN an interrupted run of a package that declares installed files WHEN one of them is edited and the run is continued THEN it exits 2 naming the installed files

### LVM-B12 A run in progress is not continued

WHEN a run that a process is running is continued THE engine SHALL refuse with exit 2, starting no session.

- GIVEN a run whose process runs WHEN a second command continues it THEN it exits 2 and no session starts

### LVM-B13 A measurement says where it is

WHEN a trial of a live suite run, or a judge session of a scoring or a seed grading, ends and the command prints text THE engine SHALL write one line on the error output with which one it is, out of how many the measurement planned, the cost so far and its status, which for a judge session is the status it gave each criterion.

- GIVEN a step suite of three trials run for text output WHEN the second ends THEN a line on the error output names it as two of three with its status and the cost so far
- GIVEN a seed grading of three seeds, two of them carried from recorded passes, WHEN its first judge session ends THEN the line names it as one of two
- GIVEN that step suite run with `--json` WHEN it ends THEN no such line was written and the JSON holds none

### LVM-B14 A run's cost holds every session

WHEN the cost of a live suite run is shown THE engine SHALL count in it every model session the run started whose cost the engine learned, those of unfinished trials included.

- GIVEN a run killed after one finished trial and one judge session of the next WHEN reported THEN the cost holds both

### LVM-B15 A seed pass is recorded as it is earned

WHEN both judge sessions of a seed give every status that the seed expects ([SCF-B19](blueprint-and-scaffold.spec.md)) THE engine SHALL record the seed's pass before it starts the next judge session.

- GIVEN a seed grading killed after its first seed passed WHEN seeds are graded once more THEN that seed starts no session and each seed without a pass does
- GIVEN a seed that expects `MET` on two criteria WHEN both its sessions give the first `MET` and the second `UNMET` THEN no pass is recorded for it

Known gap: a seed's pass needs both its sessions, so a seed whose first session was paid and whose second never ran (a kill, the cap) is graded from its first session again. The kept record of that session is not reused. It costs one judge session per such seed at most.

Known scope: the trial of `author verify --trial` is not a suite trial. Its exit stays final and it is reviewed in full, as the decision record on review depth says of an authoring trial; nothing here changes it.

### LVM-B16 An early end keeps earlier passes

WHEN a seed grading ends before its last judge session THE engine SHALL keep the earlier pass of each seed it started no session for, as long as what that pass is keyed by ([SCF-B19](blueprint-and-scaffold.spec.md)) and the installed files it was graded with ([CWS-B9](case-workspaces.spec.md)) are unchanged.

- GIVEN two seeds with a recorded pass that come last in a grading WHEN its cap stops it before them THEN both passes remain recorded
- GIVEN a seed changed since its pass WHEN a grading stops before its sessions start THEN it holds no pass

### LVM-B17 A trial that waits for a person keeps its material

WHEN a trial of a suite run ends `needs_person` ([EVS-B16](eval-suites.spec.md)) THE engine SHALL keep in the state root what a person needs to grade it: what the trial was given, what it returned, the files it changed and the judge's words, every text scrubbed and each cut to 20,000 characters, each tree of files to 5 MB; a file that is not text is not copied, and is recorded by its name, size and digest.

- GIVEN a trial that waits for a person and changed a binary file and a text file holding a token WHEN the run ends THEN the kept text file holds no token and the binary file is recorded by name, size and digest and not copied
- GIVEN a step trial that waits for a person WHEN the run ends and its scratch folder is removed THEN its input, its output, its changed files and the judge's words can still be read
- GIVEN a `workflow` trial that waits for a person, whose run removed its clean worktree at its end (`worktree.cleanup` `on_finish`) WHEN the run ends THEN its changed files can still be read, and its end-state assertions were read from them

### LVM-B18 The waiting trial says where to read it

WHEN `evals report` lists a `needs_person` trial or `evals grade` is given one ([EVS-B18](eval-suites.spec.md)) THE engine SHALL say where a person can read what the trial kept.

- GIVEN a waiting trial WHEN `evals report` lists it THEN the report says where its kept material is

### LVM-B19 A waiting trial with nothing left to read is not offered

WHEN what a `needs_person` trial kept is gone THE engine SHALL show that trial in `evals report` and `evals grade` as gone, with no grade command for it.

- GIVEN a waiting trial whose kept material was deleted WHEN `evals report` runs THEN it says the material is gone and shows no grade command for it

## Acceptance criteria

- LVM-AC1 (LVM-B1, LVM-B5, LVM-B6): On a fixture package with a stand-in executor, a step suite run of three trials killed after the second holds two result rows with their costs, and `evals report` shows it `interrupted`, two of three, with that cost, its rates labelled partial and no suite result
- LVM-AC2 (LVM-B9, LVM-B10): Continuing that run runs the third trial only and leaves three results under its run id, and a continuation of a run whose cap is spent starts no session
- LVM-AC3 (LVM-B11): Continuing an interrupted `step` run after the step's prompt changed exits 2 naming the prompt and starts no session, as does a changed case, model or judge, each named; a `workflow` run is refused after its outcome judge changed, and a `judge` run whose package's step prompt changed runs its planned sessions
- LVM-AC4 (LVM-B7, LVM-B12): While a run's process is running, `evals report` shows the suite `running` and continuing the run exits 2 with no session started
- LVM-AC5 (LVM-B8, LVM-B9): A `judge` suite run killed during its second gate reads that gate partial, and continuing it repeats no judge session
- LVM-AC6 (LVM-B2, LVM-B3): After a scoring with a stand-in judge each judge session is readable in the state root with its evidence, place, fix, confidence and remarks, and no file of the package holds a marker text of the judge's words
- LVM-AC7 (LVM-B4): With a seed graded wrong on one criterion in one round, the reading command prints that case and criterion with the round, both statuses and the judge's reasons, also after that grading was killed, and calls no executor
- LVM-AC8 (LVM-B13): A step suite run of three trials and a scoring of three judge sessions each write three progress lines to the error output in the text form, the scoring's with the status of each criterion, and none with `--json`, whose document holds none
- LVM-AC9 (LVM-B14): The cost of a run stopped between a judge session and the end of its trial holds that session's cost
- LVM-AC10 (LVM-B15, LVM-B16): A seed grading killed after one seed passed has recorded that pass, the next seed grading starts sessions only for seeds with no pass, a seed with one of its criteria graded otherwise records none, and a grading stopped at its cap removes no earlier pass of a seed it started no session for
- LVM-AC11 (LVM-B17, LVM-B18, LVM-B19): For a step trial that ends `needs_person`, `evals report` says where to read what it was given, returned, changed and the judge's words, and after that material is deleted the report says it is gone and lists no grade command
