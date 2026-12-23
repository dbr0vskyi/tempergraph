# Stamp

## Purpose

How `stamp` adds a header line to files. People who run it over a source tree depend on being able to look before it writes.

## Behaviours

### STM-B1 A dry run writes nothing

WHEN `stamp` is run with `--dry-run` THE tool SHALL print the name of each file it would change, one per line, and write no file.

- GIVEN two files without a header WHEN `stamp --dry-run` runs THEN both names are printed and both files are unchanged
- GIVEN the same files WHEN `stamp` runs without the option THEN both files get the header

## Acceptance criteria

- STM-AC1 (STM-B1): `stamp --dry-run` prints the names of the files it would change and writes nothing
