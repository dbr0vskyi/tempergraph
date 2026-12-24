# Checkpoint

## Purpose

How a checkpoint file is read on resume. People who restart long jobs depend on a damaged file being named, not dumped as a trace.

## Behaviours

### CKP-B1 A corrupt checkpoint is refused

WHEN `runner resume` reads a checkpoint file that is not valid JSON THE tool SHALL print one line to standard error that names the file and exit with code 4.

- GIVEN a checkpoint file that holds `{oops` WHEN `runner resume` runs THEN the exit code is 4 and the file is named
- GIVEN a valid checkpoint file WHEN `runner resume` runs THEN the exit code is 0

## Acceptance criteria

- CKP-AC1 (CKP-B1): `runner resume` on a corrupt checkpoint file exits with code 4 and prints one line that names the file
