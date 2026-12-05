# Calibration case intake

## Purpose

How a case from a real run becomes a calibration case with no hand copying and with no text of the project in a workflow package. A person names one judged attempt of a thread, and the engine builds a **draft** of what the gate's judge was given at that attempt: a folder in the shape of a case folder ([JCL-B9](judge-calibration.spec.md)) under the state root. The person, or an agent they ask, writes the case again in words of their own and offers it to one verb, which adds it to the package only while no line of the thread's own text stands in it. A case also declares the reference each judged blocker depends on, which its `out_of_reach` variant needs. A draft holds real text, so it is local evidence ([SEC-B9](security.spec.md)) and lies under the state root only. The **local evidence of a thread** is its request and inputs, the account and the produced values and artifacts of each step attempt, each answer and feedback text a person gave it and each review read for it ([FBK-B15](feedback-and-judge-reliability.spec.md)). A line **stands in** a text when it equals a line of that text once both are trimmed of white space at both ends. No verb here calls a model, writes a label or a score, or moves a case to `tune`. People who calibrate a judge depend on it.

## Depends on

- `feedback-and-judge-reliability.spec.md`: review text stays in local evidence (FBK-B15)
- `judge-calibration.spec.md`: the case set and its fixture (JCL-B9); `tune` and `holdout` (JCL-B11); stale labels and fixtures (JCL-B12); the `out_of_reach` variant and its reach (JCL-B19)
- `prompt-audit.spec.md`: a criterion backticks the artifact keys it reads (PRA-B9)
- `run-events.spec.md`: the judgement record names the commit the judge read (EVT-B30)
- `security.spec.md`: the publish boundary is a file boundary (SEC-B9)
- Outside: git, which holds the commit the judge graded

## Does not own

- The case set's fields, labels, scores and the acceptance bar: `judge-calibration.spec.md`
- Harvest candidates, trip backs and their suggested statuses: `lifecycle-and-evals.spec.md`
- The commit a judge graded, as the run log records it: `run-events.spec.md`

## Behaviours

### CCI-B1 A judged attempt is rebuilt as a draft

WHEN `evals draft <thread> <gate> --attempt <n> [--json]` names a judged attempt of a thread THE engine SHALL write, with no model call, a draft under `evals/drafts/<gate>/<draft>/` in the state root whose `fixture/` holds what the gate's judge was given at that attempt: the workspace at the commit the judge graded, the request, the step's account, the subject, the references by key and the recorded check result.

- GIVEN a thread whose gate was judged at attempts 1 and 2 with a different subject and different references at each WHEN each attempt is drafted THEN each draft's `fixture/` holds the subject and the reference keys of its own attempt
- GIVEN an attempt that no label disagreed with and no later gate sent back WHEN it is drafted THEN the draft is built
- GIVEN an attempt whose check ran WHEN it is drafted THEN `fixture/check.json` holds the recorded check result

### CCI-B2 A draft records its origin as ids

WHEN a draft is written THE engine SHALL record in its `case.json` the origin as ids only (the thread, the run, the gate, the attempt and the commit the judge graded), whether the judge's workspace held uncommitted changes, and the criteria digest that the attempt's judgement recorded, and no text of the thread.

- GIVEN a gate whose criteria changed between attempts 1 and 2 WHEN each attempt is drafted THEN each `case.json` holds the criteria digest its own attempt recorded
- GIVEN a request that holds a distinctive word WHEN a draft is built THEN the word is in `fixture/request.md` and not in `case.json`

### CCI-B3 A draft writes only under the state root

WHEN `evals draft` ends, with a draft or with a refusal, THE engine SHALL have written nothing outside the draft's folder under the state root ([SEC-B9](security.spec.md)): no file in the workflow's package, no label and no score.

- GIVEN a workflow package WHEN a draft is built THEN every file of the package holds the bytes it held and no label and no score is new
- GIVEN a refused draft WHEN the verb exits THEN the package and the state root hold the bytes they held

### CCI-B4 A visit that cannot be rebuilt is refused

WHEN the named attempt has no judgement, its judgement records no commit that the judge graded ([EVT-B30](run-events.spec.md)), or the workspace's repository holds no such commit THE engine SHALL exit 2 before it writes anything and say which of the three it is.

- GIVEN an attempt that has no judgement WHEN it is drafted THEN the verb exits 2 and says that no judgement is recorded for it
- GIVEN a judgement that records no commit WHEN its attempt is drafted THEN the verb exits 2 and says that no commit is recorded
- GIVEN a recorded commit that the repository does not hold WHEN its attempt is drafted THEN the verb exits 2 and names the commit

### CCI-B5 A draft carries the reach that a criterion's text settles

WHEN a draft is built and the text of a judged blocker names, in backticks, exactly one key of the references the attempt held THE engine SHALL record that key in the draft's `case.json` as that blocker's reach, and no reach for a blocker whose text names none of those keys or more than one ([PRA-B9](prompt-audit.spec.md)).

- GIVEN a blocker whose text names key `k` in backticks and an attempt whose references hold `k` WHEN it is drafted THEN the draft's reach holds `k` for that blocker
- GIVEN a blocker whose text names two reference keys WHEN it is drafted THEN the draft holds no reach for it
- GIVEN a blocker whose text names no reference key WHEN it is drafted THEN the draft holds no reach for it

### CCI-B6 A rewritten case is added to a package

WHEN `evals add <workflow>/<gate>/<case> --draft <draft> --fixture <folder> [--json]` is given a fixture that CCI-B7 does not refuse THE engine SHALL write the case into the package's `evals/calibration/<gate>/` with the offered fixture, provenance `harvested`, state `candidate`, split `holdout`, no label, the draft's origin ids and the draft's reach for each key the offered references hold, with no model call.

- GIVEN a rewritten fixture with no line of the thread's text WHEN it is added THEN the case is `harvested`, `candidate` and `holdout` and holds no label
- GIVEN the draft's own fixture offered unchanged WHEN it is added THEN the verb exits 2 and the package holds no new file
- GIVEN a draft whose `case.json` holds a reach for key `k` and an offered fixture whose references lack `k` WHEN it is added THEN the case holds no reach for that key

### CCI-B7 A fixture that holds a line of the thread's text is refused

WHEN `evals add` is offered a fixture file with a line that stands in the thread's local evidence, or, in a file under `workspace/`, in a file of the thread's workspace at the commit the judge graded, THE engine SHALL exit 2 and write nothing, in the package or under the state root.

- GIVEN a fixture whose `account.md` holds a line of a step's account WHEN it is added THEN the verb exits 2 and writes nothing
- GIVEN a fixture whose `request.md` holds a line of a review read for the thread ([FBK-B15](feedback-and-judge-reliability.spec.md)) WHEN it is added THEN the verb exits 2 and writes nothing
- GIVEN a fixture whose `workspace/` file holds a line of a file of the thread's workspace WHEN it is added THEN the verb exits 2 and writes nothing

### CCI-B8 A refusal names places and never text

WHEN `evals add` refuses a fixture THE engine SHALL name each file that holds a refused line with the number of its first such line, and print, log and write no text of any line.

- GIVEN a fixture file whose 7th line stands in the request WHEN it is refused THEN the output names the file and 7 and holds none of that line
- GIVEN a thread whose request, account and feedback each carry a canary WHEN a fixture holding each canary is refused and a clean rewrite is then added THEN the canary is in no file of the package and in no output of the verb at any step

### CCI-B9 Lines that identify nothing are not compared

WHEN `evals add` compares lines THE engine SHALL compare a line only when, trimmed of white space at both ends, it holds at least 20 characters and at least one letter or digit, and, for a line of a workspace file, only when it stands in fewer than three files of the thread's workspace.

- GIVEN two fixture lines that each stand in the request, one of 19 characters and one of 20 WHEN lines are compared THEN only the line of 20 characters is refused
- GIVEN a fixture line of 30 characters of punctuation that stands in a file of the thread's workspace WHEN lines are compared THEN it is not refused
- GIVEN two `workspace/` lines, one that stands in three files of the thread's workspace and one that stands in two WHEN lines are compared THEN only the second is refused

### CCI-B10 A case declares the reference a blocker depends on

WHEN `evals reach <workflow>/<gate>/<case> --criterion <id> --reference <key>` names a judged blocker of the gate and a key that the case's references hold THE engine SHALL record the key in the case's `case.json` as that blocker's reach, with no model call.

- GIVEN a case whose references hold key `k` WHEN `evals reach` names `k` for a judged blocker THEN the case's `case.json` holds that reach and the `out_of_reach` variant of the case is built when the gate is scored ([JCL-B19](judge-calibration.spec.md))
- GIVEN a case that holds a reach for a blocker WHEN `evals reach` names another key for the same blocker THEN the key named last is the one recorded

### CCI-B11 A reach that names no judged blocker or no held key is refused

WHEN `evals reach` names an id that is no judged blocker of the gate, or a key that the case's references do not hold, THE engine SHALL exit 2 and write nothing.

- GIVEN the id of a warning criterion WHEN it is named THEN the verb exits 2 and the case holds the bytes it held
- GIVEN a key that the case's references do not hold WHEN it is named THEN the verb exits 2 and the case holds the bytes it held

### CCI-B12 A reach makes nothing stale

WHEN a reach is declared for a case THE engine SHALL keep each label of the case, and the case, as current as they were ([JCL-B12](judge-calibration.spec.md)).

- GIVEN a reviewed case WHEN a reach is declared for it THEN none of its labels is stale and the gate's score still reads the case

### CCI-B13 Adding a case and declaring a reach leave reviewed work as it was

WHEN `evals add` or `evals reach` ends THE engine SHALL have left the state, split, labels and reviewers of each case that existed before as they were, made no case `tune` ([JCL-B11](judge-calibration.spec.md)) and written no score.

- GIVEN a gate with one reviewed case and one new case WHEN the new case is added and a reach is declared for it THEN the reviewed case's state, split, labels and reviewers are byte-equal to what they were
- GIVEN a gate with a reviewed holdout case WHEN `evals add` or `evals reach` runs THEN no case is `tune` and no score row is new
- GIVEN a case id that the package already holds WHEN `evals add` names it THEN the verb exits 2 and the case holds the bytes it held

## Acceptance criteria

- CCI-AC1 (CCI-B1, CCI-B2): A fixture thread with two judged attempts of one gate, whose subjects, references and criteria differ, gives two drafts, and the judge's input rebuilt from each draft holds the subject, the reference keys and the criteria digest recorded at its own attempt; an attempt that no label disagreed with is drafted too
- CCI-AC2 (CCI-B3): A draft built and a draft refused each leave every file of a fixture package as it was and write no label and no score
- CCI-AC3 (CCI-B4): An attempt with no judgement, a judgement with no recorded commit and a recorded commit that the repository lacks each exit 2 with nothing written and three different messages
- CCI-AC4 (CCI-B5): A blocker whose text backticks one reference key gives a reach entry in the draft, and a blocker whose text backticks none or two gives none
- CCI-AC5 (CCI-B6): A rewrite with no line of the thread's text is added as a `harvested`, `candidate` and `holdout` case with no label, the draft's origin ids and the draft's reach for each key its references hold, and the draft's own fixture offered unchanged is refused with the package unchanged
- CCI-AC6 (CCI-B7, CCI-B8): A fixture thread whose request, account and feedback each carry a canary refuses a fixture that holds each canary line with exit 2, names the file and the line number and prints no line, and after a clean rewrite is added the canary is in no file of the package and in no output of the verb, before and after
- CCI-AC7 (CCI-B7): A fixture file under `workspace/` that holds a line of a file of the thread's workspace is refused with exit 2 and nothing is written
- CCI-AC8 (CCI-B9): A request line of 19 characters is accepted and the same line of 20 characters is refused, a line of punctuation only is accepted, and a workspace line that stands in three files is accepted where one that stands in two files is refused
- CCI-AC9 (CCI-B10, CCI-B11): A reach declared for a judged blocker and a key of the case's references makes the `out_of_reach` variant of the case build ([JCL-B19](judge-calibration.spec.md)) with the same digest on two builds, and an id that is no judged blocker and a key that the references lack are each refused with exit 2 and the case unchanged
- CCI-AC10 (CCI-B12, CCI-B13): A fixture gate with one reviewed case and one new case, after `evals add` and `evals reach`, holds the reviewed case's state, split, labels and reviewers byte-equal to what they were, no stale label, no `tune` case and no new score, and `evals add` naming a case id that the package holds exits 2 and leaves that case as it was
