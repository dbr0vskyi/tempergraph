# Gate source

## Purpose

Where a gate command's result comes from. Repositories that keep a trusted service depend on a step not being able to name its own answer.

## Behaviours

### GATE-B1 A declared source answers for its command

WHEN a gate command has a declared source THE tool SHALL take the result from that source and not run the command on the machine.

- GIVEN a command declared with a source WHEN the gate runs THEN the result is the source's answer and the command did not run

### GATE-B2 Nothing a step writes decides the source

WHEN the tool looks up the declared source of a command THE tool SHALL read the declaration from the base commit (`base_file`) and from no file in the working folder, so that nothing a step writes decides where a result comes from.

- GIVEN a step that adds a declaration to the working folder WHEN the gate runs THEN that declaration is not used

## Acceptance criteria

- GATE-AC1 (GATE-B1): A gate command with a declared source takes its result from that source and does not run on the machine
