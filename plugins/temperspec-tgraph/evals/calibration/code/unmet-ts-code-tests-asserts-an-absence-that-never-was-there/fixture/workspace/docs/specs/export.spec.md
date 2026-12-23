# Export

## Purpose

What the exported file holds. People who share the file depend on it not revealing where the reports live on their machine.

## Behaviours

### EXP-B1 The home folder is replaced by a tilde

WHEN a row is exported and its path lies under the home folder THE tool SHALL write the path with `~` in place of the home folder.

- GIVEN the home folder `/people/ada` and a row with path `/people/ada/reports/a.txt` WHEN it is exported THEN the exported path is `~/reports/a.txt`
- GIVEN a row with a path outside the home folder WHEN it is exported THEN the path is written as it is

## Acceptance criteria

- EXP-AC1 (EXP-B1): An exported row whose path lies under the home folder shows `~` in place of the home folder
