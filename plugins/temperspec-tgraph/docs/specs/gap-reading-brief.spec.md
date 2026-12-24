# Gap reading brief

## Purpose

What the brief of a reading session of a gap shows of the rule of citations, so that the session writes its citations in a form the check of its gate accepts at its first attempt: one worked example of each way to write a place correctly, the rule in few lines, and no list of the workspace's files. A *gap's reading*, *the check* and the *workspace* are those of [gap-finding-check.spec.md](gap-finding-check.spec.md). The maintainers of the reading step depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `gap-finding-check.spec.md`: what the check accepts and refuses and what the brief tells of it (GFC-B8 to GFC-B10)

## Does not own

- What the check refuses, and that the brief names each refusal and says how a citation and a list of places not read are written: `gap-finding-check.spec.md`
- The reading sessions, their tools and the size of a finding: `parallel-reading.spec.md`

## Behaviours

### GRB-B1 The brief shows one worked example of each way to write a place correctly

WHEN a reading session of a gap is briefed THE workflow SHALL show in its brief one worked example of each of four ways to write a place as the check accepts it ([GFC-B9](gap-finding-check.spec.md)): a path from the root of the workspace or the ending that names one file, lines inside their file, a file that was read and is cited and not listed as not read, and a place not found or a file to be created written as plain text.

- GIVEN the brief of the first attempt of a reading session of a gap WHEN it is read THEN it shows a path that ends one file with its lines after a colon in a code span, lines that end inside their file, a file cited after it was read beside a `Not read:` list that holds only places not found, and a place searched and not found written without a code span

### GRB-B2 The rule of citations takes at most twenty lines

WHEN a reading session of a gap is briefed THE workflow SHALL state what the check refuses, how a citation is written and how places not read are listed in one section of its brief of at most 20 non-blank lines, the worked examples included.

- GIVEN the brief of the first attempt WHEN the non-blank lines of that section are counted THEN there are at most 20
- GIVEN a section of 20 non-blank lines and one of 21 WHEN each is counted against the limit THEN the first meets it and the second does not

### GRB-B3 The brief lists no file of the workspace

WHEN a reading session of a gap is briefed for its first attempt THE workflow SHALL give the same brief for the same task and row whatever files the workspace holds, so that the brief lists none.

- GIVEN two workspaces that hold different files and the same task and row WHEN the first attempt of the reading is briefed in each THEN the two briefs are the same

## Acceptance criteria

- GRB-AC1 (GRB-B1): The prompt of the first attempt of a reading session of a gap, read in a fixture run of an item and not of a retry, shows a path that ends one file with lines after a colon inside a code span, lines inside their file, a cited file beside a `Not read:` list that names no existing file, and a place searched and not found written without a code span
- GRB-AC2 (GRB-B2): In the same prompt the section that states what the check refuses, how a citation is written and how places not read are listed holds at most 20 non-blank lines, and a fixture section of 21 fails the same count
- GRB-AC3 (GRB-B3): The prompts of the first attempt of the same task and row, rendered in two fixture workspaces that hold different files, are equal
