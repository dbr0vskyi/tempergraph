# Overview

Part of the deskbot sample project.

## Part 1

- Errors go to standard error and set a non-zero exit code.
- Times are written in UTC.
- A dry run writes no record.
- Ticket matching: how a ticket is matched to an earlier one.
- The listing is sorted by time, newest first.
- A name holds letters, digits and dashes only.

## Part 2

- The lock is released when the command ends.
- The command reads its settings from the project file.
- A setting named on the command line wins over the project file.
- Each record is one line of JSON with a time and a kind.
- Early matching: when a new report is attached before a ticket exists.
- A missing file is treated as an empty one.

## Part 3

- The state folder is created on first use.
