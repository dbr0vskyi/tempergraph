# Bot tickets

Part of the deskbot sample project.

## Part 1

- Each record is one line of JSON with a time and a kind.
- A missing file is treated as an empty one.
- The state folder is created on first use.
- A command that changes nothing prints nothing.
- Errors go to standard error and set a non-zero exit code.

## Part 2

- Times are written in UTC.
- Each ticket holds the sections summary, steps and suggested fix, with text under each.
- A dry run writes no record.
- The listing is sorted by time, newest first.
