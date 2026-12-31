# Gap reading brief

## Purpose

What the brief of a reading session of a gap shows of the rule of citations, so that the session writes its citations in a form the check of its gate accepts at its first attempt: one worked example of each way to write a place correctly, the rule in few lines, and no list of the workspace's files; what it tells of where a citation comes from, so that the session cites a place only from what it opened; and what it tells of a claim of absence, so that the session writes one only after a search that the claim names. A *claim of absence* is a statement that nothing exists, that something is the only one or that a thing lacks a part; a `Not answered:` line is one. A *gap's reading*, a *finding*, *the check* and the *workspace* are those of [gap-finding-check.spec.md](gap-finding-check.spec.md). The maintainers of the reading step depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `gap-finding-check.spec.md`: what the check accepts and refuses (GFC-B2 to GFC-B5) and what the brief tells of it (GFC-B8 to GFC-B10), and the brief of a retry (GFC-B14)
- `owner-questions.spec.md`: the opening words of the finding of an uncertainty row (OWQ-B11)

## Does not own

- What the check refuses, and that the brief names each refusal and says how a citation and a list of places not read are written: `gap-finding-check.spec.md`
- The reading sessions, their tools and the size of a finding: `parallel-reading.spec.md`
- What a finding names when it found nothing, and what the judge of a reading grades it on: `parallel-reading.spec.md`
- What a judge is told to open with the read tool before it grades: `judge-reading.spec.md`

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

### GRB-B4 A claim of absence follows a search of its own words

WHEN a reading session of a gap is briefed THE workflow SHALL give it, in the steps of its procedure, the rule that it writes a claim of absence, or carries one over from an earlier attempt, only after it has searched the claim's own words and other names for the same thing across the kinds of files the workspace holds and has read around each hit that bears on the claim, with the reason for the rule.

- GIVEN the brief of the first attempt WHEN its procedure is read THEN it tells the session, with the reason for the rule, to search the claim's own words and other names for the same thing across the kinds of files the workspace holds and to read around each hit that bears on the claim before it writes that nothing exists, that something is the only one or that a thing lacks a part
- GIVEN the same brief WHEN it is read THEN it says that a `Not answered:` line ([OWQ-B11](owner-questions.spec.md)) is such a claim
- GIVEN the brief of a retry ([GFC-B14](gap-finding-check.spec.md)) WHEN its procedure is read THEN it tells the session the same and to search before it carries over a claim of absence that the earlier attempt reported

### GRB-B5 A claim of absence names its search in its own sentence

WHEN a reading session of a gap is briefed THE workflow SHALL tell it to name the terms and folders it searched in the sentence of each claim of absence it writes.

- GIVEN the brief of the first attempt WHEN its procedure is read THEN it tells the session to write each claim of absence, with the terms and folders searched for it, in one sentence
- GIVEN the brief of a retry WHEN its procedure is read THEN it tells the session the same

### GRB-B6 A claim of absence goes no wider than its search

WHEN a reading session of a gap is briefed THE workflow SHALL tell it to word each claim of absence no wider than the search the claim names, and to write what the files it opened show in place of the claim when it searched less than GRB-B4 asks.

- GIVEN the brief of the first attempt WHEN its procedure is read THEN it tells the session that it writes what the files it opened show, and no claim of absence, when it searched less than GRB-B4 asks
- GIVEN the brief of a retry WHEN its procedure is read THEN it tells the session the same

### GRB-B7 Reading stops only after the claims of absence have met the rule

WHEN a reading session of a gap is briefed THE workflow SHALL tell it, in the step that tells it to stop reading once its row has its answer, to stop only after each claim of absence it writes has met GRB-B4 to GRB-B6.

- GIVEN the brief of the first attempt WHEN the step that tells the session to stop reading is read THEN it says that the session stops only after its claims of absence have met the rule
- GIVEN the brief of a retry WHEN the same step is read THEN it says the same

### GRB-B8 A citation comes from a place the session opened

WHEN a reading session of a gap is briefed THE workflow SHALL give it the rule that it cites a place only after opening it with the read tool at the lines it cites, and takes the lines and ids of the citation from what it opened and never from a search hit or an earlier attempt, with the reason for the rule.

- GIVEN the brief of the first attempt and the brief of a retry WHEN each is read THEN each tells the session to open each file it cites in a code span outside a `Not read:` list with the read tool at the lines it cites before it writes its finding, to copy lines and ids from what it opened and never from a search hit or an earlier attempt, and gives the reason that the check opens every place a finding cites and refuses a citation whose file, lines or id the place does not hold ([GFC-B2](gap-finding-check.spec.md) to [GFC-B5](gap-finding-check.spec.md))
- GIVEN the same two briefs WHEN the step that tells the session to read the code its row concerns is read THEN each says that a search finds a place and the read tool opens it
- GIVEN the brief of a retry ([GFC-B14](gap-finding-check.spec.md)) WHEN the paragraph that tells the session how to act on the findings of the previous attempt is read THEN it says that a file listed as not read that exists is opened with the read tool and cited

## Acceptance criteria

- GRB-AC1 (GRB-B1): The prompt of the first attempt of a reading session of a gap, read in a fixture run of an item and not of a retry, shows a path that ends one file with lines after a colon inside a code span, lines inside their file, a cited file beside a `Not read:` list that names no existing file, and a place searched and not found written without a code span
- GRB-AC2 (GRB-B2): In the same prompt the section that states what the check refuses, how a citation is written and how places not read are listed holds at most 20 non-blank lines, and a fixture section of 21 fails the same count
- GRB-AC3 (GRB-B3): The prompts of the first attempt of the same task and row, rendered in two fixture workspaces that hold different files, are equal
- GRB-AC4 (GRB-B4): The prompt of the first attempt and the prompt of a retry of a reading session of a gap, each read in a fixture run (the retry in one whose first reply fails the check), tell the session in the steps of its procedure, with the reason for the rule, to search the claim's own words and other names for the same thing across the kinds of files the workspace holds and to read around each hit that bears on the claim before it writes or carries over a claim of absence, and say that a `Not answered:` line is one
- GRB-AC5 (GRB-B5, GRB-B6): The same two prompts tell the session to name the terms and folders it searched in the sentence of each claim of absence, to word the claim no wider than that search and to write what the files it opened show in place of the claim when it searched less than GRB-B4 asks
- GRB-AC6 (GRB-B7): In the same two prompts the step that tells the session to stop reading once its row has its answer says that it stops only after its claims of absence have met GRB-B4 to GRB-B6
- GRB-AC7 (GRB-B8): The prompt of the first attempt and the prompt of a retry of a reading session of a gap, each read in a fixture run (the retry in one whose first reply fails the check), tell the session to open each file it cites in a code span outside a `Not read:` list with the read tool at the lines it cites before it writes its finding and to copy lines and ids from what it opened, never from a search hit or an earlier attempt, and give the reason; the step that tells it to read the code says that a search finds a place and the read tool opens it; and the paragraph on the findings of a previous attempt says that a file listed as not read that exists is opened with the read tool and cited
