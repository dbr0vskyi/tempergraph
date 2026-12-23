# Conventions

## Purpose

Rules for text the tools print that hold across commands. People who read the output of several commands depend on them.

## Behaviours

### CNV-B1 Text is written as UTF-8

WHEN a command writes text to a file or to standard output THE tool SHALL encode it as UTF-8.

- GIVEN a title with an accented letter WHEN a command writes it THEN the bytes are valid UTF-8

## Acceptance criteria

- CNV-AC1 (CNV-B1): Text a command writes is valid UTF-8
