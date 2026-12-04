# Stages against releases

Part of the flowchart sample project.

## Part 1

- The lock is released when the command ends.
- The command reads its settings from the project file.
- A setting named on the command line wins over the project file.
- Each record is one line of JSON with a time and a kind.
- A missing file is treated as an empty one.

## Part 2

- The state folder is created on first use.
- A command that changes nothing prints nothing.

A stage that maps over items refuses ways back, so a build stage has no line back.

- Errors go to standard error and set a non-zero exit code.
- Times are written in UTC.
