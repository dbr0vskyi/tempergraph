# Independent review

## Purpose

What reads a run's change before the outcome gate, in a session that knows nothing of the run's own reasoning, so that a defect that every gate of the run passed is found while the run can still go back and fix it. After the code step ([code join](code-join.spec.md)) a reader is given the change and the task's acceptance criteria and reads the repository; it changes no file but its findings document. It numbers what it finds and marks each finding blocking, not blocking or cannot be met ([review findings](review-findings.spec.md)). A blocking finding sends the run back once, to the plan step or to the code step (a run in the quick lane, which has no plan step, only to the code step); a finding that is not blocking blocks nothing and is listed in the draft pull request's description ([pull request description](pull-request-description.spec.md)); a finding marked `cannot be met` pauses the run. The *review unit* is the step whose reader writes the findings document, and the *verdict unit* is the script unit that runs directly after it and decides from the document whether a blocking finding remains ([review blockers](review-blockers.spec.md)). The *change* is what the run's branch changed since the run's own base (the run's base commit when it merged nothing), leaving out the hand-over documents and the files that the prepare step wrote or changed ([project note](project-note.spec.md), [RCM-B9](repository-commands.spec.md)). A *hand-over document* is a document that a step of the run writes for a later step or for the owner to read about the run: the triage note, the setup note, the hand-off, the plan, the code report and the findings document. The change *touches* a file when it adds, changes or deletes it. The *scope* of a run in the quick lane is the lines of its triage note's Change section, which name the files, the tests, the verification commands and the spec edits of the change. This spec does not own what the judges of the other gates read ([judge reading](judge-reading.spec.md)), the final criteria ([outcome gate](outcome-gate.spec.md)), or the engine's trip back and the pause of a spent budget ([BUD-B4](../../../tempergraph/docs/specs/budgets-and-failures.spec.md), [HUM-B8](../../../tempergraph/docs/specs/gate-and-human.spec.md)). The reasons are in [the decision on independence](../adr/review-independence-is-held-by-inputs-and-the-session-record.adr.md) and [the decision on the quick lane](../adr/a-quick-lane-run-takes-a-bounded-spec-edit-and-the-review-unit.adr.md). The owner who reads a run's pull request and the maintainers of the workflow depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `regeneration.spec.md`: the regeneration unit that runs between the code step and the join; a generated file, an output of a regeneration
- `session-record-checks.spec.md`: without a session record the criterion does not apply (SRC-B8)
- `../../../tempergraph/docs/specs/script-units-and-hybrid-steps.spec.md`: the run's own base a script is given (SCR-B11)
- `../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: the run's own base a check reads (CHK-B10)
- `../../../tempergraph/docs/specs/criterion-cannot-be-met.spec.md`: the pause for a statement that a criterion cannot be met, and what it shows (CNM-B9, CNM-B5)
- `../../../tempergraph/docs/specs/repeated-block-pause.spec.md`: the pause for a block that repeats, and what it shows (RBP-B1, RBP-B5)
- Outside: git, which builds the change and the file list and whose failure fails the attempt (IRV-B18)

## Does not own

- What makes a run a quick-lane run, and the limits of that lane: `triage.spec.md`
- Who decides whether a blocking finding remains, the step the check names and the fact it states: `review-blockers.spec.md`

## Behaviours

### IRV-B1 The review follows the code step

WHEN a run passes the code step THE workflow SHALL run the review before the outcome gate, in every lane, whether the plan was built at once or one phase at a time.

- GIVEN a run that built its plan at once in one session, or one phase at a time, and passed the code step WHEN it goes on THEN the review runs and the outcome gate runs after it
- GIVEN a run in the quick lane that passed the code step WHEN it goes on THEN the regeneration unit runs, then the review, then the outcome gate ([RGN-B21](regeneration.spec.md))
- GIVEN a run that ends after discovery with documents only WHEN it ends THEN it takes no review

### IRV-B2 The reader of a quick-lane run is given the scope

WHEN the reader starts THE review unit SHALL hand it the scope when the run is in the quick lane, and no scope when it is not.

- GIVEN a run in the quick lane whose triage note has a Change section of four lines WHEN the reader starts THEN it is handed those four lines as the scope
- GIVEN a run in any other lane WHEN the reader starts THEN it is handed no scope
- GIVEN a run that was in the quick lane at an earlier review and has left it WHEN its next review starts THEN the reader is handed no scope

### IRV-B3 The reader is given the change

WHEN the reader starts THE review unit SHALL hand it the change since the run's own base ([SCR-B11](../../../tempergraph/docs/specs/script-units-and-hybrid-steps.spec.md)), whoever made each commit and whatever its subject, with no hand-over document in it and no file that the prepare step wrote or changed.

- GIVEN a run whose commits changed a source file and a test file, edited a spec, deleted a file and wrote a plan, a hand-off and a code report WHEN the reader starts THEN the change it is handed holds the source file, the test file, the spec's edit and the deletion and none of the three documents
- GIVEN a commit that no step of the run made, between two commits of steps WHEN the reader starts THEN the change holds the files of the commits before it, of that commit and after it
- GIVEN a review that follows a trip back, in a run whose branch merged the head of its base branch after the base branch changed a file that the run did not WHEN the reader starts THEN the change holds the commits of both visits since the run's own base, and neither it nor the file list holds that file

### IRV-B4 The reader is given the acceptance criteria

WHEN the reader starts THE review unit SHALL hand it the task's acceptance criteria, numbered as the triage note numbers them, and of the rest of the triage note nothing but the scope that IRV-B2 gives a quick-lane run.

- GIVEN a triage note with three numbered criteria, two gaps and an owner decision WHEN the reader starts THEN it is handed the three criteria with their numbers and nothing of the gaps or of the owner decision
- GIVEN the triage note of a quick-lane run with two criteria, a gap and a Change section WHEN the reader starts THEN it is handed the two criteria and, as the scope, the Change section's lines, and nothing of the gap

### IRV-B5 The reader's prompt and values hold nothing of the run's reasoning

WHEN the reader's prompt is rendered THE review unit SHALL keep out of it, and out of each value it reads, the text of the plan, the hand-off, the code report, any earlier judgement and any step's session, and the path of every hand-over document.

- GIVEN a run whose earlier gates left unmet warnings and whose steps ended with accounts WHEN the reader's prompt is rendered THEN it holds no warning and no account
- GIVEN a run that wrote a plan, a hand-off and a code report WHEN the reader's prompt is rendered THEN it holds no line of them and no path of them
- GIVEN a review that follows a trip back WHEN the reader's prompt is rendered THEN it holds nothing of the first review's findings

### IRV-B6 The reader opens no hand-over document

WHEN the reader's session ends THE review unit SHALL fail its check, naming the document, for each hand-over document that the session opened.

- GIVEN a session that opened the plan with the read tool WHEN the check runs THEN it fails and names the plan
- GIVEN a session that only searched the repository and opened no hand-over document WHEN the check runs THEN it does not fail for a hand-over document
- GIVEN a session of which the engine gives no record WHEN the check runs THEN the criterion does not apply, as [SRC-B8](session-record-checks.spec.md) says

### IRV-B7 The reader changes only its findings document

WHEN the reader's session ends THE review unit SHALL fail its check, naming the file, when the session wrote or edited a file other than the findings document.

- GIVEN a session that wrote the findings document and edited a source file WHEN the check runs THEN it fails and names the source file
- GIVEN a session that wrote only the findings document WHEN the check runs THEN it does not fail for a file

### IRV-B8 What each mark means

WHEN the reader is briefed THE review unit SHALL tell it to mark a finding blocking only when a person using the change as the acceptance criteria describe would meet the defect as a wrong or missing result, a failure, a hang, a loss of data or a break of behaviour the repository had before the change, to mark a finding `cannot be met` only when a fact no step of the run can change keeps an acceptance criterion from being met as written, and to mark every other finding not blocking.

- GIVEN the reader's brief WHEN a person reads it THEN it says that a wrong or missing result, a failure, a hang, a loss of data and a break of earlier behaviour are blocking
- GIVEN the reader's brief WHEN a person reads it THEN it says that a finding is marked `cannot be met` only for a fact no step of the run can change, and that a defect a step could fix is never marked so
- GIVEN the reader's brief WHEN a person reads it THEN it says that every other finding, such as a name that could be clearer, is not blocking

### IRV-B9 A blocking finding on a file the change touches goes back to the code step

WHEN a review lists blocking findings and each names a file that the change touches THE workflow SHALL send the run back to the code step.

- GIVEN a review with one blocking finding on a changed source file and one finding that is not blocking WHEN the review ends THEN the run goes back to the code step
- GIVEN a review with a blocking finding on a spec that the change edited WHEN the review ends THEN the run goes back to the code step

### IRV-B10 A blocking finding on a file the change does not touch goes back to the plan step

WHEN a review of a run outside the quick lane lists a blocking finding that names a file the change does not touch THE workflow SHALL send the run back to the plan step, whatever the other blocking findings name.

- GIVEN a review of a run outside the quick lane with one blocking finding on a file the change does not touch WHEN the review ends THEN the run goes back to the plan step
- GIVEN a review of a run outside the quick lane with a blocking finding on a changed file and another on a file the change does not touch WHEN the review ends THEN the run goes back to the plan step

### IRV-B27 Every blocking finding of a quick-lane run goes back to the code step

WHEN a review of a run in the quick lane lists a blocking finding THE workflow SHALL send the run back to the code step, whichever file the finding names.

- GIVEN a review of a quick-lane run with one blocking finding on a file the change does not touch WHEN the review ends THEN the run goes back to the code step and not to the plan step
- GIVEN a review of a quick-lane run with a blocking finding on a changed file and another on a file the change does not touch WHEN the review ends THEN the run goes back to the code step

### IRV-B11 The step the run goes back to is given the blocking findings, numbered

WHEN the review sends the run back THE workflow SHALL give the step it goes back to, as the reason for its visit, each blocking finding with its number, file, line and text, in the order of the findings document, and no finding that is not blocking.

- GIVEN a review whose findings 1 and 3 are blocking and whose finding 2 is not WHEN the run goes back THEN the reason for the visit holds findings 1 and 3 with their numbers, files, lines and texts and does not hold finding 2

### IRV-B12 One trip back

WHEN a review has sent the run back THE workflow SHALL send it back no second time, whichever step the findings of a later review name.

- GIVEN a first review that sent the run to the code step and a second review with a blocking finding on a file the change does not touch WHEN the second review ends THEN the run is not sent to the plan step
- GIVEN a first review that sent the run to the plan step and a second review with a blocking finding on a changed file WHEN the second review ends THEN the run is not sent to the code step

### IRV-B13 A blocking finding left after the trip back pauses the run as a repeated block

WHEN a review that follows a trip back lists a blocking finding and no finding marked `cannot be met` THE workflow SHALL pause the run with the reason `block_repeat`, showing in the pause each blocking finding left by its number, file, line and text, the criterion `ts-rev-blockers` that an earlier visit of the verdict unit also blocked on, and each visit of the verdict unit that blocked on it with its cost ([RBP-B1 and RBP-B5](../../../tempergraph/docs/specs/repeated-block-pause.spec.md)).

- GIVEN a second review with two blocking findings and one finding that is not blocking WHEN it ends THEN the run pauses with the reason `block_repeat`, the pause shows the two blocking findings and not the third, and names `ts-rev-blockers` with the visits 1 and 2 of the verdict unit and the cost of each
- GIVEN a second review with no blocking finding WHEN it ends THEN the run does not pause for the review
- GIVEN an operator who set the verdict unit's `on_budget_spent` to `stop` and a second review with a blocking finding WHEN it ends THEN the process exits 3 with the same pause and does not exit 5

### IRV-B14 No blocking finding lets the run go on

WHEN a review lists no blocking finding and no finding marked `cannot be met` THE workflow SHALL go on to the outcome gate with no trip back, whatever it lists as not blocking.

- GIVEN a review of a clean change whose findings say `None` WHEN it ends THEN the outcome gate runs next and no step runs again
- GIVEN a review whose findings are all not blocking WHEN it ends THEN the outcome gate runs next and no step runs again

### IRV-B28 A finding marked `cannot be met` pauses the run

WHEN a review lists a finding marked `cannot be met` THE workflow SHALL pause the run with the reason `cannot_be_met`, instead of any trip back that IRV-B9, IRV-B10 and IRV-B27 give, showing the fact the reader gave under the criterion `ts-rev-blockers` ([CNM-B9 and CNM-B5](../../../tempergraph/docs/specs/criterion-cannot-be-met.spec.md)), whichever other findings the review lists.

- GIVEN a review whose one finding is marked `cannot be met` WHEN it ends THEN the run pauses with the reason `cannot_be_met`, the pause shows the reader's fact under `ts-rev-blockers`, and no step runs after the review
- GIVEN a review that lists a finding marked `cannot be met` and a finding marked blocking WHEN it ends THEN the run pauses with the reason `cannot_be_met`, the pause lists the blocking finding by its number, file, line and text beside the fact, and the run goes back to neither step
- GIVEN a review that lists a finding marked blocking and none marked `cannot be met` WHEN it ends THEN the run goes back as IRV-B9, IRV-B10 and IRV-B27 say

### IRV-B15 A change built from another base fails the check

WHEN the commit that the reader's change was built from is not the run's own base that the review's check reads ([CHK-B10](../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md)) THE review unit SHALL fail its check with a finding that names both commits.

- GIVEN a change built from commit A and a check that reads commit B as the run's own base WHEN the check runs THEN it fails with a finding that names A and B
- GIVEN a change built from the commit that the check reads as the run's own base WHEN the check runs THEN it does not fail for a base

### IRV-B16 An empty change fails the check

WHEN the reader was given no change although the run changed a file that is neither a hand-over document nor a file that the prepare step wrote or changed THE review unit SHALL fail its check with a finding that says the reader was given no change.

- GIVEN a run that changed a source file and a reader whose change is empty WHEN the check runs THEN it fails with a finding that says the reader was given no change
- GIVEN a run whose changed files are hand-over documents alone and a reader whose change is empty WHEN the check runs THEN it does not fail for an empty change
- GIVEN a run that changed a source file and a reader whose change holds it WHEN the check runs THEN it does not fail for an empty change

### IRV-B17 A run with no base commit fails the check

WHEN the run has no base commit THE review unit SHALL fail its check with a finding that says the reader was given no change because the run has no base commit.

- GIVEN a run in place, which has no base commit WHEN the check runs THEN it fails with a finding that says the run has no base commit
- GIVEN a run in a worktree, which has a base commit WHEN the check runs THEN it does not fail for a missing base commit

### IRV-B18 A git command that fails or does not finish fails the attempt

WHEN a git command that builds the reader's inputs fails or does not finish within 120 seconds THE review unit SHALL fail the attempt with a finding that names the command.

- GIVEN a git that exits with an error on the diff of the run WHEN the reader's inputs are built THEN the attempt fails with a finding that names the diff command
- GIVEN a git that does not finish within 120 seconds WHEN the reader's inputs are built THEN the attempt fails with a finding that names the command
- GIVEN a git that finishes every command WHEN the reader's inputs are built THEN no finding names a command

### IRV-B19 A change that could not be built is not given empty

WHEN a git command that builds the reader's change fails or does not finish THE review unit SHALL leave the reader's inputs with no change, and not with an empty one.

- GIVEN a git that fails on the diff of the run and the change of an earlier review still in the inputs WHEN the reader's inputs are built THEN they hold no change, neither the earlier one nor an empty one

### IRV-B20 The reader is given a file list

WHEN the reader starts THE review unit SHALL hand it a file list beside the change, with one row for each file of the change and, in the row, the number of lines added to the file and the number removed from it.

- GIVEN a change that adds three lines to one file, removes two lines from a second and deletes a third of five lines WHEN the reader starts THEN the file list has three rows: 3 added and 0 removed, 0 added and 2 removed, and 0 added and 5 removed
- GIVEN a run that also wrote a plan and a hand-off WHEN the reader starts THEN no row of the file list names either

### IRV-B21 Generated files are listed last and marked

WHEN a file of the change is a generated file ([regeneration](regeneration.spec.md)) THE review unit SHALL list it in the file list after every file that is not generated and mark its row as generated.

- GIVEN a change of a source file, of a stamp that a declared regeneration writes and of a second source file WHEN the reader starts THEN the file list holds the two source files first and the stamp last, its row marked as generated
- GIVEN a regeneration whose declared output is a folder and a changed file inside that folder WHEN the reader starts THEN that file is listed last and its row is marked as generated
- GIVEN a repository that declares no regeneration WHEN the reader starts THEN no row is marked as generated

### IRV-B22 The brief names the file list and says to open it first

WHEN the reader is briefed THE review unit SHALL tell it that a file list stands beside the change and to open the file list before the change.

- GIVEN the reader's brief WHEN a person reads it THEN it names the file list and says to open it before the change

### IRV-B23 The brief says to read a change that does not fit one read in pages

WHEN the reader is briefed THE review unit SHALL tell it to read a change that does not fit one read page by page, to its last line.

- GIVEN the reader's brief WHEN a person reads it THEN it says that a change that does not fit one read is read page by page until its last line

### IRV-B24 The brief for a run with a scope asks whether each criterion is met

WHEN the reader is briefed THE review unit SHALL tell it that, when it is handed a scope, it states for each acceptance criterion whether the change meets it and names the test that proves it, and marks a criterion that is not met blocking, as a missing result, except one that IRV-B8 says to mark `cannot be met`.

- GIVEN the reader's brief WHEN a person reads it THEN it says that, for a run with a scope, each acceptance criterion is stated as met or not met with the test that proves it
- GIVEN the reader's brief WHEN a person reads it THEN it says that, for a run with a scope, a criterion that is not met is a blocking finding, unless a fact no step of the run can change keeps it from being met as written, which is marked `cannot be met`

### IRV-B25 The brief for a run with a scope asks whether the code agrees with the specs

WHEN the reader is briefed THE review unit SHALL tell it that, when it is handed a scope, it states for each line of a spec that the change edits, and for each behaviour of a spec that the changed code relies on, whether the code agrees with it, and marks code that disagrees with a spec line blocking, as a wrong result (IRV-B8).

- GIVEN the reader's brief WHEN a person reads it THEN it says that, for a run with a scope, each edited spec line and each behaviour that the changed code relies on is stated as agreeing with the code or not
- GIVEN the reader's brief WHEN a person reads it THEN it says that, for a run with a scope, code that disagrees with a spec line is a blocking finding

### IRV-B26 The brief for a run with a scope bounds the reading

WHEN the reader is briefed THE review unit SHALL tell it that, when it is handed a scope, it reads no further than the files of the change, their tests and the specs that the change edits or that the changed code relies on.

- GIVEN the reader's brief WHEN a person reads it THEN it says that, for a run with a scope, the reading stops at the files of the change, their tests and those specs

## Acceptance criteria

- IRV-AC1 (IRV-B1): A fixture run that passes the code step enters the review and then the outcome gate, on the arm that builds the plan at once, on the arm that builds it one phase at a time and in the quick lane, where the regeneration unit runs between the code step and the review, and a documents-only run enters no review
- IRV-AC2 (IRV-B2): The scope handed to the reader in a fixture run in the quick lane holds the lines of the triage note's Change section, a fixture run in any other lane is handed none, and a run that has left the quick lane after a review that was handed a scope is handed none
- IRV-AC3 (IRV-B3): The change handed to the reader in a fixture run holds the source and test files the run's commits changed, the edit of a spec and a deletion, and holds none of the hand-over documents and none of the files the prepare step wrote or changed; in a review after a trip back it holds the commits of both visits; with a commit that no step made between two commits of steps it holds the files of the commits before it, of that commit and after it
- IRV-AC4 (IRV-B4): The criteria handed to the reader hold the numbered criteria of the triage note and nothing of its gaps or its owner decisions, and the only other lines of the note that a reader is handed are the scope of a quick-lane run
- IRV-AC5 (IRV-B5): On the loaded workflow, the reader's rendered prompt and each value it reads hold no text of the plan, the hand-off, the code report, an earlier judgement or a step's session, no path of a hand-over document and nothing of an earlier review's findings, for a state that holds all of them
- IRV-AC6 (IRV-B6): The review's check fails and names the plan for a session record that shows the plan opened with the read tool, does not fail for a record that shows only a search, and does not apply to a run with no record
- IRV-AC7 (IRV-B7): The review's check fails and names the file for a session record that shows a write or an edit of a file other than the findings document, and does not fail for a record that shows only the findings document
- IRV-AC8 (IRV-B8): The reader's brief says that a wrong or missing result, a failure, a hang, a loss of data and a break of earlier behaviour are blocking, that a finding is marked `cannot be met` only for a fact no step of the run can change, and that every other finding is not blocking
- IRV-AC9 (IRV-B9): A fixture run whose change holds a planted defect in a changed file that every other gate passes is sent back by the review to the code step
- IRV-AC10 (IRV-B10): A fixture run outside the quick lane whose review lists a blocking finding on a file the change does not touch is sent back by the review to the plan step, also when another blocking finding names a changed file
- IRV-AC11 (IRV-B11): The reason for the visit of the step the run goes back to holds each blocking finding with its number, file, line and text, in the order of the findings document, and no finding that is not blocking
- IRV-AC12 (IRV-B12): A fixture run that the review sent back once is sent back by its second review to neither step, whichever file the second review's blocking finding names
- IRV-AC13 (IRV-B13): A fixture run whose second review lists blocking findings pauses with the reason `block_repeat`, and the pause shows each of them with its number, file, line and text, shows no finding that is not blocking and names `ts-rev-blockers` with each visit of the verdict unit that blocked on it and its cost; with the verdict unit's `on_budget_spent` set to `stop` the same run exits 3 with that pause and not 5
- IRV-AC14 (IRV-B14): A fixture run with a clean change passes the review with no trip back and no pause, and so does a run whose findings are all not blocking
- IRV-AC15 (IRV-B15): The review's check fails and names both commits for a change built from one commit when the check reads another commit as the run's own base, and does not fail for a base when the two are the same commit
- IRV-AC16 (IRV-B16): The review's check fails with a finding that says the reader was given no change for a run that changed a source file and an empty change, and does not fail for a run whose changed files are hand-over documents alone or for a change that holds the source file
- IRV-AC17 (IRV-B17): The review's check fails with a finding that says the run has no base commit for a run in place, and does not fail for a run in a worktree
- IRV-AC18 (IRV-B18): With a fixture git that exits with an error on the run's diff and with one that does not finish, the attempt fails in each case and a finding names the command that failed
- IRV-AC19 (IRV-B19): With a fixture git that fails on the run's diff, the reader's inputs hold no change although the change of an earlier review stood there before
- IRV-AC20 (IRV-B20): The file list handed to the reader in a fixture run has one row for each file of the change with the lines added and removed that git counts for it, and a row for none of the hand-over documents
- IRV-AC21 (IRV-B21): In a fixture run whose repository declares a regeneration, a file that it writes and a file inside a folder that it writes are listed after every other file and marked as generated, no other row is marked, and a repository with no declaration has no marked row
- IRV-AC22 (IRV-B22): The reader's brief names the file list and says to open it before the change
- IRV-AC23 (IRV-B23): The reader's brief says that a change that does not fit one read is read page by page until its last line
- IRV-AC24 (IRV-B24): The reader's brief says that, for a run with a scope, each acceptance criterion is stated as met or not met with the test that proves it, and that a criterion that is not met is a blocking finding unless a fact no step of the run can change keeps it from being met as written, which is marked `cannot be met`
- IRV-AC25 (IRV-B25): The reader's brief says that, for a run with a scope, each edited spec line and each behaviour that the changed code relies on is stated as agreeing with the code or not, and that code that disagrees with a spec line is a blocking finding
- IRV-AC26 (IRV-B26): The reader's brief says that, for a run with a scope, the reader reads no further than the files of the change, their tests and the specs that the change edits or that the changed code relies on
- IRV-AC27 (IRV-B27): A fixture run in the quick lane whose review lists a blocking finding on a file the change does not touch is sent back by the review to the code step and not to the plan step, also when another blocking finding names a changed file
- IRV-AC28 (IRV-B3, IRV-B15): In a fixture run whose branch merged the head of its base branch after the base branch changed a file the run did not, the change and the file list handed to the reader hold the run's files and not that file, and the review's check does not fail for a base because the inputs were built from the run's own base
- IRV-AC29 (IRV-B14, IRV-B28): A fixture run with a scripted reader whose first review lists a finding marked `cannot be met` pauses with the reason `cannot_be_met`, shows the reader's fact under `ts-rev-blockers`, runs no step after the review and does not go on to the outcome gate; one whose review also lists a blocking finding pauses the same way and lists that finding with its number, file, line and text; one whose review lists a blocking finding and none marked `cannot be met` is sent back as IRV-B9 and IRV-B10 say
- [ ] ts-rev-form Each finding names an existing file, a line inside it and a mark, in numbered order, or the section says None
- [ ] ts-rev-session The reader opened no hand-over document of the run and wrote no file but its draft
- [ ] ts-rev-commit Every file the step left is committed, with nothing uncommitted in the workspace
- [ ] ts-rev-examined The review document names, for each acceptance criterion of the task, the file and line where the review examined it

