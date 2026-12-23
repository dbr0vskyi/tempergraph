# Skipped folders

## Purpose

Which folders no copy of the data folder takes along. People who keep secrets in a folder depend on it never leaving the machine.

## Behaviours

### SKP-B1 Skipped names are listed in one place

WHEN a command needs the names of folders to leave out THE tool SHALL read them from `SKIPPED` in `src/snap/names.py`.

- GIVEN the list `SKIPPED` WHEN a copy starts THEN it uses that list

### SKP-B2 A skipped folder is left out in any letter case

WHEN any code in `src/snap/backup.py` or `src/snap/export.py` copies a folder tree THE tool SHALL leave out each folder whose name equals a name of `SKIPPED` in any letter case, so that `private`, `Private` and `PRIVATE` are all left out.

- GIVEN a folder named `Private` inside the data folder WHEN it is copied THEN its files are not in the copy

## Acceptance criteria

- SKP-AC1 (SKP-B2): A copy of the data folder leaves out `private`, `Private` and `PRIVATE`
