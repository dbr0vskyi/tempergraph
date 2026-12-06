# Unread subjects

## Purpose

What a run owes for a subject that no accepted finding covers. When a reading session spends its retry budget, the run pauses at it, and an answer `proceed` lets the run go on without that subject's finding ([PRL-B16](parallel-reading.spec.md)); the subject is then unread to the end of the run ([PRL-B17](parallel-reading.spec.md)), and a findings line it left is marked as not accepted ([PRL-B19](parallel-reading.spec.md)). The writing step that follows is told to account for each unread subject in its own output, by the place it read the subject itself or the reason the subject stays unread, and its check fails when one is left out, so that a run cannot go past a subject nobody read and report success without saying so. A run with no unread subject is asked for nothing. The owner who reads a run's result, whoever answers a reading pause and the maintainers of the two writing steps depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `parallel-reading.spec.md`: the pause of a reading session (PRL-B16) and what makes a subject unread (PRL-B17)
- `discovery.spec.md`: the check of the discovery step, whose criterion `ts-dis-unread` this spec's check serves
- `setup.spec.md`: the check of the setup step, whose criterion `ts-set-unread` this spec's check serves

## Does not own

- Which subject is unread, and the line that tells the writing session so: `parallel-reading.spec.md`
- How the pull request description lists an unread subject: `pull-request-description.spec.md`

## Behaviours

### URS-B1 The writing session is told to account for each unread subject

WHEN the writing session of the discovery step or of the setup step starts and the run holds an unread subject ([PRL-B17](parallel-reading.spec.md)) THE workflow SHALL tell it to give each such subject one line, led by its id, under a section `Unread subjects` of its output, the hand-off of discovery or the setup note of setup, that says an answer let the run go on without an accepted finding for it and gives the place the session read it or the reason it stays unread.

- GIVEN the unread subject G2 WHEN the writing session of the discovery step starts, or starts again after a plan gate sends the run back to discovery, THEN its brief tells it to write a line led by G2 under `Unread subjects` of the hand-off, with the place it read G2 or the reason G2 stays unread
- GIVEN the unread component folder `tests` WHEN the writing session of the setup step starts THEN its brief tells it to write a line led by `tests` under `Unread subjects` of the setup note
- GIVEN a run with no unread subject WHEN the writing session starts THEN its brief holds no instruction about `Unread subjects`

### URS-B2 The check fails an unread subject that the output leaves out

WHEN the check of the discovery step ([discovery](discovery.spec.md)) or of the setup step ([setup](setup.spec.md)) reads the output of a run that holds an unread subject THE check SHALL fail, naming the subject, unless the output's section `Unread subjects` holds a line led by the subject's id that gives a place, the path of an existing file or folder in a code span, or a reason, the word `because` followed by at least three more words.

- GIVEN the unread subject G2 and a hand-off whose section `Unread subjects` holds no line led by G2 WHEN the discovery check runs THEN it fails and names G2
- GIVEN the unread subject G2 and a line led by G2 that names an existing file in a code span, or that says `because` and three more words WHEN the discovery check runs THEN it passes for G2
- GIVEN the unread subject G2 and a line led by G2 that names a path of no file and gives no reason, or that says `because` and two more words WHEN the discovery check runs THEN it fails and names G2

### URS-B3 A run with no unread subject is asked for no account

WHEN the check of the discovery step or of the setup step reads the output of a run that holds no unread subject THE check SHALL ask for no section `Unread subjects` and fail nothing for it.

- GIVEN a run whose reading sessions all ended with accepted findings and a hand-off with no section `Unread subjects` WHEN the discovery check runs THEN it fails nothing for `Unread subjects`
- GIVEN a run in which no reading session ran and a setup note with no section `Unread subjects` WHEN the setup check runs THEN it fails nothing for `Unread subjects`

## Acceptance criteria

- URS-AC1 (URS-B1): The brief of the writing session in a stand-in run of the discovery step with one unread gap, in one that a plan gate's return starts again, and in a run of the setup step with one unread component folder tells it to write a line led by the subject's id under `Unread subjects` of its hand-off or setup note with the place it read the subject or the reason it stays unread, and the brief of a run with no unread subject holds no instruction about `Unread subjects`
- URS-AC2 (URS-B2): In a stand-in run of the discovery step with one unread gap, the discovery check fails `ts-dis-unread` and names the gap for a hand-off with no line led by it under `Unread subjects`, for a line that names a path of no file, and for one that says `because` and two more words, and passes it for a line that names an existing file in a code span and for one that says `because` and three more words
- URS-AC3 (URS-B2): In a stand-in run of the setup step with one unread component folder, the setup check fails `ts-set-unread` and names the folder for a setup note with no line led by it under `Unread subjects`, and passes it for a line that gives an existing path or a reason of `because` and three more words
- URS-AC4 (URS-B3): The discovery check and the setup check fail nothing for `Unread subjects` in a run whose reading sessions all ended with accepted findings and in a run in which no reading session ran
