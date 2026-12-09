# Calibration case intake

## Purpose

How a case from a real run becomes a calibration case with no hand copying and with none of the thread's own text in a workflow package. A person names one judged attempt of a thread, and the engine builds a **draft** of what the gate's judge was given at that attempt: a folder in the shape of a case folder ([JCL-B9](judge-calibration.spec.md)) under the state root. The person, or an agent they ask, writes the case again in words of their own and offers it to one verb, which adds it to the package only while the fixture passes the comparison of [calibration-case-comparison](calibration-case-comparison.spec.md). A case also declares the reference each judged blocker depends on, which its `out_of_reach` variant needs. A draft holds real text, so it is local evidence ([SEC-B9](security.spec.md)) and lies under the state root only. No verb here calls a model, writes a label or a score, or moves a case to `tune`. People who calibrate a judge depend on it.

## Depends on

- `calibration-case-comparison.spec.md`: the comparison and the secret rules that refuse a fixture (CCI-B7, CCI-B17, CCI-B18, CCI-B25, CCI-B26, CCI-B27)
- `judge-calibration.spec.md`: the case set and its fixture (JCL-B9); `tune` and `holdout` (JCL-B11); stale labels and fixtures (JCL-B12); the `out_of_reach` variant and its reach (JCL-B19)
- `prompt-audit.spec.md`: a criterion backticks the artifact keys it reads (PRA-B9)
- `run-events.spec.md`: the judgement record names the commit the judge read (EVT-B30)
- `security.spec.md`: the publish boundary is a file boundary (SEC-B9)
- Outside: git, which holds the commit the judge graded

## Does not own

- What makes a fixture refused as holding the thread's text, and what a refusal says: `calibration-case-comparison.spec.md`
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

### CCI-B23 A draft that fails leaves no folder behind

WHEN `evals draft` ends without a draft THE engine SHALL leave under the state root no file and no folder that it made, the folder that holds a gate's drafts included.

- GIVEN a state root with no drafts and a visit whose commit's files cannot be exported WHEN `evals draft` ends THEN the state root holds no `evals/drafts` folder
- GIVEN a gate that holds a draft WHEN another draft of the same gate fails THEN the first draft's folder holds the bytes it held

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

WHEN `evals add <workflow>/<gate>/<case> --draft <draft> --fixture <folder> [--json]` is given a fixture that none of [CCI-B7, CCI-B17, CCI-B18, CCI-B25, CCI-B26 and CCI-B27](calibration-case-comparison.spec.md) refuses THE engine SHALL write the case into the package's `evals/calibration/<gate>/` with the offered fixture, provenance `harvested`, state `candidate`, split `holdout`, no label, the draft's origin ids and the draft's reach for each key the offered references hold, with no model call.

- GIVEN a rewritten fixture with no line of the thread's text WHEN it is added THEN the case is `harvested`, `candidate` and `holdout` and holds no label
- GIVEN the draft's own fixture offered unchanged WHEN it is added THEN the verb exits 2 and the package holds no new file
- GIVEN a draft whose `case.json` holds a reach for key `k` and an offered fixture whose references lack `k` WHEN it is added THEN the case holds no reach for that key

### CCI-B21 A value that is no draft id is refused

WHEN `evals add` is given a `--draft` that is not `d-` followed by ten lower-case hexadecimal digits THE engine SHALL exit 2 and say that the value is no draft id, before it reads any file for it.

- GIVEN `--draft ../d-0123456789` and a readable `case.json` in the folder that value names WHEN `evals add` runs THEN it exits 2 saying the value is no draft id and the package holds no new file
- GIVEN `--draft d-0123456789` and a gate that holds no such draft WHEN `evals add` runs THEN it exits 2 saying the gate holds no such draft

### CCI-B22 A reach that is left out is named

WHEN `evals add` leaves out a reach that the draft holds, because the offered references do not hold its key or the fixture holds no references file, THE engine SHALL name each blocker and key left out in its output.

- GIVEN a draft whose reach holds key `k` for a blocker and a fixture with no references file WHEN it is added THEN the case holds no reach for that blocker and the output names the blocker and `k`
- GIVEN a draft whose reach holds key `k` and a fixture whose references hold `k` WHEN it is added THEN the case holds the reach and the output names no reach left out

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
- CCI-AC9 (CCI-B10, CCI-B11): A reach declared for a judged blocker and a key of the case's references makes the `out_of_reach` variant of the case build ([JCL-B19](judge-calibration.spec.md)) with the same digest on two builds, and an id that is no judged blocker and a key that the references lack are each refused with exit 2 and the case unchanged
- CCI-AC10 (CCI-B12, CCI-B13): A fixture gate with one reviewed case and one new case, after `evals add` and `evals reach`, holds the reviewed case's state, split, labels and reviewers byte-equal to what they were, no stale label, no `tune` case and no new score, and `evals add` naming a case id that the package holds exits 2 and leaves that case as it was
- CCI-AC17 (CCI-B21): `evals add` with `--draft` set to `../d-0123456789`, to a value with upper-case digits and to an empty value exits 2 saying the value is no draft id and writes nothing, also when the folder the value names holds a `case.json`, and with a well-formed id that no draft has exits 2 saying the gate holds no such draft
- CCI-AC18 (CCI-B22): A fixture with no references file, added with a draft whose reach names a key for a blocker, is added with no reach and its output names that blocker and key, and a fixture whose references hold the key is added with the reach and its output names none left out
- CCI-AC19 (CCI-B23): A draft that fails after its folder was begun leaves a fixture state root with the folders it held, and a failed draft of a gate that holds a draft leaves that draft as it was
