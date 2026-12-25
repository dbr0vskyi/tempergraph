# Pull request description

## Purpose

What the draft pull request's description holds and how it reaches the pull request. The last stage writes it with no model, from the run's own files, so that the owner reads the task's criteria, the behaviours that changed, the choices the run made and the findings that block nothing, and not the notes that steps handed to each other. This spec does not own the push of the branch, nor the outcome of the last stage except where it concerns the description. The owner who reads a run's pull request depends on it. Part of the [overview](overview.spec.md).

## Depends on

- `continued-thread.spec.md`: how a label of an adjustment names a criterion (CTD-B1)
- `delivery-level.spec.md`: the level at which the last stage opens a pull request (DLV-B2)
- `side-by-side-runs.spec.md`: the existing gaps the outcome check reports (SBS-B7)
- `verification-commands.spec.md`: the starts and the seconds of the verification commands that the outcome check records (VCG-B5)
- `failing-test-comparison.spec.md`: the tests that failed once and passed once, which the gates count (FTC-B14)
- `../../../tempergraph/docs/specs/thread-continuation.spec.md`: the adjustment that the last stage reads (CTN-B14)

## Does not own

- How a label of an adjustment names a criterion, and what the hand-off lists of an adjustment: `continued-thread.spec.md`
- How far the last stage takes a run's work at each delivery level: `delivery-level.spec.md`
- The sections `Decided` and `Assumptions to confirm` (CONV-B7, CONV-B8): `conversation.spec.md`
- When the review runs and what a blocking finding does: `independent-review.spec.md`
- The findings the description lists, as the reader writes them: `review-findings.spec.md`
- What a last stage may do and how it ends: `../../../tempergraph/docs/specs/finalizer-contract.spec.md`

## Behaviours

### PRD-B1 The description lists the task's acceptance criteria

WHEN the last stage writes the description THE last stage SHALL list under `Acceptance criteria of the task` the lines of the triage note's `Acceptance criteria` section that are not a criterion the thread's adjustment lists as left out (CTD-B1), the first 14 of them.

- GIVEN a triage note whose section holds one criterion WHEN the description is written THEN the heading lists that criterion as the note states it
- GIVEN a triage note whose section holds 15 lines WHEN the description is written THEN the heading lists the first 14
- GIVEN a triage note of three criteria and a thread that left out the third WHEN the description is written THEN the heading lists the first two and not the third

### PRD-B2 The description lists what each changed spec gained or lost

WHEN the run changed a spec or a decision record THE last stage SHALL list under `Read these` each changed spec by its path with the behaviour and criterion lines it gained or lost since the run's base, the first 14, and each changed decision record by its path.

- GIVEN a spec that gained a behaviour heading, its sentence and a criterion, and some prose WHEN the description is written THEN `Read these` lists the spec's path and the three lines as added and none of the prose
- GIVEN a spec changed with no behaviour or criterion line changed WHEN the description is written THEN `Read these` lists the spec's path and says that no such line changed
- GIVEN a run that changed no spec and no decision record WHEN the description is written THEN `Read these` says that none changed

### PRD-B3 The description lists decisions, open questions and deviations

WHEN the hand-off lists decisions or open questions, or the code report lists deviations, THE last stage SHALL list each kind that lists something under its own heading, `Decisions taken`, `Open questions` or `Deviations from the plan`, the first 14 lines of each.

- GIVEN a hand-off whose decisions list one decision and whose open questions say `None` WHEN the description is written THEN it has `Decisions taken` with the decision and no `Open questions` heading
- GIVEN a code report whose deviations list one deviation WHEN the description is written THEN `Deviations from the plan` lists it
- GIVEN a code report whose deviations say `None` WHEN the description is written THEN it has no `Deviations from the plan` heading

### PRD-B4 The notes that steps handed to each other are named by path

WHEN the run wrote the triage note, the hand-off, the plan or the code report THE last stage SHALL name each of them by its path in a line that says they are not needed for review.

- GIVEN a run that wrote the four documents WHEN the description is written THEN the line names the four paths and says they are not needed for review
- GIVEN a run that wrote no plan WHEN the description is written THEN the line names the other three

### PRD-B5 The description is never committed

WHEN the last stage writes the description THE last stage SHALL write it where no step commits it.

- GIVEN a run whose last stage wrote the description WHEN the workspace's status is read THEN it lists no description file, and no commit of the branch holds one

### PRD-B6 A description that cannot be written never fails the last stage

WHEN the description cannot be written at level `pull_request` ([DLV-B2](delivery-level.spec.md)) THE last stage SHALL still push the branch and open or reuse the draft pull request, with no description.

- GIVEN a workspace in which the description cannot be written WHEN the last stage runs on a branch with no open pull request THEN the draft pull request is opened with no description

### PRD-B7 A new pull request gets the description

WHEN the last stage opens a draft pull request THE last stage SHALL give it the description.

- GIVEN a pushed branch with no open pull request WHEN the last stage runs THEN the draft pull request it opens carries the description

### PRD-B8 An open pull request gets the new description

WHEN the last stage runs at level `pull_request` and the branch already has an open pull request THE last stage SHALL replace that pull request's description with the new one.

- GIVEN a pushed branch whose pull request is open WHEN the last stage runs THEN no second pull request is opened and the open one carries the new description
- GIVEN a host that refuses the replacement WHEN the last stage runs THEN its result says that the description was not updated
- GIVEN a branch whose pull request is open WHEN the last stage runs at level `push` THEN the open pull request's description is not replaced

### PRD-B9 The findings that block nothing are listed

WHEN the findings document lists a finding marked not blocking, in either of its sections, THE last stage SHALL list it under `Review findings that block nothing`, after `Read these`, with its file, line and text.

- GIVEN a findings document with finding 1, blocking, and findings 2 and 3, not blocking WHEN the description is written THEN the heading lists findings 2 and 3 with their files, lines and texts and does not list finding 1
- GIVEN a findings document whose `Findings` section says `None` WHEN the description is written THEN it has no such heading
- GIVEN a run with no findings document WHEN the description is written THEN it has no such heading

### PRD-B10 The existing gaps are listed on one line

WHEN the last result of the outcome check reported a criterion as an existing gap ([SBS-B7](side-by-side-runs.spec.md)) THE last stage SHALL write one line that starts `Existing gaps:` and lists the id of each such criterion once.

- GIVEN a last result that reported existing gaps for more than one criterion WHEN the description is written THEN one line starts `Existing gaps:` and names the id of each of them
- GIVEN a criterion that an earlier result and the last result both reported as an existing gap WHEN the description is written THEN its id is on the line once
- GIVEN a last result that reported no existing gap WHEN the description is written THEN the description has no such line

### PRD-B11 The starts and the seconds of the verification commands are on one line

WHEN the last result of the outcome check holds the starts and the seconds of the run's verification commands ([VCG-B5](verification-commands.spec.md)) THE last stage SHALL write one line that starts `Verification commands:` and gives the number of starts and the seconds as that result holds them.

- GIVEN a last result whose facts hold 2 starts and 220 seconds WHEN the description is written THEN one line starts `Verification commands:` and gives 2 starts and 220 seconds
- GIVEN a last result that holds neither figure WHEN the description is written THEN the description has no such line

### PRD-B12 The criteria left out are listed as not done

WHEN the last stage writes the description of a thread whose adjustment lists a criterion as left out (CTN-B14) THE last stage SHALL list under `Criteria not done`, directly after `Acceptance criteria of the task`, each such entry with its reason and the criterion its label names (CTD-B1), under a first line that says how many criteria were left out.

- GIVEN a triage note of three criteria and a thread that left out `c3` for a stated reason WHEN the description is written THEN `Criteria not done` says that one criterion was left out and lists the third criterion with that reason, and `Acceptance criteria of the task` does not list it
- GIVEN a thread that left out an entry whose label names no criterion WHEN the description is written THEN `Criteria not done` lists the label with its reason and no criterion
- GIVEN a thread that only changed a criterion, or one that continues none WHEN the description is written THEN the description has no `Criteria not done` heading

### PRD-B13 The criteria changed are listed with their reason

WHEN the last stage writes the description of a thread whose adjustment lists a criterion as changed THE last stage SHALL list under `Criteria changed`, after `Acceptance criteria of the task` and after `Criteria not done` when that heading is written, each such entry with its reason and the criterion its label names.

- GIVEN a thread that changed `c1` for a stated reason WHEN the description is written THEN `Criteria changed` lists the first criterion with that reason and `Acceptance criteria of the task` still lists it as the triage note states it
- GIVEN a thread that left out `c3` and changed `c1` WHEN the description is written THEN `Criteria not done` comes before `Criteria changed`
- GIVEN a thread that left out a criterion and changed none, or one that continues none WHEN the description is written THEN the description has no `Criteria changed` heading

### PRD-B14 The tests that failed once and passed once are counted on one line

WHEN the gates of the run counted tests as failed once and passed once ([FTC-B14](failing-test-comparison.spec.md)) THE last stage SHALL write one line that starts `Tests that failed once and passed once:` and gives how many there are and that the outcome check names them, and no name of a test.

- GIVEN a run in which the gates counted 2 tests as failed once and passed once WHEN the description is written THEN one line starts `Tests that failed once and passed once:` and gives 2, and no name of either test is in the description
- GIVEN a run in which none was counted WHEN the description is written THEN the description has no such line

## Acceptance criteria

- PRD-AC1 (PRD-B1): The description built from a triage note with one criterion lists it under `Acceptance criteria of the task`, from a note whose section holds 15 lines lists the first 14, and from a note of three criteria whose third the thread's adjustment left out lists the first two
- PRD-AC2 (PRD-B2): The description built from a run that changed a spec lists under `Read these` the spec's path and its added behaviour heading, behaviour sentence and criterion and none of the added prose, names a spec with no such line changed as such, lists a changed decision record by its path, and says that none changed for a run that changed neither
- PRD-AC3 (PRD-B3): The description built from a hand-off with one decision and `None` for open questions has `Decisions taken` and no `Open questions` heading, and one built from a code report with one deviation lists it under `Deviations from the plan`, while a code report whose deviations say `None` gives no such heading
- PRD-AC4 (PRD-B4): The description names the triage note, the hand-off, the plan and the code report the run wrote by their paths in a line that says they are not needed for review, and names no document the run did not write
- PRD-AC5 (PRD-B5): After the last stage the workspace's status lists no description file and no commit of the branch holds one
- PRD-AC6 (PRD-B6): The last stage of a run at level `pull_request` whose description cannot be written ends with the draft pull request opened by a command that carries no description
- PRD-AC7 (PRD-B7): The draft pull request that the last stage opens is given the description the last stage wrote
- PRD-AC8 (PRD-B8): For a run at level `pull_request` and a branch whose pull request is open, the last stage opens no second pull request and replaces the description of the open one, and its result says that the description was not updated when the replacement is refused; at level `push` it replaces no description
- PRD-AC9 (PRD-B9): The description built from a findings document with findings 1, blocking, and 2 and 3, not blocking, lists findings 2 and 3 with their files, lines and texts after `Read these` and not finding 1, and has no such heading for a document that says `None` and for a run with no document
- PRD-AC10 (PRD-B10): The description built from a run whose last outcome check reported existing gaps for more than one criterion has one line that starts `Existing gaps:` and names the id of each of them, each once also when an earlier result reported one of them, and the description of a run whose last result reported none has no such line
- PRD-AC11 (PRD-B11): The description built from a run whose last outcome check holds 2 starts and 220 seconds of verification commands has one line that starts `Verification commands:` and gives both figures, and the description of a run whose last result holds neither has no such line
- PRD-AC12 (PRD-B12): The description built in a fixture run started with `--continues` and a `--left-out` entry for the third of three criteria has a heading `Criteria not done` directly after `Acceptance criteria of the task` that says one criterion was left out and lists the third criterion with its reason, the outcome record of the same run holds the verdict `met_with_open`, an entry whose label names no criterion is listed with its label and reason, and the description of a run that only changed a criterion, or continues none, has no such heading
- PRD-AC13 (PRD-B13): The description built in a fixture run started with `--continues`, a `--left-out` entry and a `--changed` entry lists the changed criterion and its reason under `Criteria changed` after `Criteria not done`, while `Acceptance criteria of the task` still lists the changed criterion, and the description of a run with no `--changed` entry has no such heading
- PRD-AC14 (PRD-B14): The description built from a run in which the gates counted 2 tests as failed once and passed once has one line that starts `Tests that failed once and passed once:` and gives 2 and holds no name of either test, and the description of a run in which none was counted has no such line
