# Parallel reading

## Purpose

The discovery and setup steps read before they write. When a step has two or more subjects to read (the gaps of the triage note, the component folders of a repository), it first starts one read-only reading session for each, a few at a time on the engine's concurrent map ([MAP-B7](../../../tempergraph/docs/specs/map-unit.spec.md), [MAP-B9](../../../tempergraph/docs/specs/map-unit.spec.md)), and its one writing session then closes the gaps or writes the specs from their findings, which reach it as [VAL-B9](../../../tempergraph/docs/specs/step-values-and-template-keys.spec.md) renders them. The reading sessions write no document, so every spec, the hand-off and every commit stay the writing session's, and the criteria of [discovery](discovery.spec.md) and [setup](setup.spec.md) judge its output. A reading session that fails runs again alone ([MAP-B10](../../../tempergraph/docs/specs/map-unit.spec.md)), and the sessions in flight share the run's cost cap ([BUD-B12](../../../tempergraph/docs/specs/budgets-and-failures.spec.md)). The owner who waits for a run and the maintainers of the two steps depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `../../../tempergraph/docs/specs/judge-and-verdict.spec.md`: check first (JDG-B1); one re-ask (JDG-B2); one re-read (JDG-B17)
- `../../../tempergraph/docs/specs/step-values-and-template-keys.spec.md`: a value over its size is kept whole when its entry says so, and is in the run log (VAL-B11, VAL-B12)
- `../../../tempergraph/docs/specs/map-unit.spec.md`: item budgets, pauses and the join (MAP-B10); resuming one item (MAP-B6)
- `../../../tempergraph/docs/specs/gate-and-human.spec.md`: what a pause shows (HUM-B2, HUM-B22); the answers that settle it (HUM-B12)
- `owner-questions.spec.md`: the one pause for the owner's questions (OWQ-B1)

## Does not own

- What `proceed`, `retry` and `stop` do to one item of a map: `../../../tempergraph/docs/specs/map-unit.spec.md`
- What a pause carries and how a person answers it: `../../../tempergraph/docs/specs/gate-and-human.spec.md`
- The owner's questions and the pause that holds them: `owner-questions.spec.md`
- The values of the conversation setting and what each lets a run ask: `conversation.spec.md`
- What the writing step's output and its check owe for an unread subject: `unread-subjects.spec.md`
- How the pull request description lists an unread subject: `pull-request-description.spec.md`

## Behaviours

### PRL-B1 One reading session for each gap and each open question to read

WHEN the full discovery step is entered from triage or from the short visit and the triage note lists two or more rows to read THE discovery step SHALL start one reading session for each gap row and one for each uncertainty row that says `Blocks` or `Shapes` and is routed to `code`, `docs` or `source`.

- GIVEN a triage note that lists three gaps WHEN the full discovery step runs THEN three reading sessions run, one for each gap
- GIVEN a triage note that lists two gaps WHEN the full discovery step runs THEN two reading sessions run
- GIVEN a triage note that lists one gap and the uncertainty rows U1 (`Shapes`, `Route: code`), U2 (`Blocks`, `Route: owner`) and U3 (`Detail`, `Route: plan`) WHEN the full discovery step runs THEN two reading sessions run, one for the gap and one for U1
- GIVEN a triage note whose four gaps each say `Covered by` WHEN the run takes the short visit THEN no reading session starts

### PRL-B2 No reading session for fewer than two rows to read

WHEN the discovery step is entered and the triage note lists fewer than two rows to read (gap rows, and uncertainty rows that say `Blocks` or `Shapes` and are routed to `code`, `docs` or `source`) THE discovery step SHALL start no reading session.

- GIVEN a triage note that lists one gap WHEN the full discovery step runs THEN one writing session runs and no reading session starts
- GIVEN a triage note that lists no gap and a plan gate that sends the run back to discovery WHEN the discovery step runs THEN one writing session runs and no reading session starts

### PRL-B3 A return to discovery starts no reading session

WHEN a later gate sends the run back to the discovery step THE discovery step SHALL start no reading session.

- GIVEN a visit that ran three reading sessions and a plan gate that sends the run back to discovery WHEN the discovery step runs again THEN one more writing session runs and no reading session starts
- GIVEN a visit that ran three reading sessions and a code gate that sends the run back to discovery WHEN the discovery step runs again THEN one more writing session runs and no reading session starts

### PRL-B4 One reading session for each component folder

WHEN the setup step begins on a repository with two or more component folders (top-level folders other than hidden ones, dependency folders, build-output folders and the documentation folder) THE setup step SHALL start one reading session for each component folder.

- GIVEN a repository with the folders `src`, `tests`, `docs`, `node_modules` and `.github` WHEN the setup step begins THEN reading sessions start for `src` and `tests` only
- GIVEN a repository with three component folders WHEN the setup step begins THEN three reading sessions run, one for each folder

### PRL-B5 No reading session for fewer than two component folders

WHEN the setup step begins on a repository with no component folder or one (PRL-B4) THE setup step SHALL start no reading session.

- GIVEN a repository whose only top-level folders are `src` and `docs` WHEN the setup step begins THEN one writing session runs and no reading session starts
- GIVEN a repository with no top-level folder WHEN the setup step begins THEN one writing session runs and no reading session starts

### PRL-B6 Reading sessions only read

WHEN a reading session starts THE workflow SHALL give it only tools that read: files, searches and folder listings and, for the discovery step, web search and public pages.

- GIVEN a reading session of the discovery step WHEN it starts THEN its tools read files, search them, list folders and search the web, and none writes a file or runs a command
- GIVEN a reading session of the setup step WHEN it starts THEN its tools read files, search them and list folders, and none writes a file, runs a command or reaches the web

### PRL-B7 Three reading sessions at a time

WHEN a step has more than three reading sessions to run THE workflow SHALL run at most three of them at the same time.

- GIVEN a triage note that lists five gaps WHEN the reading sessions run THEN never more than three are open at once and all five run
- GIVEN a triage note that lists two gaps WHEN the reading sessions run THEN both are open at the same time

### PRL-B8 A reading session is briefed on one subject

WHEN a reading session starts THE workflow SHALL brief it on one subject: the row of its gap with the path of the triage note, or the name of its component folder, and no other subject's row or name.

- GIVEN a triage note with gaps G1 and G2 WHEN the reading session of G2 is briefed THEN the brief carries the row of G2 and the path of the triage note, and not the row of G1
- GIVEN a repository with the component folders `src` and `tests` WHEN the reading session of `tests` is briefed THEN the brief names `tests` and not `src`

### PRL-B9 A reading session ends with one line of findings

WHEN a reading session is briefed THE workflow SHALL tell it to end with its findings as one line of at most 2,400 characters that names each file, with the line ranges or ids, its answer rests on, or what it searched when it found nothing.

- GIVEN a reading session of the discovery step WHEN its brief is read THEN it asks for one line of at most 2,400 characters that names the files with their line ranges or ids, or what was searched
- GIVEN a reading session of the setup step WHEN its brief is read THEN it asks for the same line

### PRL-B10 The writing session waits for every reading session

WHEN the reading sessions of a step have started THE workflow SHALL start the step's writing session only after every one of them has ended with its findings, or a person has answered `proceed` at the pause of one that spent its retry budget (PRL-B16).

- GIVEN three reading sessions of which the first to start ends last WHEN they have all ended THEN the writing session starts after the last of them
- GIVEN a reading session that ends with no findings line WHEN the other reading sessions have ended THEN that session runs again, alone, and the writing session has not started
- GIVEN a reading session that has spent its retry budget and a pause that no person has answered WHEN the other reading sessions have ended THEN the writing session has not started

### PRL-B11 The writing session is given the findings

WHEN the writing session of a step starts THE workflow SHALL brief it with the findings of the step's reading sessions, one line for each subject led by its gap number or folder name, in the order of the gap rows of the triage note (for setup, in the alphabetical order of the folder names), or with the statement that no reading session ran and that it reads its subjects itself.

- GIVEN reading sessions of gaps G1, G2 and G3 that ended in the order G3, G1, G2 WHEN the writing session starts THEN its brief lists the findings of G1, G2 and G3 in that order, each line led by its gap
- GIVEN reading sessions of the folders `tests` and `src` WHEN the writing session of the setup step starts THEN its brief lists the findings of `src` before those of `tests`
- GIVEN a visit that ran three reading sessions and a plan gate that sends the run back to discovery WHEN the writing session starts again THEN its brief lists the same three findings
- GIVEN no reading session ran WHEN the writing session starts THEN its brief lists no findings and tells it to read its subjects itself

### PRL-B12 Findings are claims to confirm

WHEN the writing session is briefed with findings THE workflow SHALL tell it that a finding is a claim to confirm in the file it names before a document rests on it.

- GIVEN a writing session briefed with findings WHEN its brief is read THEN it says that a finding is a claim to confirm in the file it names before a document rests on it

### PRL-B13 A reading session is judged on its own

WHEN a reading session ends with findings THE workflow SHALL grade them with a judge session of their own, counted as PRL-B14 counts it, on whether they answer their subject or say what was searched, unless the check of the gate fails them first ([JDG-B1](../../../tempergraph/docs/specs/judge-and-verdict.spec.md)).

- GIVEN a visit with three reading sessions WHEN the three have ended with findings that pass the check THEN the run holds one judge session for each of them, three in all, apart from the judge session of the writing session
- GIVEN a reading session whose findings the judge does not accept WHEN the other reading sessions have ended THEN only that reading session runs again

### PRL-B14 One judge session for each attempt of a gate

WHEN a gate of the workflow judges an attempt THE workflow SHALL start one judge session for it, however many reading sessions the step had, apart from the re-ask that [JDG-B2](../../../tempergraph/docs/specs/judge-and-verdict.spec.md) states and the re-read that [JDG-B17](../../../tempergraph/docs/specs/judge-and-verdict.spec.md) states.

- GIVEN a discovery visit with three reading sessions WHEN the attempt of its writing session is judged THEN one judge session runs for the attempt
- GIVEN a setup with three reading sessions WHEN the attempt of its writing session is judged THEN one judge session runs for the attempt
- GIVEN a reading session WHEN its attempt is judged THEN one judge session runs for the attempt

### PRL-B15 A finding over the size its brief states is kept whole

WHEN a reading session ends with a finding of more characters than its brief asks for THE workflow SHALL keep the whole finding, give it whole to the judge of the reading and to the writing session, retry no session for its size, and leave in the run log the finding's key, the size written and the size the brief states ([VAL-B11, VAL-B12](../../../tempergraph/docs/specs/step-values-and-template-keys.spec.md)).

- GIVEN a reading session whose finding has exactly the number of characters its brief asks for WHEN it ends THEN the finding is kept whole and the run log holds no record of its size
- GIVEN a reading session whose finding has one character more WHEN it ends THEN the finding is kept whole and the session is not retried for its size
- GIVEN a reading session of the discovery step whose finding has 3,000 characters WHEN it ends THEN the session runs once, the brief of the writing session holds all 3,000 characters, and the run log holds one record with `gap_finding`, 3,000, 2,400 and `kept`

### PRL-B16 A reading session that spends its retry budget pauses the run

WHEN a reading session has spent its retry budget THE workflow SHALL pause the run for a person at that session, whatever the conversation value, the pause naming the session's subject, showing the findings that failed its last attempt and offering `proceed`, `retry` and `stop` ([MAP-B10](../../../tempergraph/docs/specs/map-unit.spec.md)).

- GIVEN three reading sessions of which the second fails every attempt WHEN it has spent its retry budget THEN the run pauses, the pause names the second subject and shows the findings that failed its last attempt, and the other two sessions keep their findings and start no new session
- GIVEN `never` and a reading session that fails every attempt WHEN it has spent its retry budget THEN the run pauses and stays paused until a person answers
- GIVEN a reading session that fails its first attempt and passes its second WHEN the reading sessions end THEN the run does not pause for it

### PRL-B17 The writing session is told which subject has no finding

WHEN the writing session of a step starts and an answer `proceed` was given at the pause of a reading session THE workflow SHALL brief it with a line for that subject, an unread subject, led as the lines of PRL-B11 are, that says the subject has no finding and that the session reads it itself.

- GIVEN reading sessions of gaps G1, G2 and G3 where no attempt of the session of G2 left a findings line and a person answered `proceed` at its pause WHEN the writing session starts, or starts again after a plan gate sends the run back to discovery, THEN its brief lists the findings of G1 and G3 and holds a line led by G2 that says G2 has no finding and that the session reads it itself
- GIVEN reading sessions of the folders `src` and `tests` where no attempt of the session of `tests` left a findings line and a person answered `proceed` at its pause WHEN the writing session of the setup step starts THEN its brief lists the finding of `src` and holds a line led by `tests` that says `tests` has no finding and that the session reads it itself
- GIVEN reading sessions that have all ended with findings WHEN the writing session starts THEN its brief holds no line that says a subject has no finding

### PRL-B18 A spent reading budget is not a question for the owner

WHEN a run whose conversation value is `blocking` or `always` has a reading session that spends its retry budget THE workflow SHALL keep that pause apart from the pause for the owner's questions, which stays the one pause that [OWQ-B1](owner-questions.spec.md) states, with every question in it.

- GIVEN `blocking`, a triage note with two owner decisions and a reading session that spends its retry budget WHEN a person answers `proceed` and the other reading sessions have ended THEN the run pauses a second time, once, with both owner decisions in that pause
- GIVEN `blocking`, a triage note with no owner decision and a reading session that spends its retry budget WHEN a person answers `proceed` and the other reading sessions have ended THEN the run goes on to the writing session with no second pause

### PRL-B19 A findings line the gate did not accept is marked in the brief

WHEN an answer `proceed` is given at the pause of a reading session that left a findings line THE workflow SHALL say, in the line that PRL-B17 gives that subject, that the gate did not accept the findings line listed for it.

- GIVEN reading sessions of gaps G1, G2 and G3 where the judge accepts no attempt of the session of G2, which left a findings line, and an answer `proceed` was given at its pause WHEN the writing session starts THEN its brief lists the findings lines of G1, G2 and G3 and holds a line led by G2 that says G2 has no finding, that the gate did not accept the line listed for it and that the session reads it itself
- GIVEN the same run and a code gate that sends the run back to discovery WHEN the writing session starts again THEN its brief again holds the line led by G2 with the same words
- GIVEN a reading session whose first attempt the judge does not accept and whose second it accepts WHEN the writing session starts THEN its brief lists the finding of the second attempt and holds no line that says the gate did not accept it

## Acceptance criteria

- PRL-AC1 (PRL-B1): In a stand-in run of the full discovery step on a triage note that lists three gaps, three reading sessions run, one for each gap; with two gaps two run; a run that takes the short visit starts none; the items read from a note with one gap and uncertainty rows routed to the code, to the owner and to the plan are the gap and the row routed to the code
- PRL-AC2 (PRL-B2): In a stand-in run of the full discovery step on a triage note that lists one gap, and in one on a note that lists no gap, one writing session runs and no reading session starts
- PRL-AC3 (PRL-B3, PRL-B11): In a stand-in run in which a plan gate, and in another a code gate, sends the run back to discovery after a visit with three reading sessions, one more writing session runs, no reading session starts, and the brief of that writing session lists the same three findings
- PRL-AC4 (PRL-B4): In a stand-in run of the setup step on a repository with the folders `src`, `tests`, `docs`, `node_modules` and `.github`, reading sessions run for `src` and `tests` only, and for no other folder
- PRL-AC5 (PRL-B5): In a stand-in run of the setup step on a repository whose only top-level folders are `src` and `docs`, and in one on a repository with no top-level folder, one writing session runs and no reading session starts
- PRL-AC6 (PRL-B6): The tools of a reading session of the discovery step read files, search them, list folders and search the web, those of a reading session of the setup step are the same without the web, and neither has a tool that writes a file or runs a command
- PRL-AC7 (PRL-B7): In a stand-in run of the full discovery step on a triage note that lists five gaps, with each reading session held open for a moment, never more than three are open at once and all five run
- PRL-AC8 (PRL-B8): The brief of the reading session of the second of two gaps carries that gap's row and the path of the triage note and not the row of the first gap, and the brief of the reading session of `tests` names `tests` and not `src`
- PRL-AC9 (PRL-B9): The brief of a reading session of each step asks for its findings as one line of at most 2,400 characters that names the files with their line ranges or ids, or what it searched
- PRL-AC10 (PRL-B10): In a stand-in run in which the reading session of the first gap ends last, the writing session starts after it, and a reading session that ends with no findings line runs again, alone, before the writing session starts
- PRL-AC11 (PRL-B11): In a stand-in run in which the reading sessions of gaps G1, G2 and G3 end in the order G3, G1, G2, the brief of the writing session lists their findings in the order G1, G2, G3, each line led by its gap; in one of the setup step on the folders `src` and `tests` it lists the findings of `src` first; and in a run with no reading session it lists none and tells the session to read its subjects itself
- PRL-AC12 (PRL-B12): The brief of a writing session that is given findings says that a finding is a claim to confirm in the file it names before a document rests on it
- PRL-AC13 (PRL-B13): A stand-in run of a visit with three reading sessions holds three judge sessions for them, one for each, besides the judge session of the writing session, and a reading session whose findings the judge does not accept is the only one that runs again
- PRL-AC14 (PRL-B14): A stand-in run of the full discovery step with three reading sessions and one of the setup step with three each start one judge session for each attempt of the writing session and one for each attempt of a reading session
- PRL-AC15 (PRL-B15): For the reading finding of each step, the size declared on the step equals the number of characters its brief states and the step declares that a finding over it is kept whole; in a stand-in run a finding of exactly that many characters and one of one character more are each kept whole with one reading session; and one of 3,000 characters passes with one reading session, is whole in the brief of the writing session, and leaves one `value_overflow` record with its key, 3,000, 2,400 and `kept`
- PRL-AC16 (PRL-B16): In a stand-in run of the full discovery step on three gaps in which the reading session of the second gap ends with no findings line in every attempt, the run pauses when that session's retries are spent, the pause names the second gap, lists the findings that failed its last attempt and offers `proceed`, `retry` and `stop` ([HUM-B2, HUM-B22](../../../tempergraph/docs/specs/gate-and-human.spec.md)), and the other two sessions keep their findings and start no new session; a session that passes on its second attempt leaves no pause
- PRL-AC17 (PRL-B16): The same pause holds in a stand-in run on `never`, where the run stays paused until a person answers, and in a stand-in run of the setup step in which the reading session of one of two component folders ends with no findings line in every attempt
- PRL-AC18 (PRL-B16): In the run of PRL-AC16 and in the setup run of PRL-AC17, an answer `retry` starts a new attempt of the paused session alone, with a fresh retry budget and no session of another subject, and an answer `stop` ends the run with no writing session ([MAP-B6](../../../tempergraph/docs/specs/map-unit.spec.md), [HUM-B12](../../../tempergraph/docs/specs/gate-and-human.spec.md))
- PRL-AC19 (PRL-B10, PRL-B17): In the run of PRL-AC16, the writing session does not start before an answer `proceed` and starts after it and after the other two sessions have ended, and its brief lists the findings of the other two gaps and holds a line led by the second gap that says it has no finding and that the session reads it itself, also in the brief that a plan gate's return to discovery starts; the same holds for a folder in a run of the setup step, and the brief of a run whose reading sessions all ended with findings holds no such line
- PRL-AC20 (PRL-B18): In a stand-in run on `blocking` whose triage note lists two owner decisions and in which a reading session spends its retry budget, the answer `proceed` is followed by a second pause that holds both owner decisions, and in a run whose note lists no owner decision by no second pause
- PRL-AC21 (PRL-B19): In a stand-in run of the full discovery step on three gaps in which the judge accepts no attempt of the second gap, and in one of the setup step in which it accepts none of one of two component folders, an answer `proceed` is followed by a writing session whose brief lists the findings lines of every subject and holds, for the paused subject, a line that says it has no finding, that the gate did not accept the line listed for it and that the session reads it itself, also in the brief that a code gate's return to discovery starts; a subject whose second attempt the judge accepts keeps its finding in the brief and gets no such line

## Open questions

- Judges of one gate. The engine gives a gate one judge and defers a panel of judges ([JDG-B10](../../../tempergraph/docs/specs/judge-and-verdict.spec.md), [decision 0005](../../../tempergraph/docs/adr/independent-judge-engine-verdict.adr.md), [decision 0063](../../../tempergraph/docs/adr/council-is-a-gated-step-with-engine-tallied-outcomes.adr.md)), and no gate of this workflow has more than one, so no judges run at the same time. The engine also asks every model step, a reading session included, for a judge, which is why PRL-B13 exists. Default: each gate keeps its one judge, the judges of the existing steps are unchanged, and each reading gate has one of its own (PRL-B13, PRL-B14). Reopen when the engine can run several judges of one gate concurrently and a gate gains from splitting its criteria between them, the code gate's judge, which reads up to 50 files, being the first candidate; or when the engine lets a read-only step go without a judge and the reading sessions are shown not to need one.
- How many subjects, and how many at a time. Two subjects before reading sessions start and three at a time rest on no measured run: with one subject nothing runs at the same time, so two is the least (PRL-B2, PRL-B5), and three is the engine's own default ([MAP-B7](../../../tempergraph/docs/specs/map-unit.spec.md)). Default: two, and three. A map takes at most 50 items, so a triage note of more than 50 gaps, or a repository of more than 50 component folders, stops the run at the map ([MAP-B5](../../../tempergraph/docs/specs/map-unit.spec.md)); default: no list is cut to fit, and a task or a repository that large is split first. Reopen when measured runs of the two steps give their cost and time with and without reading sessions, or when such a case occurs.
- Component folders of a large repository. A repository whose code sits under one top-level folder, or under a folder of packages, gets a reading session that reads nearly all of it, so reading in parallel gains little there. Default: top-level folders only, with the exclusions of PRL-B4. Reopen when the setup of such a repository has been measured.
