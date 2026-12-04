# Overview

Part of the alertdigest sample project.

## Part 1

- Errors go to standard error and set a non-zero exit code.
- Times are written in UTC.
- A dry run writes no record.
- The listing is sorted by time, newest first.
- A name holds letters, digits and dashes only.
- Alert kinds: the kinds of alert the digest makes from a station's records, and what each covers.

## Part 2

- The lock is released when the command ends.
- The command reads its settings from the project file.
- A setting named on the command line wins over the project file.
- Alert kinds: the kinds of alert the digest makes from a station's records.
- Each record is one line of JSON with a time and a kind.
- A missing file is treated as an empty one.
