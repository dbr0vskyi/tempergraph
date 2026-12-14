# Findings of a failing check

## Purpose

A unit's check can fail several criteria at once, and the criteria need not have anything to do with each other. This spec states that each criterion a failing check names gets a finding of its own, so that the loop counts, files and compares the failure of one criterion apart from the failure of another. How a failed check becomes a finding of its unit, with its count and its repeats, stays with [friction-causes](friction-causes.spec.md). Maintainers who triage the loop's issues and the owners of workflows depend on it to see which criterion of a check kept failing.

## Depends on

- `friction-causes.spec.md`: a failed check that is not environmental is a repeat of its unit and item (FRC-B17)
- `friction-filing-decisions.spec.md`: the criterion ids a finding holds as failed (FFD-B20)
- `self-improvement.spec.md`: the fingerprint of a finding (SIL-B2)

## Does not own

- Which records make a failing check a finding, its count and its repeats: `friction-causes.spec.md`
- Which issue a finding files to and how findings of one cause share an issue: `loop-issues.spec.md`
- Which findings file at all: `friction-filing-decisions.spec.md`

## Behaviours

### CFF-B1 A failing check that names several criteria gives one finding for each

WHEN the failing checks of a unit that are not environmental name two or more different criterion ids as failed in a segment THE loop SHALL make the finding `check_fail:<unit>` ([FRC-B17](friction-causes.spec.md)) once for each id, counted from the checks that name that id, holding that id alone as `failed` ([FFD-B20](friction-filing-decisions.spec.md)) and a fingerprint of its own ([SIL-B2](self-improvement.spec.md)).

- GIVEN a unit whose check failed `a` and `b` and then passed WHEN the segment exits THEN two `check_fail:<unit>` findings hold `failed` `a` and `failed` `b`, each of count 1 and with a fingerprint of its own
- GIVEN a unit whose first check failed `a` and `b` and whose second failed `a` WHEN the segment exits THEN the finding of `a` holds count 2 and that of `b` count 1
- GIVEN a unit whose checks failed `a` and `b` and repeated WHEN the segment exits THEN each of the two findings holds the unit's repeat class and signals ([RPC-B1](repeat-classes.spec.md)), as the unit's repeats are not those of one id
- GIVEN a unit whose check failed `a` alone, or with no criterion id, WHEN the segment exits THEN one `check_fail:<unit>` finding holds `failed` `a` or none, as FRC-B17 says

## Acceptance criteria

- CFF-AC1 (CFF-B1): A fixture unit whose check fails the criteria `a` and `b` and then passes leaves two `check_fail:<unit>` findings holding `failed` `a` and `b`, each of count 1 and with a fingerprint of its own, one whose second check also fails `a` leaves counts 2 and 1, and one whose check fails `a` alone or with no criterion id leaves one finding
