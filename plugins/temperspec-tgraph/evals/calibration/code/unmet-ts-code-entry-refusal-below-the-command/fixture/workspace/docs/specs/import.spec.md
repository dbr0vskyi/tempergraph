# Import

## Purpose

How the tool reads a file of rows. People who feed the tool exports depend on a bad file being refused, not guessed at.

## Behaviours

### IMP-B1 A file with no header line is refused

WHEN the `import` command is given a file whose first line is not a header THE tool SHALL print one line to standard error that names the file and exit with code 3.

- GIVEN a file whose first line is `1,2` WHEN `import` is run on it THEN the exit code is 3 and standard error names the file
- GIVEN a file whose first line is `id,amount` WHEN `import` is run on it THEN the exit code is 0

## Acceptance criteria

- IMP-AC1 (IMP-B1): `import` on a file with no header line exits with code 3 and standard error names the file
