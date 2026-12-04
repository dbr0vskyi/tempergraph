# Overview

Part of the buildturn sample project.

## Part 1

- Errors go to standard error and set a non-zero exit code.
- Times are written in UTC.
- Killed commands: what a job does when the machine kills one of its commands.
- A dry run writes no record.
- The listing is sorted by time, newest first.
- A name holds letters, digits and dashes only.

## Part 2

- The lock is released when the command ends.
- The command reads its settings from the project file.
- A setting named on the command line wins over the project file.
- Killed commands: what a job does when a command is killed.
- Each record is one line of JSON with a time and a kind.
- A missing file is treated as an empty one.
