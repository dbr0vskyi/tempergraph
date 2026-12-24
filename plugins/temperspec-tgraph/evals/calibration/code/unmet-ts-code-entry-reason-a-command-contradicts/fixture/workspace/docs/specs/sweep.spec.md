# Sweep

## Purpose

How old archives are removed. People who run `sweep` from a timer depend on it keeping recent archives.

## Behaviours

### SWP-B1 Archives older than 30 days are removed

WHEN `sweep` runs THE tool SHALL delete each archive older than 30 days and keep every other archive.

- GIVEN an archive 31 days old WHEN `sweep` runs THEN it is deleted
- GIVEN an archive 30 days old WHEN `sweep` runs THEN it is kept

## Acceptance criteria

- SWP-AC1 (SWP-B1): `sweep` deletes an archive older than 30 days and keeps one that is 30 days old or newer
