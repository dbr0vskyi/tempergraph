# A duplicate close pins a cause

Part of the pingboard sample project.

## Part 1

- A command that changes nothing prints nothing.
- Errors go to standard error and set a non-zero exit code.
- Times are written in UTC.

The current code decides a duplicate close in the sender module, lines 212-219, and reads the closing note in the host module, lines 88-97.

- A dry run writes no record.
- The listing is sorted by time, newest first.
