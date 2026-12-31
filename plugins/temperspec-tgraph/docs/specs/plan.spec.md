# plan

## 1. Overview

The plan traces every acceptance criterion to requirements and phases, states its complexity, and agrees with the specs

Part of the [overview](overview.spec.md). The plan prompt tells the session how to read while it plans: it states the complexity from the signs it has before it reads code for task rows, spends a call only where it adds a fact, and on a trip back to an existing plan starts from the reason of the visit.

## Depends on

- `../../../tempergraph/docs/specs/prompt-rendering.spec.md`: the reason of a visit is a section of the rendered prompt (PRM-B6)

## Does not own

- Which completed marks of a plan's rows survive a trip back to the plan: `kept-marks.spec.md`

## 2. Behaviours

### PLN-B1 The prompt tells the session to state the complexity before it reads code for task rows

WHEN the plan step is prompted THE workflow SHALL have the prompt tell the session to read no code beyond what a phase's goal and weight and the documents to update need until it has stated the plan's complexity from the signs it has, measured against the limits of the plan rule.

- GIVEN the plan prompt WHEN it is read THEN it names the phases, a heavy phase, the verification commands and the size of the specs as the signs the complexity is stated from
- GIVEN the same prompt WHEN it is read THEN it tells the session to state `simple` when none of those four signs is over its limit, a sign at its limit not being over, because the signs that need rows do not exist before the rows are written
- GIVEN the same prompt WHEN its numbered steps are read in order THEN the step that states the complexity comes before the step that reads the code of the task rows

### PLN-B2 A complex plan leaves the row-level reading to the expand step

WHEN the plan step is prompted THE workflow SHALL have the prompt tell the session that a plan it states as `complex` leaves to the expand step the searches for tests that pin a type or a signature, the sizes of the files the rows name and the counts of the rows, saying that the expand step reads the code for its rows itself.

- GIVEN the plan prompt WHEN it is read THEN it tells the session that a `complex` plan leaves the searches for tests that pin a type or a signature to the expand step
- GIVEN the same prompt WHEN it is read THEN it tells the session that a `complex` plan leaves the sizes of the files the rows name and the counts of the rows to the expand step
- GIVEN the same prompt WHEN it is read THEN it says that the expand step reads the code for its rows itself

### PLN-B3 A simple plan reads the code its task rows need

WHEN the plan step is prompted THE workflow SHALL have the prompt tell the session that a plan it states as `simple` reads the code its task rows need.

- GIVEN the plan prompt WHEN it is read THEN it tells the session that a `simple` plan reads the code a task row changes before it writes the row
- GIVEN the same prompt WHEN it is read THEN it tells the session that a `simple` plan searches the tests for code that pins a type or a signature before a row that changes one

### PLN-B4 The prompt tells the session to spend a call only where it adds a fact

WHEN the plan step is prompted THE workflow SHALL have the prompt tell the session to spend a call only where it adds a fact, saying that every call replays the whole context, so a call that adds no fact costs as much as one that does.

- GIVEN the plan prompt WHEN it is read THEN it tells the session to read by the one range or search that finds what it needs, never a file in adjacent slices and never a file twice
- GIVEN the same prompt WHEN it is read THEN it tells the session to repeat no search whose answer it holds
- GIVEN the same prompt WHEN it is read THEN it tells the session to write the marks or the table of one phase in one edit

### PLN-B5 The prompt repeats no sentence

WHEN the plan step is prompted THE workflow SHALL have the prompt hold no sentence twice.

- GIVEN the plan prompt WHEN its sentences are compared with case and spacing ignored THEN no sentence appears twice

### PLN-B6 A trip back starts from the reason of the visit and the plan

WHEN the plan step is prompted THE workflow SHALL have the prompt tell the session that, on a trip back to an existing plan, when the prompt carries the reason of the visit (PRM-B6), it starts from that reason and the plan it has.

- GIVEN the plan prompt WHEN it is read THEN it tells the session that, when a plan exists and the prompt carries the reason of the visit, it starts from that reason and the plan
- GIVEN the same prompt WHEN it is read THEN it tells the session that a visit with no plan yet, or with no reason of the visit, starts from the hand-off's reading list (ts-plan-reading)

### PLN-B7 A trip back opens a document or code only for what the reason or a changed row needs

WHEN the plan step is prompted THE workflow SHALL have the prompt tell the session that, on a trip back to an existing plan, when the prompt carries the reason of the visit, it opens the triage note, the hand-off, a spec or code only for what the reason names or a changed row needs, and only by the ranges needed.

- GIVEN the plan prompt WHEN it is read THEN it tells the session that, on such a trip back, it opens the triage note, the hand-off, a spec or code only for what the reason names or a changed row needs
- GIVEN the same prompt WHEN it is read THEN it tells the session that, on such a trip back, it opens each of them only by the ranges needed

### PLN-B8 A trip back opens the rule files as any visit does

WHEN the plan step is prompted THE workflow SHALL have the prompt tell the session that, on a trip back to an existing plan, when the prompt carries the reason of the visit, it opens each rule file it must follow, as on any visit.

- GIVEN the plan prompt WHEN it is read THEN it tells the session that, on such a trip back, it opens each rule file it must follow
- GIVEN the same prompt WHEN it is read THEN the reads it lets a trip back skip (PLN-B9) include no rule file

### PLN-B9 A trip back that only mends marks may skip named reads

WHEN the plan step is prompted THE workflow SHALL have the prompt tell the session that a trip back to an existing plan, when its reason concerns only completed marks, may skip reading the triage note, the hand-off, the specs and the code.

- GIVEN the plan prompt WHEN it is read THEN it names the triage note, the hand-off, the specs and the code as the reads that a visit that only mends marks may skip
- GIVEN the same prompt WHEN it is read THEN it names no rule file among those reads

### PLN-B10 A trip back keeps the rows of a complex plan

WHEN the plan step is prompted THE workflow SHALL have the prompt tell the session that, on a trip back to a `complex` plan that holds task rows, it keeps those rows and edits the plan in place.

- GIVEN the plan prompt WHEN it is read THEN it tells the session that a `complex` plan that holds task rows keeps them on a trip back and is edited in place
- GIVEN the same prompt WHEN it is read THEN it tells the session that the task rows of a `complex` plan that holds none are written by the expand step

### PLN-B11 The prompt's references to its steps agree with its numbering

WHEN the plan step is prompted THE workflow SHALL have each step number that the prompt names be the number of the step that the sentence naming it refers to.

- GIVEN the plan prompt WHEN a sentence names a step of its procedure by number THEN the step with that number is the step the sentence refers to
- GIVEN the same prompt WHEN its procedure is read THEN its steps are numbered from 1 in order and no number is used twice

## 3. Acceptance criteria of the behaviours

- PLN-AC1 (PLN-B1): The plan prompt tells the session to read no code beyond what a phase's goal and weight and the documents to update need until it has stated the plan's complexity from the signs it has, which it names as the phases, a heavy phase, the verification commands and the size of the specs, against the limits of the plan rule, and tells it to state `simple` when none of those four signs is over its limit, a sign at its limit not being over
- PLN-AC2 (PLN-B1): In the plan prompt the numbered step that states the complexity comes before the numbered step that reads the code of the task rows
- PLN-AC3 (PLN-B2): The plan prompt tells the session that a `complex` plan leaves the searches for tests that pin a type or a signature, the sizes of the files the rows name and the counts of the rows to the expand step
- PLN-AC4 (PLN-B2): The plan prompt says that the expand step reads the code for its rows itself
- PLN-AC5 (PLN-B3): The plan prompt tells the session that a `simple` plan reads the code a task row changes before it writes the row, and searches the tests for code that pins a type or a signature before a row that changes one
- PLN-AC6 (PLN-B4): The plan prompt tells the session to spend a call only where it adds a fact, to read by the one range or search that finds what it needs and never a file in adjacent slices or twice, to repeat no search whose answer it holds, and to write the marks or the table of one phase in one edit
- PLN-AC7 (PLN-B4): The plan prompt says that every call replays the whole context, so a call that adds no fact costs as much as one that does
- PLN-AC8 (PLN-B5): No sentence of the plan prompt appears twice in it, with case and spacing ignored
- PLN-AC9 (PLN-B6): The plan prompt tells the session that, on a trip back to an existing plan, when the prompt carries the reason of the visit, it starts from that reason and the plan it has
- PLN-AC10 (PLN-B7): The plan prompt tells the session that, on a trip back to an existing plan, when the prompt carries the reason of the visit, it opens the triage note, the hand-off, a spec or code only for what the reason names or a changed row needs, and only by the ranges needed
- PLN-AC11 (PLN-B8): The plan prompt tells the session that, on a trip back to an existing plan, when the prompt carries the reason of the visit, it opens each rule file it must follow
- PLN-AC12 (PLN-B9): The plan prompt names the triage note, the hand-off, the specs and the code, and no rule file, as the reads that a visit that only mends marks may skip
- PLN-AC13 (PLN-B10): The plan prompt tells the session that, on a trip back to a `complex` plan that holds task rows, it keeps those rows and edits the plan in place
- PLN-AC14 (PLN-B11): Each step number that the plan prompt names is the number of the step that the naming sentence refers to, and the steps of its procedure are numbered from 1 in order with no number used twice

## 6. Acceptance criteria

- [ ] ts-plan-form The plan has each section the plan rule requires, with the status `planned` and a completed mark only on a row that kept its mark through a trip back (KMK-B1 to KMK-B4), and every task row of a simple plan passes the row rules of PRW-B1 to PRW-B5
- [ ] ts-plan-trace Every acceptance criterion in the triage note that the thread's adjustment does not leave out (CTD-B10) is named by at least one plan requirement, and in a simple plan by a proof row with its test file and command
- [ ] ts-plan-links In a simple plan every task row names a requirement of the plan, every requirement is named by a row, and every document that an item under Docs to update begins with is the file of a docs row, so that a document made false by the work is not left as it was (PDL-B1 to PDL-B3)
- [ ] ts-plan-size The complexity value matches the plan's measured signs
- [ ] ts-plan-scope No requirement or task row says it does less than asked (a stub, a placeholder, for now, a later task)
- [ ] ts-plan-ruleread Each rule file the plan prompt names (plan.rule.md, documents.rule.md) that the repository holds under .claude/rules/temperspec/ is opened with the read tool in the session
- [ ] ts-plan-commit Every file the plan step changed is committed
- [ ] ts-plan-spec No plan requirement contradicts a behaviour of a spec the plan references
- [ ] ts-plan-pins The verification list of a simple plan runs every test file that pins what the plan edits, being a test that carries an id of a spec the plan edits, tests the form of such a spec or names an edited file by its path, where a test of the last kind may instead be named in the plan with why it is not run (VFL-B1 to VFL-B4, VFL-B7)
- [ ] ts-plan-budget No spec the plan edits is over 400 lines or 30,720 bytes when the plan check runs (VFL-B5)
- [ ] ts-plan-arch No plan row contradicts an architectural behaviour, a `Does not own` row or an accepted decision record of a spec that owns the file the row changes, as the plan check gives them from the file-to-spec index (ABH-B23 to ABH-B25)

## 7. Package facts

- [ ] ts-plan-reading The plan prompt tells the session to start from the hand-off's reading list and to open another file only for what the list does not answer
