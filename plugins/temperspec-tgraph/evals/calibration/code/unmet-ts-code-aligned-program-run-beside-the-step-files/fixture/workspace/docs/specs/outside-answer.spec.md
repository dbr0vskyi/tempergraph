# Outside answer

## Purpose

How the program that answers for a gate command is started. Repositories that declare such a program depend on a step not being able to stand in for it.

## Behaviours

### OUT-B1 The program's output is the answer

WHEN a gate command has an answering program THE tool SHALL start the program and read its standard output as the answer.

- GIVEN a program that prints `ok` WHEN the gate runs THEN the answer is `ok`

### OUT-B2 The program runs from a pristine copy of the base commit

WHEN the tool starts the answering program THE tool SHALL start it from a pristine copy of the base commit (`base_copy`), with the working folder as its working folder only, so that no file a step wrote beside the program is loaded.

- GIVEN a step that adds a file beside the program that the program imports WHEN the gate runs THEN the added file is not loaded

## Acceptance criteria

- OUT-AC1 (OUT-B1): The program that answers for a gate command is started and its output is read as the answer
