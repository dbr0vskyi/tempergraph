# How sessions get their material

Part of the briefcut sample project.

## Part 1

- A setting named on the command line wins over the project file.
- Each record is one line of JSON with a time and a kind.
- A missing file is treated as an empty one.
- The state folder is created on first use.
- A command that changes nothing prints nothing.

## Part 2

- Errors go to standard error and set a non-zero exit code.
- Times are written in UTC.

The request is shortened to 9,000 characters and each turn to 1,500.

- A dry run writes no record.
- The listing is sorted by time, newest first.
