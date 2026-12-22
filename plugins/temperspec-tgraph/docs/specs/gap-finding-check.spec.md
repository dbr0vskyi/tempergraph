# Gap finding check

## Purpose

What the gate of the reading of one gap decides with a program before its judge, and what the reading step and its judge are told of it. The check fails a finding that cites a file the workspace does not hold, lines past the end of their file or an id its file does not hold, and a finding that lists as not read a file that exists; the judge decides what no program can, whether the lines a finding cites say what it claims and whether it answers the gap. A *gap's reading* is the reading session of the discovery step for one row of the triage note, a gap or an open question. A *finding* is the one line that session ends with ([PRL-B9](parallel-reading.spec.md)), *the check* is the check of the gate of that reading, and the *workspace* is the working directory the run reads, a path being read from its root or, when it names no file from there, as the ending of the path of one tracked file (GFC-B15), a *tracked file* being a file that git lists for the workspace and the workspace holds. The owner who waits for a run and the maintainers of the reading step and its judge depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `parallel-reading.spec.md`: the finding as one line (PRL-B9) and the judge of a reading that the check goes before (PRL-B13)
- `owner-questions.spec.md`: the opening words of the finding of an uncertainty row (OWQ-B11)
- `../../../tempergraph/docs/specs/judge-and-verdict.spec.md`: a failed check starts no judge session (JDG-B1)
- `../../../tempergraph/docs/specs/map-unit.spec.md`: an item's own budget, and the pause of an item whose budget is spent (MAP-B10)
- `../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: the findings of a failed check reach the retry's brief (CHK-B1), and the finding of a criterion the check decided is the judge's evidence (CHK-B2)
- `../../../tempergraph/docs/specs/prompt-rendering.spec.md`: how the engine reads the end of a reply (PRM-B11)
- `../../../tempergraph/docs/specs/step-values-and-template-keys.spec.md`: a required value with no line is missing (VAL-B6)
- Outside: git, which lists the files the workspace tracks (GFC-B15)

## Does not own

- How many lines the brief's rule of citations takes, the worked examples it shows and that it lists no file of the workspace: `gap-reading-brief.spec.md`
- How many readings pass this check at their first attempt, counted for a thread: `reading-first-attempt-count.spec.md`
- The reading sessions, their tools, the size of a finding, the judge session of each reading and the brief of the writing session: `parallel-reading.spec.md`
- What every judge, the judge of a gap's reading included, is told to read, to quote and to mark: `judge-reading.spec.md`
- The words the finding of an uncertainty row opens with and the question the owner is asked: `owner-questions.spec.md`
- That a finding the check fails starts no judge session: `../../../tempergraph/docs/specs/judge-and-verdict.spec.md`
- How the engine reads the end of a reply and what a retry is given: `../../../tempergraph/docs/specs/prompt-rendering.spec.md`

## Behaviours

### GFC-B1 A citation is a file path in a code span with where its claim rests

WHEN the check of a gap's reading reads a finding THE check SHALL read as a citation each code span that holds a file path (a word with a `/` and no `://` that ends in a dot and one to six letters or digits), with the lines it rests on after a colon inside the span or with the lines and ids it rests on in the round brackets that follow the span, and read no other wording as a citation, the unread list of GFC-B6 included, and no code span whose path holds a pattern character (`*`, `?`, `{`, `}`, `<`, `>`, `[`, `]`, `$`).

- GIVEN a file `src/a.py` of 40 lines and a finding that writes `` `src/a.py:30-45` `` WHEN the check runs THEN it fails the finding, naming `src/a.py` and lines 30-45
- GIVEN a file `docs/a.spec.md` that does not hold `GFC-B2` and a finding that writes `` `docs/a.spec.md` (lines 3-9, GFC-B2) `` WHEN the check runs THEN it fails the finding, naming `docs/a.spec.md` and `GFC-B2`
- GIVEN no file `src/gone.py` and no file `gone.py` and a finding that writes src/gone.py (lines 1-5) with no code span around the path, `` `gone.py:3` `` with no folder and `` `https://example.com/gone.html` (lines 1-5) `` WHEN the check runs THEN the check does not fail the finding
- GIVEN a finding that writes `` `docs/specs/*.spec.md` `` or `` `docs/<name>.spec.md` `` WHEN the check runs THEN the check does not fail the finding

### GFC-B2 A cited file must be in the workspace

WHEN a finding cites a file that is not in the workspace, because it does not exist there or its path leads outside the workspace, THE check SHALL fail the finding, naming the file, unless the gap's own text names the file as one to be created (GFC-B12) or the path is the ending of the path of one tracked file (GFC-B15).

- GIVEN a finding that cites `` `docs/gone.spec.md:3-9` `` and no file of the workspace whose path is or ends with it WHEN the check runs THEN it fails the finding and names `docs/gone.spec.md`
- GIVEN a finding that cites `` `../other/a.md` (lines 1-2) ``, a path that leads outside the workspace, WHEN the check runs THEN it fails the finding and names `../other/a.md`
- GIVEN a finding that cites a file that exists WHEN the check runs THEN the check does not fail the finding for that file

### GFC-B3 A cited range must end inside its file

WHEN a finding cites lines of a file and the last cited line comes after the last line of the file THE check SHALL fail the finding, naming the file, the cited lines and the number of lines the file has.

- GIVEN a file of 40 lines and a finding that cites `` `src/a.py:30-45` `` WHEN the check runs THEN it fails the finding and names `src/a.py`, lines 30-45 and the 40 lines of the file
- GIVEN the same file and a finding that cites `` `src/a.py:30-40` `` WHEN the check runs THEN the check does not fail the finding
- GIVEN the same file and a finding that cites `` `src/a.py` (line 41) `` WHEN the check runs THEN it fails the finding and names `src/a.py` and line 41

### GFC-B4 A cited id must occur in its file

WHEN a finding cites an id of a file (a behaviour or acceptance criterion id of a spec, or a criterion id of the workflow) and the file does not hold that id as a whole, not as the start or the end of a longer id, THE check SHALL fail the finding, naming the file and the id.

- GIVEN a file that holds `GFC-B1` and not `GFC-B2` and a finding that cites `` `docs/a.spec.md` (GFC-B2) `` WHEN the check runs THEN it fails the finding and names `docs/a.spec.md` and `GFC-B2`
- GIVEN a file that holds `GFC-B11` and not `GFC-B1` and a finding that cites `` `docs/a.spec.md` (GFC-B1) `` WHEN the check runs THEN it fails the finding and names `GFC-B1`
- GIVEN a file that holds `ts-dis-form` and a finding that cites `` `docs/b.spec.md` (ts-dis-form) `` WHEN the check runs THEN the check does not fail the finding

### GFC-B5 A cited id must occur near the lines cited with it

WHEN a finding cites an id of a file together with lines, and the file holds that id on none of those lines and on none within ten lines of one of them, THE check SHALL fail the finding, naming the file, the id and the lines.

- GIVEN `GFC-B1` on line 40 of a file and a finding that cites `` `docs/a.spec.md` (GFC-B1, lines 50-60) `` WHEN the check runs THEN the check does not fail the finding
- GIVEN the same file and a finding that cites `` `docs/a.spec.md` (GFC-B1, lines 51-60) `` WHEN the check runs THEN it fails the finding and names `docs/a.spec.md`, `GFC-B1` and lines 51-60
- GIVEN `GFC-B1` on lines 40 and 200 of a file and a finding that cites `` `docs/a.spec.md` (GFC-B1, lines 195-205) `` WHEN the check runs THEN the check does not fail the finding

### GFC-B6 A file that exists is not listed as not read

WHEN a finding lists places, each in a code span, after `Not read:` and up to the next `Reach:` or the end of the finding, and a listed place is a file that exists in the workspace, written alone or with lines after a colon, THE check SHALL fail the finding, naming the place, with the fix "read it and answer from it, or say what stops you from reading it".

- GIVEN a finding that writes `` Not read: `src/a.py:10-40` `` and a file `src/a.py` WHEN the check runs THEN it fails the finding, names `src/a.py` and gives that fix
- GIVEN a finding that writes `` Not read: `src/gone.py:900` `` and no such file WHEN the check runs THEN the check does not fail the finding
- GIVEN a finding that says what it searched and found nothing and writes no `Not read:` WHEN the check runs THEN the check does not fail the finding

### GFC-B7 The check decides what a finding cites and the judge what it answers

WHEN the gate of a gap's reading grades a finding THE gate SHALL take the grade of `ts-rdg-cited` from the findings of its check and the grade of `ts-rdg-answers` from its judge, in the order that [PRL-B13](parallel-reading.spec.md) and [JDG-B1](../../../tempergraph/docs/specs/judge-and-verdict.spec.md) state.

- GIVEN a finding that cites places the workspace holds WHEN the gate grades it THEN the findings of the check give `ts-rdg-cited` and the judge's grade gives `ts-rdg-answers`
- GIVEN a finding that passes the check and cites lines that do not say what it claims WHEN the gate grades it THEN the judge grades `ts-rdg-answers` and the check decides nothing about the claim

### GFC-B8 The step is told what the check refuses

WHEN a reading session of a gap is briefed THE workflow SHALL state in its brief that the check fails a finding that cites a file the workspace does not hold, lines past the end of their file or an id its file does not hold, and one that lists an existing file as not read.

- GIVEN the brief of the first attempt of a reading session of a gap WHEN it is read THEN it names the four refusals: a cited file the workspace does not hold, cited lines past the end of their file, a cited id its file does not hold and an existing file listed as not read

### GFC-B9 The step is told how to write a citation

WHEN a reading session of a gap is briefed THE workflow SHALL tell it to write each citation as a file path in a code span, from the root of the workspace or as the ending of the path of one file, with its lines after a colon inside the span or with its lines and ids in round brackets after the span.

- GIVEN the brief of a reading session of a gap WHEN it is read THEN it shows a citation with lines after a colon inside the code span, shows a citation with lines and ids in round brackets after the code span, and says that the path starts at the root of the workspace or is the ending of the path of one file

### GFC-B10 The step is told how to list the places it did not read

WHEN a reading session of a gap is briefed THE workflow SHALL tell it to write each place it did not read, each in a code span, after the words `Not read:`.

- GIVEN the brief of a reading session of a gap WHEN it is read THEN it shows the words `Not read:` followed by places in code spans
- GIVEN the same brief WHEN it is read THEN it says that the finding of an uncertainty row opens with `Answered:` or `Not answered:` ([OWQ-B11](owner-questions.spec.md))

### GFC-B11 The step is told how its reply ends

WHEN a reading session of a gap is briefed THE workflow SHALL tell it that its reply ends with the one line `ARTIFACT gap_finding:` and its finding, that the line starts at the first character of its line with no markup around it, and that the finding has no line break.

- GIVEN the brief of the first attempt of a reading session of a gap WHEN it is read THEN it says that the marker line is the last line of the reply, starts its line with no markup around it and holds the whole finding with no line break

### GFC-B12 A file the gap says the task creates is not checked

WHEN a finding cites a file that does not exist in the workspace and the text of the gap's own row (the item the reading was given, read from the triage note) holds that path in a clause that says the task creates, writes or adds it or calls it new, THE check SHALL not fail the finding for that file and SHALL list it in its evidence as "named as to be created: not checked"; it SHALL still fail a path that leads outside the workspace, a missing path the row does not name so, every cited range and id of a file that exists, and a file that exists listed as not read, and where the row cannot be read it SHALL not guess and fail the path as in GFC-B2.

- GIVEN a row that says the task creates `docs/new.spec.md`, no such file and a finding that cites `` `docs/new.spec.md:1-9` `` WHEN the check runs THEN the check does not fail the finding and its evidence says "named as to be created: not checked" with the path
- GIVEN a row that names the path in one sentence and says the task adds a test in the next, and the same citation WHEN the check runs THEN it fails the finding and names the path
- GIVEN no item or no triage note to read and the same citation WHEN the check runs THEN it fails the finding and names the path

### GFC-B13 A reading whose retries are spent asks a person

WHEN the gate of a gap's reading has spent the retries of one item THE run SHALL pause at that item with kind `budget` for a person ([MAP-B10](../../../tempergraph/docs/specs/map-unit.spec.md)) and not end, the other items keeping their findings; a `retry` runs that item alone again, and a `rewind:read_gap` runs the reading again as a new visit.

- GIVEN two gaps where the first one's findings fail the check on every attempt WHEN its retries are spent THEN the run pauses (exit 3) at that item, the second gap's reading has run once, and no judge session started for the first
- GIVEN that pause WHEN it is resumed with `retry` and the next attempt cites what exists THEN only that item runs again and the run goes on; with `rewind:read_gap` both items run as a new visit

### GFC-B14 The retry is told to act on each finding of the check first

WHEN a reading session of a gap is briefed for a retry THE workflow SHALL tell it, in the brief and before its rules, to read the section that lists the previous attempt's findings before anything else, each as the place, what is wrong and the fix, and to act on every one before it ends; the retry brief holds each failing finding of the check with its place, its message and its fix ([CHK-B1](../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md)).

- GIVEN a first reply that cites an id its file does not hold WHEN its retry is briefed THEN the brief names the file, the id and the fix "cite an id the file holds, or cite its lines without an id" in the section of the previous attempt, and the brief's first part tells the step to read that section first and act on each line

### GFC-B15 A path that ends the path of one tracked file is read as that file

WHEN a finding cites a path of two or more names that is no path of a file from the root of the workspace and whose names are the last names of the path of exactly one tracked file THE check SHALL read the citation as a citation of that file, so that GFC-B3 to GFC-B5 decide its lines and ids on that file.

- GIVEN a tracked file `lib/cli/run.py` of 20 lines and no other tracked file whose path ends with `cli/run.py` WHEN a finding cites `` `cli/run.py:3-9` `` THEN the check does not fail the finding
- GIVEN the same file WHEN a finding cites `` `cli/run.py:15-25` `` THEN it fails the finding, naming `lib/cli/run.py`, lines 15-25 and the 20 lines of the file
- GIVEN the file of the first scenario, `lib/cli/gone.py`, which git tracks and the workspace lacks, and `lib/cli/new.py`, which git does not track WHEN a finding cites `` `cli/gone.py` ``, `` `cli/new.py` `` or `` `ib/cli/run.py` `` THEN it fails the finding, naming the cited path

### GFC-B16 The result names the full path of a file read by its ending

WHEN the check reads a citation as one of a file by the ending of its path THE check SHALL name that file by its full path in the evidence of its result, whether it passes or fails the finding.

- GIVEN the file and the first citation of GFC-B15 WHEN the check passes the finding THEN the evidence of its result holds `lib/cli/run.py`
- GIVEN the same file and a finding that cites `` `cli/run.py:15-25` `` WHEN the check fails it THEN the evidence of its result holds `lib/cli/run.py`

### GFC-B17 A path that ends the paths of several tracked files fails naming them

WHEN a finding cites a path of two or more names that is no path of a file from the root of the workspace and whose names are the last names of the paths of more than one tracked file THE check SHALL fail the finding, naming the path and at most five of those files by their full paths, sorted by path.

- GIVEN tracked files `a/cli/run.py` and `b/cli/run.py` WHEN a finding cites `` `cli/run.py` `` THEN it fails the finding, naming `cli/run.py`, `a/cli/run.py` and `b/cli/run.py`
- GIVEN seven tracked files whose paths end with `cli/run.py` WHEN a finding cites `` `cli/run.py` `` THEN it names the first five of them sorted by path and no other
- GIVEN tracked files `src/a.py` and `lib/src/a.py` WHEN a finding cites `` `src/a.py` `` THEN the check does not fail the finding, the path being a path of a file from the root

### GFC-B18 A path that ends a file leading outside the workspace fails

WHEN a finding cites a path that GFC-B15 would read as the one tracked file whose path ends with it, and that file is a link whose target lies outside the workspace, THE check SHALL fail the finding, naming the cited path, as it fails a path from the root that leads outside.

- GIVEN a tracked file `lib/lnk/esc.txt` that links to a file outside the workspace WHEN a finding cites `` `lnk/esc.txt:1-2` `` THEN it fails the finding and names `lnk/esc.txt`
- GIVEN the same link WHEN a finding cites `` `lib/lnk/esc.txt` `` THEN it fails the finding as before

### GFC-B19 A list of places not read starts at each marker outside a code span and quotation marks

WHEN the words `Not read:` stand anywhere in a finding except inside a code span or inside double quotes, whatever stands before them, THE check SHALL read them as the start of a list of places not read that ends at the next `Reach:` or the end of the finding, as GFC-B6 says; WHEN they stand inside a code span or inside double quotes THE check SHALL read no list from them, so that the places cited after them are checked as citations, and they SHALL NOT end or swallow a later list.

- GIVEN a finding that writes `` `Not read:` `` in a code span and then cites an existing file WHEN the check runs THEN the check does not fail the finding
- GIVEN a finding that writes "Not read:" inside double quotes and then cites an existing file WHEN the check runs THEN the check does not fail the finding
- GIVEN a finding that writes `` holds it Not read: `src/a.py` `` with no punctuation before the words and a file `src/a.py` WHEN the check runs THEN it fails the finding as GFC-B6 says
- GIVEN a finding that quotes `` `Not read:` `` and later writes `` Not read: `src/a.py` `` and a file `src/a.py` WHEN the check runs THEN it fails the finding as GFC-B6 says
- GIVEN a finding with `` Not read: `src/a.py` `` at the start of a line WHEN the check runs THEN it fails the finding as GFC-B6 says

## Acceptance criteria

- GFC-AC1 (GFC-B1): The check reads `` `src/a.py:30-45` `` and `` `docs/a.spec.md` (lines 3-9, GFC-B2) `` as citations of their files with their lines and ids, reads a path outside a code span, a file name with no folder and a web address as no citation, and passes a finding that cites nothing
- GFC-AC2 (GFC-B2): In a fixture run of the package whose scripted reply to a gap cites a file that does not exist, the check fails naming the file, the run holds no judge session for that attempt ([JDG-B1](../../../tempergraph/docs/specs/judge-and-verdict.spec.md)), the retry's brief names the file ([CHK-B1](../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md)) and the scripted retry that cites a file that exists passes to its judge ([PRL-B13](parallel-reading.spec.md)); a cited path that leads outside the workspace fails in the same way
- GFC-AC3 (GFC-B3): In a fixture run whose scripted reply cites lines past the end of a file, the check fails naming the file, the lines and the number of lines the file has, the run holds no judge session for that attempt, the retry's brief names them and the scripted retry that cites lines inside the file passes to its judge; a citation that ends on the last line of the file passes and one that ends on the next line fails
- GFC-AC4 (GFC-B4): In a fixture run whose scripted reply cites an id its file does not hold, the check fails naming the file and the id, the run holds no judge session for that attempt, the retry's brief names them and the scripted retry that cites an id the file holds passes to its judge; an id that the file holds only as the start of a longer id fails
- GFC-AC5 (GFC-B5): A finding that cites an id with lines is passed when the id occurs ten lines from the nearest cited line and fails, naming the file, the id and the lines, when the nearest occurrence is eleven lines away, and a finding that cites an id with no lines is passed wherever the file holds the id
- GFC-AC6 (GFC-B6): In fixture runs with scripted findings, one that lists an existing file after `Not read:` fails the check naming the file with the fix "read it and answer from it, or say what stops you from reading it", one that lists a file that does not exist passes, one that says what it searched passes, and one for an uncertainty row that opens `Not answered:` and lists no place passes the check and reaches the judge ([OWQ-B11](owner-questions.spec.md)); a file named after `Reach:` is not read as a place not read
- GFC-AC7 (GFC-B7): The outcome's record of `ts-rdg-cited` names the check as its verifier and that of `ts-rdg-answers` names the judge; in a fixture run the judge's input for a finding that passes the check holds the check's result as evidence ([CHK-B2](../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md)), and a scripted judge that blocks `ts-rdg-answers` for a claim the cited lines do not hold has the item's retry run once and pass
- GFC-AC8 (GFC-B8): The prompt of the first attempt of a reading session of a gap, read in a fixture run of an item and not of a retry, names a cited file the workspace does not hold, cited lines past the end of their file, a cited id its file does not hold and an existing file listed as not read as what the check fails
- GFC-AC9 (GFC-B9, GFC-B10): The same prompt shows a citation with lines after a colon inside the code span and one with lines and ids in round brackets after it, says that a path starts at the root of the workspace or is the ending of the path of one file, shows `Not read:` followed by places in code spans, says that the finding of an uncertainty row opens with `Answered:` or `Not answered:`, and keeps the one line of at most 2,400 characters that [PRL-B9](parallel-reading.spec.md) asks for
- GFC-AC10 (GFC-B11): The same prompt says that the reply ends with the marker line `ARTIFACT gap_finding:`, which starts its line with no markup around it and holds the whole finding with no line break ([PRM-B11](../../../tempergraph/docs/specs/prompt-rendering.spec.md)), and in a fixture run whose scripted first reply obeys it the item passes on its first attempt with no value missing ([VAL-B6](../../../tempergraph/docs/specs/step-values-and-template-keys.spec.md))
- GFC-AC11 (GFC-B2, GFC-B12): In a fixture check on a triage note whose row says the task creates a file, a citation of that missing file passes with the evidence "named as to be created: not checked" and the path; the same citation for a row that does not name it so, with no item and with no note fails naming it; a path outside the workspace, a range past the end, a missing id and an existing file listed as not read fail beside it
- GFC-AC12 (GFC-B13): In a fixture run whose first gap fails the check three times the run pauses with exit 3 and not 5, the second gap has been read once and no judge session started for the first; a `retry` runs only the first gap again and the run finishes, and `rewind:read_gap` after the pause runs both gaps as a new visit
- GFC-AC13 (GFC-B14): In a fixture run whose first reply cites an id its file does not hold, the retry's brief holds the section of the previous attempt with the line naming the file, the id and the fix, and its first part tells the step to read that section first and act on each line
- GFC-AC14 (GFC-B15, GFC-B16): In a fixture check on a workspace that git tracks with `lib/cli/run.py` of 20 lines, a citation `` `cli/run.py:3-9` `` passes and the evidence of the result holds `lib/cli/run.py`, and `` `cli/run.py:15-25` `` fails naming `lib/cli/run.py`, lines 15-25 and the 20 lines
- GFC-AC15 (GFC-B15): In that workspace a citation of `` `ib/cli/run.py` ``, of a file git tracks and the workspace lacks, of a file git does not track and of `` `../run.py` `` fails naming the cited path; in a workspace that git does not track a citation of `` `cli/run.py` `` fails naming it; and each failing form of GFC-AC2, GFC-AC3, GFC-AC4, GFC-AC6 and GFC-AC11 still fails in both workspaces as those criteria say
- GFC-AC16 (GFC-B17): With two tracked files ending with `cli/run.py` a citation of `` `cli/run.py` `` fails naming both by their full paths, with seven it names the first five sorted by path, and with `src/a.py` and `lib/src/a.py` tracked a citation of `` `src/a.py` `` passes
- GFC-AC17 (GFC-B18): In a fixture check on a workspace that git tracks with `lib/lnk/esc.txt` linking to a file outside it, a citation of `` `lnk/esc.txt:1-2` `` fails naming `lnk/esc.txt` and one of `` `lib/lnk/esc.txt` `` fails
- GFC-AC18 (GFC-B19): A marker inside a code span or inside double quotes starts no list and the existing files cited after it pass as citations; a marker anywhere else, glued after a word or at the start of a line, starts a list and an existing file listed in it fails as GFC-AC6 says, also when a quoted marker comes before it

## Open questions

- Lines beside an id. Ten lines (GFC-B5) rest on no measured run: the heading, the sentence and the three scenarios of a behaviour fill seven lines, so the last scenario of a behaviour lies within ten lines of its id. Default: ten. Reopen when a measured run shows a finding refused for the distance of an id that its cited lines do hold, or a finding that cites the wrong place passed because its id occurs within ten lines of it.
- Paths outside a code span. A finding may write a path in plain words with lines after it, and the check reads none (GFC-B1). Default: the check reads code spans only, and the brief tells the step to write them (GFC-B9). Reopen when a measured run shows findings that the judge blocked for a citation the check could have decided and that the step wrote outside a code span.
