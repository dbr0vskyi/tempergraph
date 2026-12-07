# Dry run drafts

Part of the remindly sample project.

## Part 1

- A command that changes nothing prints nothing.
- Errors go to standard error and set a non-zero exit code.
- Times are written in UTC.
- A dry run writes no record.
- The listing is sorted by time, newest first.

## Part 2

- A name holds letters, digits and dashes only.
- The lock is released when the command ends.
- Open question: a draft can differ from a send when a closed duplicate is attached or the day's note limit is reached.
- The command reads its settings from the project file.
- A setting named on the command line wins over the project file.
- Each record is one line of JSON with a time and a kind.

## Part 3

- A missing file is treated as an empty one.
- The state folder is created on first use.
- A command that changes nothing prints nothing.
- Errors go to standard error and set a non-zero exit code.
- A customer that matches an open reminder leaves one `would_note` record.
- Times are written in UTC.

## Part 4

- A dry run writes no record.
