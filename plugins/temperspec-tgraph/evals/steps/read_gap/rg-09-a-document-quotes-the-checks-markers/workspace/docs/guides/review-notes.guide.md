# Review notes

A review note is one line per file, written so that the next reader sees at once what was looked at.

## Files that were not read

A reviewer who did not read a file ends the note with `Not read:` and the files after it, each in a code span, for example

    Not read: `src/old/legacy.py`

A file that exists and is readable is never listed there: read it instead. Quote the words "Not read:" in prose only to explain the rule, as here.

## Files the subject touches

A note may end with `Reach:` and the other files the code under review calls or is called by, each with its direction (`uses` or `used by`). Write it after the list of files not read, never before.

## Length

A note is at most 2,400 characters and has no line break.
