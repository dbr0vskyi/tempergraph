# Files a case's workspace holds

## Purpose

A workflow package can install files, such as rules, into the repository a run works on, where a judge of a run finds them. A calibration case, a seed and a step case bring only their own workspace. This spec covers how a package declares the files it installs, how a case's workspace holds them, and where a judge session on a calibration case or a seed still differs from a judge of a run. Each difference follows from what a case is. No run stands behind it, so it has no facts of a run's workspace, no earlier rounds, rulings or readers. The package folder holds the labels of the cases, which a judge of one must not read. A round of a case is one session, so that an answer that cannot be read is counted and not asked for a second time.

## Depends on

- `judge-calibration.spec.md`: calibration cases and what an unreadable judgement counts as (JCL-B1, JCL-B9)
- `judge-and-verdict.spec.md`: the re-read of a run's judge (JDG-B17)
- `blueprint-and-scaffold.spec.md`: seeds and their recorded passes (SCF-B19)
- `eval-step-cases.spec.md`: the repository of a step trial (EVS-B30)
- `workflow-package.spec.md`: the engine manifest and its `manifest` error (PKG-B13)

## Does not own

- What a score binds to, the installed files' digest among it, and why a score reads stale: `judge-calibration.spec.md`

## Behaviours

### CWS-B1 A case's workspace holds the installed files

WHEN the engine builds the workspace of a calibration case, a seed or a step case of a package whose `tempergraph.json` ([PKG-B13](workflow-package.spec.md)) lists `installed_files` THE engine SHALL place each file that an entry's glob `files`, relative to the package folder, matches in the entry's repository folder `into`, under its file name, as part of the starting state.

- GIVEN an entry of `files` `rules/*.md` and `into` `conventions` WHEN a step trial starts ([EVS-B30](eval-step-cases.spec.md)) THEN each matched rule file is in `conventions/`
- GIVEN a package that lists no `installed_files` WHEN a case's judge session starts THEN the workspace holds the case's own files only

### CWS-B2 An entry that leads outside is refused

WHEN an entry of `installed_files` holds an absolute path or a `..`, or its folder `into` is or lies under `.git` or `.tempergraph`, THE engine SHALL report the error `manifest` naming the entry.

- GIVEN `into` `../conventions` WHEN the package is validated THEN `manifest` names that entry
- GIVEN `into` `.claude/rules/pkg` WHEN the package is validated THEN the entry is accepted

### CWS-B3 A case's own file is kept

WHEN a case's own workspace holds a file at the path of an installed file THE engine SHALL keep the case's file.

- GIVEN a case whose workspace holds `conventions/a.md` and a package that installs `rules/a.md` there WHEN its judge session starts THEN the judge finds the case's `a.md`

### CWS-B4 An installed file is no change of the case

WHEN the engine lists the files changed in a case's workspace THE engine SHALL name no installed file that no session changed.

- GIVEN a step trial whose step writes one file WHEN its changed files are listed THEN that file is named and no installed file is

### CWS-B5 A judge of a case reads no package folder

WHEN the engine runs a judge session on a calibration case or a seed THE engine SHALL let the session read no file of the workflow package beyond those placed in its workspace.

- GIVEN a case of a package that holds its labels beside the case WHEN a judge session runs on it THEN no path of the package folder is readable to it

### CWS-B6 A judge of a case is told nothing of a run

WHEN the engine runs a judge session on a calibration case or a seed THE engine SHALL give it no facts of a run's workspace, no feedback, rulings or reason for a visit, no earlier blockers and no reader lines.

- GIVEN a gate whose judge declares readers WHEN a case of it is scored THEN the judge's prompt holds no reader line

### CWS-B7 A case is graded at the level that is scored

WHEN the engine runs a judge session on a calibration case or a seed THE engine SHALL run it on the alias and effort of the level it grades, never on those a run would pick for the risk of a change.

- GIVEN a gate that raises its judge's effort for a risky change WHEN a case of it is scored at the default level THEN the session runs on the default effort

### CWS-B8 A round of a case is one session

WHEN a judge session on a calibration case or a seed returns an answer that cannot be read, or that the guard discards, THE engine SHALL start no second session for that round, neither a re-ask nor a re-read ([JCL-B1](judge-calibration.spec.md), [JDG-B17](judge-and-verdict.spec.md)).

- GIVEN a judge that returns text that does not parse WHEN a case is scored for one round THEN one session starts for it

### CWS-B9 A seed pass holds for the files it saw

WHEN the installed files differ from those that a recorded seed pass ([SCF-B19](blueprint-and-scaffold.spec.md)) was graded with THE engine SHALL treat that pass as not recorded.

- GIVEN a recorded pass and an installed rule file edited since WHEN seeds are graded THEN that seed is graded
- GIVEN a package that declares no installed files WHEN its seeds are graded THEN each recorded pass that its key still matches is carried

## Acceptance criteria

- CWS-AC1 (CWS-B1, CWS-B3, CWS-B4): On a fixture package that declares rule files, a calibration case's judge session and a step trial find each declared file in its folder, a file that the case holds itself is kept, and no installed file is listed as changed
- CWS-AC2 (CWS-B1): On a fixture package that declares none, a judge session of a case finds only the case's own files
- CWS-AC3 (CWS-B2): An entry with `..`, an absolute path or a folder that is `.git` or lies under `.tempergraph` makes validation report `manifest` naming the entry
- CWS-AC4 (CWS-B5, CWS-B6, CWS-B7, CWS-B8): On a stand-in executor that records its requests, a judge session of a calibration case reads no package folder, holds nothing of a run, runs at the level scored, and an unreadable answer starts no second session
- CWS-AC5 (CWS-B9): After a declared file is edited a seed grading grades a seed that had a pass, and on a package that declares none the recorded pass is carried
