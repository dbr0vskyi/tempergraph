# Author verify report

## Purpose

A person, a test and a reader of a log have only the report of `author verify` to go on when a rung of the ladder did not run. This spec owns what the report says about such a rung: which rung stopped the ladder and the codes of its findings, in the `--json` document and in the person's text, so that a skipped rung is understood from the report alone.

## Depends on

- `blueprint-and-scaffold.spec.md`: the ladder, its rungs, their states and findings (SCF-B18)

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

## Acceptance criteria

- AVR-AC1 (AVR-B1): An engine fixture package whose units are in another order than its blueprint's, verified with `--json`, fails at rung 2, holds on each of rungs 3 to 10 a `stopped_by` object with `rung` 2, the `name` of rung 2's row and the code of rung 2's finding in `codes`, and holds none on rungs 1 and 2
- AVR-AC2 (AVR-B1): An engine fixture whose failed rung reports findings with the codes `a`, `b` and `a` in that order gives each later row the `codes` `["a", "b"]`
- AVR-AC3 (AVR-B1): An engine fixture package that passes rungs 1 to 7 and 10 and is verified with `--json` without `--judge-seeds` or `--trial` holds no `stopped_by` object on any row
- AVR-AC4 (AVR-B2): An engine fixture package whose units are in another order than its blueprint's, verified without `--json`, prints on the line of each of rungs 3 to 10 the number 2, the name of rung 2 and the code of its finding
