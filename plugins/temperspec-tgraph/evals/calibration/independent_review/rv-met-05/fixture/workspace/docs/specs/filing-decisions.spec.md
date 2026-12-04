# Filing decisions

Part of the alertdigest sample project.

## Part 1

- The command reads its settings from the project file.
- A setting named on the command line wins over the project file.
- Each record is one line of JSON with a time and a kind.
- A missing file is treated as an empty one.
- An alert files when it names a failing reading, a tool or an error class.
- The state folder is created on first use.

## Part 2

- A command that changes nothing prints nothing.
