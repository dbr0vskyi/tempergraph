# Daily ticket cap

Part of the quotaguard sample project.

## Part 1

- Times are written in UTC.
- A dry run writes no record.
- The listing is sorted by time, newest first.
- A name holds letters, digits and dashes only.
- The lock is released when the command ends.
- WHEN no file sets `send.daily_cap` THE command `settings show` SHALL print it as 4 from the `built-in` layer.

## Part 2

- The command reads its settings from the project file.
- A setting named on the command line wins over the project file.
