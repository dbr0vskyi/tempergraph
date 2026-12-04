# Package model

Part of the namescan sample project.

## Part 1

- The lock is released when the command ends.
- The command reads its settings from the project file.
- A setting named on the command line wins over the project file.
- Each record is one line of JSON with a time and a kind.
- A missing file is treated as an empty one.

## Part 2

- The state folder is created on first use.
- A command that changes nothing prints nothing.
- A package is found by its declared entry, never by a name the core holds (see the boundary spec's fifth criterion).
- Errors go to standard error and set a non-zero exit code.
- Times are written in UTC.
