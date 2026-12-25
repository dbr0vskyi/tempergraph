# Author verify report

## Purpose

A person, a test and a reader of a log have only the report of `author verify` to go on when a rung of the ladder did not run. This spec owns what the report says about such a rung: which rung stopped the ladder and the codes of its findings, in the `--json` document and in the person's text, so that a skipped rung is understood from the report alone. It also owns which records the ladder leaves untouched when nothing in them changed, and what it says about how far it measured the judges. A seed pair is one seed and one criterion the seed has an expected status for. A seed grading reaches a pair by the two judge sessions of its seed, or by carrying the seed's recorded pass, and the pair got its expected status when both sessions gave it or the pass was carried.

## Depends on

- `blueprint-and-scaffold.spec.md`: the ladder, its rungs, their states and findings (SCF-B18), the seeds of rung 8 and their recorded passes (SCF-B19), the stamp and the `verify` record of rung 10 (SCF-B21)
- `version-metadata.spec.md`: the stamp and its `stamped_at` (VER-B16)
- `judge-calibration.spec.md`: the state of a judged gate (JCL-B17), as `evals bar` reports it
- `command-run-reuse.spec.md`: a command's earlier result is reused only on a tree of the same content (CRR-B1)

## Does not own

- The order of the rungs, what each rung checks and what makes a rung fail: `blueprint-and-scaffold.spec.md`
- The `engine` and `source` fields that the same JSON report carries: `engine-identity.spec.md`

## Behaviours

### AVR-B1 A later rung names the failed rung in the JSON report

WHEN the ladder of `author verify` ([SCF-B18](blueprint-and-scaffold.spec.md)) stops at a failed rung THE engine SHALL give the row of every later rung in the `--json` report a `stopped_by` object that holds the `rung` and `name` of the failed rung's own row and, as `codes`, the `code` of each of its findings, once each, in the order of those findings.

- GIVEN a package whose units are in another order than its blueprint's WHEN `author verify --json` runs THEN rung 2 fails, the row of each of rungs 3 to 10 holds a `stopped_by` object with `rung` 2 and the code of rung 2's finding in `codes`, and no row of rungs 1 and 2 holds one
- GIVEN a failed rung whose findings carry the codes `a`, `b` and `a` in that order WHEN `author verify --json` runs THEN the `codes` of each later row are `["a", "b"]`
- GIVEN a package that passes rungs 1 to 7 and 10 WHEN `author verify --json` runs without `--judge-seeds` or `--trial` THEN rungs 8 and 9 are skipped and no row holds a `stopped_by` object

### AVR-B2 A later rung names the failed rung in the text report

WHEN `author verify` prints its text for a ladder that stopped at a failed rung THE engine SHALL name, on the line of every later rung, the failed rung's number and name and the code of each of its findings.

- GIVEN a package whose units are in another order than its blueprint's WHEN `author verify` runs without `--json` THEN the line of each of rungs 3 to 10 names rung 2, its name and the code of its finding
- GIVEN a failed rung whose findings carry the codes `a` and `b` WHEN `author verify` runs without `--json` THEN the line of each later rung names both codes

### AVR-B3 A verification that finds nothing changed writes nothing

WHEN `author verify` reaches the point where it would write `stamp.json` (rung 10) or the `verify` record of `authoring.json`, and the record already on disk holds the same content as the one it would write, its time field (`stamped_at`, `verify.at`) apart, THE engine SHALL leave that file as it is, byte for byte and untouched, and name it in `unchanged` in the `--json` report. WHEN the content differs (a digest, a version, a list, a rung's state, a trial or seed record) THE engine SHALL write the file with the time of that write. The time of a record therefore says when its current content was first recorded, not when it was last verified; no reader treats the time as a freshness window, so a record verified again and again with the same content keeps its first time. The same holds for the stamp that `upgrade-check --stamp` writes ([VER-B16](version-metadata.spec.md)).

- GIVEN a package verified once WHEN `author verify --json` runs again with no change THEN `stamp.json` and `authoring.json` keep their bytes and modification times, both keep their first time, and `unchanged` lists `stamp.json` and `authoring.json`
- GIVEN a verified package whose shape then changes WHEN `author verify` runs THEN `stamp.json` is rewritten with a new `stamped_at`, and `authoring.json`, whose `verify` content (`ok`, `rungs`) is as it was, keeps its bytes and its `verify.at`, and `unchanged` lists `authoring.json` only
- GIVEN a verified package whose `verify` record holds another state for one rung WHEN `author verify` runs and the stamp's content is as it was THEN `authoring.json` is rewritten with a new `verify.at`, `stamp.json` keeps its bytes and `unchanged` lists only `stamp.json`

### AVR-B4 A verification says what it did not measure

WHEN `author verify` ends, with any result, THE engine SHALL state in the `--json` report and in the `verify` record of `authoring.json` a `measured` object: `status`; `judge_seeds` and `trial`, the states of rungs 8 and 9; `judges`, each judged gate with the state `evals bar` gives it ([JCL-B17](judge-calibration.spec.md)), read model-free from the package's scores; and `measure_with`, the flags `--judge-seeds` and `--trial --case <id>`.

- GIVEN a package that passes with rungs 8 and 9 skipped WHEN `author verify` runs THEN it exits 0 and each judged gate of `measured` is listed `unscored`
- GIVEN that package verified once more with nothing changed WHEN it runs THEN `authoring.json` keeps its bytes, the object holding no time (AVR-B3)

### AVR-B5 A verification with no seed pair to grade reads not measured

WHEN a verification ends with no seed grading, or with one that has no seed pair to reach, THE engine SHALL give `measured` the status `not_measured`.

- GIVEN `author verify` run without `--judge-seeds` WHEN it ends THEN the status is `not_measured`
- GIVEN a package whose judged criteria have no seed WHEN `author verify --judge-seeds` ends THEN the status is `not_measured`

### AVR-B6 A grading with every pair at its expected status reads measured

WHEN a seed grading of one or more seed pairs reaches them all and each got its expected status THE engine SHALL give `measured` the status `measured` where rungs 8 and 9 passed and else `partly_measured`.

- GIVEN every pair with its expected status and rungs 8 and 9 passed WHEN it ends THEN the status is `measured`
- GIVEN every pair with its expected status and rung 9 not asked WHEN it ends THEN the status is `partly_measured`
- GIVEN a criterion with no seed, so that rung 8 fails, and every other pair with its expected status WHEN it ends THEN the status is `partly_measured`

### AVR-B7 A grading with a pair graded otherwise has a status of its own

WHEN a seed grading reaches every seed pair and one of them did not get its expected status THE engine SHALL give `measured` a status of its own, with the number of pairs that got their expected status and the number that did not.

- GIVEN eight pairs of which one is graded `MET` where `UNMET` is expected WHEN the grading ends THEN the status is neither `measured`, `partly_measured`, `not_measured` nor `interrupted`, and the counts are 7 and 1

### AVR-B8 A grading that did not finish reads interrupted

WHEN a seed grading stops before it reached every seed pair, by its cap, a killed process or an error, or when a judge session of a seed gave no readable answer, so that nothing of that seed was judged, THE engine SHALL leave `measured.status` as `interrupted` in the `verify` record and in any report it still prints.

- GIVEN a grading killed after its first gate WHEN the record is read THEN `measured.status` is `interrupted`
- GIVEN a cap that stops the grading before its last pair is reached WHEN `author verify --judge-seeds` ends THEN the report and the record read `interrupted`
- GIVEN a seed whose judge session returns no readable answer WHEN the grading ends THEN the pairs of that seed count neither as expected nor as otherwise and the status is `interrupted`, not `misgraded`

### AVR-B9 The closing line follows the status

WHEN `author verify` prints its text THE engine SHALL end it with a line that says what `measured.status` says, with the gate states, naming both flags for `not_measured` and both counts for pairs graded otherwise.

- GIVEN a status `not_measured` WHEN the text ends THEN its last line names `--judge-seeds` and `--trial --case <id>`
- GIVEN pairs graded otherwise WHEN the text ends THEN its last line holds both counts and `ok` and the exit code are those that the rungs give

## Acceptance criteria

- AVR-AC1 (AVR-B1): An engine fixture package whose units are in another order than its blueprint's, verified with `--json`, fails at rung 2, holds on each of rungs 3 to 10 a `stopped_by` object with `rung` 2, the `name` of rung 2's row and the code of rung 2's finding in `codes`, and holds none on rungs 1 and 2
- AVR-AC2 (AVR-B1): An engine fixture whose failed rung reports findings with the codes `a`, `b` and `a` in that order gives each later row the `codes` `["a", "b"]`
- AVR-AC3 (AVR-B1): An engine fixture package that passes rungs 1 to 7 and 10 and is verified with `--json` without `--judge-seeds` or `--trial` holds no `stopped_by` object on any row
- AVR-AC4 (AVR-B2): An engine fixture package whose units are in another order than its blueprint's, verified without `--json`, prints on the line of each of rungs 3 to 10 the number 2, the name of rung 2 and the code of its finding
- AVR-AC5 (AVR-B3): An engine fixture package verified twice with no change in between keeps the bytes and modification times of `stamp.json`, `authoring.json` and both diagram files, keeps the first `stamped_at` and `verify.at`, and the second `--json` report lists `stamp.json` and `authoring.json` in `unchanged` and the first lists none
- AVR-AC6 (AVR-B3): An engine fixture package whose shape changes after a verification has its `stamp.json` rewritten by the next one with a new `stamped_at` and `authoring.json` kept with its `verify.at`, and one whose `verify` record alone holds another rung state has `authoring.json` rewritten with a new `verify.at` while `stamp.json` keeps its bytes
- AVR-AC7 (AVR-B4, AVR-B5, AVR-B9): An engine fixture package verified without `--judge-seeds` or `--trial` exits 0, holds `measured` in its report and its record with status `not_measured` and each judged gate `unscored`, and prints the closing line naming both flags
- AVR-AC8 (AVR-B6, AVR-B9): The status is `measured` for rungs 8 and 9 passed and `partly_measured` where every pair got its expected status and either the trial did not pass (skipped or waiting) or rung 8 failed for a criterion with no seed, and the closing line differs for each status
- AVR-AC9 (AVR-B4): A second verification of that package keeps the bytes of `authoring.json` and `stamp.json`, and a record whose `measured` differs is rewritten with a new `verify.at`
- AVR-AC10 (AVR-B7, AVR-B9): An engine fixture whose stand-in judge grades one seed pair wrong gives a status of its own with both counts in the report, the record and the closing line, and the exit code of a failed rung
- AVR-AC11 (AVR-B5, AVR-B8): An engine fixture whose grading is stopped by its cap, one stopped before its first pair and one whose process is killed during it leave the record reading `interrupted`, and one with no seed pair reads `not_measured`
