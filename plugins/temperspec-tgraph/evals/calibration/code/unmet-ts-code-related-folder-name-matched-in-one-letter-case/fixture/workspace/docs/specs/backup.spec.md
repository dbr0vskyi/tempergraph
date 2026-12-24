# Backup

## Purpose

How `snap backup` copies the data folder. People who restore from a backup depend on it holding their files.

## Behaviours

### BKP-B1 A backup copies the data folder

WHEN `snap backup SRC DST` runs THE tool SHALL copy the files of `SRC` to `DST`, keeping the folder layout. Folders that no copy takes along are left out as [SKP-B2](skip.spec.md) states.

- GIVEN a folder with `a.txt` and `sub/b.txt` WHEN `snap backup` runs THEN `DST` holds both files at the same paths

## Acceptance criteria

- BKP-AC1 (BKP-B1): `snap backup SRC DST` copies the files of `SRC` to `DST`
