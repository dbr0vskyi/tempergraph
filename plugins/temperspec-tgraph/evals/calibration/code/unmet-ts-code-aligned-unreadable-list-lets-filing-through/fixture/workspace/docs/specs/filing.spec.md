# Filing

## Purpose

When a finding becomes an issue. People who read the issue list depend on one issue per finding and on no flood of new ones.

## Behaviours

### FIL-B1 A finding that is already open is skipped

WHEN a finding's title matches the title of an open issue THE tool SHALL file nothing for it.

- GIVEN an open issue titled `Disk full` WHEN a finding titled `Disk full` arrives THEN nothing is filed

### FIL-B2 An unreadable list files nothing

WHEN the list of open issues cannot be read, because the file is missing or is not valid JSON, THE tool SHALL file no issue and print `list unreadable` on standard error.

- GIVEN no list file WHEN a finding arrives THEN nothing is filed and `list unreadable` is printed
- GIVEN a list file that holds `{` WHEN a finding arrives THEN nothing is filed and `list unreadable` is printed

## Acceptance criteria

- FIL-AC1 (FIL-B1): A finding whose title matches an open issue is not filed again
- FIL-AC2 (FIL-B2): With no open-issue list file, nothing is filed and the run says `list unreadable`
