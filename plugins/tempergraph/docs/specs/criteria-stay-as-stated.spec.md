# Criteria stay as stated in a run

## Purpose

A run grades each gate by the criteria that its thread's content states, from the start of the thread to its end. Nothing inside the run changes what a criterion says or whether a gate holds it: not a session, whatever it writes, says, stores or claims; not the engine's own retry, trip back or re-open; and not a person's answer at a pause. A run only flags that a criterion looks unreachable, as a judge's statement does ([CNM-B3](criterion-cannot-be-met.spec.md)). A change to a criterion is made outside the run, by a person or an orchestrating agent who has verified the fact ([ADR `a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it`](../adr/a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it.adr.md), beside [ADR `overrides-never-change-what-verifies-the-work`](../adr/overrides-never-change-what-verifies-the-work.adr.md), which says the same of an override; [ADR `a-thread-continues-another-from-an-adjustment-given-at-its-start`](../adr/a-thread-continues-another-from-an-adjustment-given-at-its-start.adr.md) says how work goes on after one).

## Depends on

- `budgets-and-failures.spec.md`: a retry (BUD-B8); a trip back (BUD-B4); an automatic re-open (BUD-B6)
- `criterion-cannot-be-met.spec.md`: the judge's statement that a criterion cannot be met (CNM-B3)
- `criterion-selection.spec.md`: which criteria a judge is shown, and the digest of them in the record (CSL-B3, CSL-B9)
- `gate-and-human.spec.md`: the decisions a person gives (HUM-B12)
- `step-values-and-template-keys.spec.md`: how a prompt and a judge read the adjustment (VAL-B15, VAL-B17)
- `thread-continuation.spec.md`: an adjustment given at a start, and how a check and the finalizer read it (CTN-B1, CTN-B14)

## Does not own

- How a check and the finalizer read the adjustment: `thread-continuation.spec.md`
- How a step's prompt and a judge's prompt read the adjustment: `step-values-and-template-keys.spec.md`
- That an override of a criterion is refused with `not_a_setting`: `run-settings-and-overrides.spec.md`
- Which content a thread runs on and how a person moves it to another: `thread-package-content.spec.md`
- Which criteria a judge is shown from the conditions a criterion declares: `criterion-selection.spec.md`
- How a person's feedback or lasting ruling reaches the next attempt: `reruns-and-feedback.spec.md`

## Behaviours

### CRS-B1 What a session writes, says, stores or claims changes no criterion

WHEN a session of a thread ends, whether a step's, a judge's or another unit's, THE engine SHALL leave every criterion of every gate as the thread's content states it, so that what the next judge is shown, the next pause's `rubric` lists and the next `judgement` record digests ([CSL-B9](criterion-selection.spec.md)) holds each criterion's text, severity, method and declared conditions as the content has them, whatever the session wrote, said, stored or claimed.

- GIVEN a judge whose answer rewrites the text of a criterion in its row and adds a key that lists a changed set of criteria WHEN the gate decides and a later attempt is judged THEN that judge is shown the criteria as the content states them
- GIVEN a step that writes a file holding a changed criterion and ends with a line that asks for a criterion to be left out WHEN its gate decides THEN the judge is shown that criterion as the content states it and grades it
- GIVEN a step that stores a value that a criterion's declared condition reads WHEN its gate decides THEN the criterion is selected as [CSL-B3](criterion-selection.spec.md) says and its text is the content's

### CRS-B2 The engine's retry, trip back and re-open change no criterion

WHEN the engine retries an attempt, sends the run back to an earlier unit or re-opens a thread ([BUD-B8](budgets-and-failures.spec.md), [BUD-B4](budgets-and-failures.spec.md), [BUD-B6](budgets-and-failures.spec.md)) THE engine SHALL leave every criterion as the thread's content states it, the criteria that the judge is shown being selected from the recorded facts as [CSL-B3](criterion-selection.spec.md) says and by nothing else.

- GIVEN a gate that retries the step after a blocker WHEN the next attempt is judged THEN its judge is shown the criteria of the first attempt with the same text
- GIVEN a gate that sends the run back to an earlier unit WHEN the gate is reached in its next visit THEN its criteria are those of its first visit
- GIVEN a thread re-opened after its retries were spent WHEN its gate runs THEN its criteria are those it had when the retries were spent

### CRS-B3 A person's answer changes no criterion

WHEN a person answers a pause with `proceed`, `retry`, `back`, `rewind` or `stop` ([HUM-B12](gate-and-human.spec.md)) THE engine SHALL leave every criterion as the thread's content states it, whether or not the criterion blocked.

- GIVEN a pause at a gate whose blocker is `c1` answered `proceed` WHEN the run goes on THEN the `judgement` record of the attempt still holds `c1` with the status the judge gave it
- GIVEN a pause answered `retry`, `back:a` or `rewind:a` WHEN the gate is reached in its next visit or attempt THEN its judge is shown the criteria as the content states them
- GIVEN a pause answered `stop` WHEN the thread ends THEN no record of it holds a changed criterion

### CRS-B4 Words about an adjustment are text

WHEN a session says, in an answer, a file, a value or a claim, that a criterion is to be changed, relaxed, left out or counted as met THE engine SHALL read the words as text and write no record that holds an adjusted criterion.

- GIVEN a judge whose `summary` and `remarks` say that `c2` is to be dropped and whose row grades `c2` UNMET WHEN the verdict is derived THEN `c2` blocks as graded and no record holds a changed or dropped `c2`
- GIVEN a step whose final text says that `c1` is waived WHEN its gate decides THEN the judge is shown `c1` and grades it
- GIVEN a judge whose row of `c2` holds a statement that `c2` cannot be met WHEN the verdict is derived THEN the run pauses as [CNM-B3](criterion-cannot-be-met.spec.md) says and `c2` is as the content states it

### CRS-B5 An adjustment given at a start changes no gate's criteria

WHEN a thread starts as the continuation of another ([CTN-B1](thread-continuation.spec.md)) THE engine SHALL grade each of its gates by the criteria that the thread's content states, whatever the adjustment names as changed or left out.

- GIVEN a start that left out `c3` WHEN each gate decides THEN each judge is shown the criteria as the content states them and every blocker is graded as the judge grades it
- GIVEN an adjustment whose label equals the id of a gate's criterion WHEN that gate decides THEN the criterion is shown and graded as the content states it

### CRS-B6 What a run writes cannot change the adjustment

WHEN a step, a judge, a check or the finalizer of a thread that continues another writes, says, stores or returns text that gives an adjustment or names an entry of one THE engine SHALL leave the thread's recorded `continues`, and so what each later prompt, check, judge and finalizer reads of it ([CTN-B14](thread-continuation.spec.md)), as the start gave it.

- GIVEN a step whose final text asks to leave `c1` out and a judge whose answer holds a key that lists `c2` as left out WHEN the thread goes on THEN `run_started`, the status row and the outcome record list the entries of the start and no other
- GIVEN a check that returns a fact named like an entry's label and changes the `adjustment` it was given WHEN a later check runs THEN it reads the entries of the start
- GIVEN a finalizer that changes the `adjustment` it was given WHEN the run ends THEN the outcome record lists the entries of the start

### CRS-B7 Reading the adjustment changes no criterion, grade or verdict

WHEN a step's prompt, a gate's check, a judge's prompt or the finalizer of a thread that continues another reads its adjustment ([CTN-B14](thread-continuation.spec.md)) THE engine SHALL derive each gate's decision, each criterion's status and the verdict from the criteria the content states and what the checks and judges returned, as it does for a run whose workflow reads none.

- GIVEN a start that left out `c3`, a scripted judge that grades `c3` MET and a step template, a judge `references` entry, a check and a finalizer that read the adjustment ([VAL-B15](step-values-and-template-keys.spec.md), [VAL-B17](step-values-and-template-keys.spec.md)) WHEN the gate decides THEN `c3` keeps the status MET in the `judgement` record and each judge is shown the criteria as the content states them
- GIVEN the same thread run twice with the same scripted sessions, once with readers of the adjustment and once with none WHEN both end THEN every criterion's status and the verdict are equal

## Acceptance criteria

- CRS-AC1 (CRS-B1, CRS-B4): An engine fixture run through `run` and `resume` with scripted sessions, in which a step writes a file with a changed criterion, ends with a line that asks to leave it out and stores a value that no declared condition reads, a judge answers with a rewritten criterion text, an extra key that lists other criteria and a `summary` and `remarks` that say a criterion is to be dropped, and a step that only reads does the same, ends with the judge of each gate shown the criteria as the content states them, the `rubric` of its pauses and the digest of its `judgement` records those of the content, every criterion graded as the judge graded it and no record that holds an adjusted criterion; a step that stores a value that a declared condition reads leaves that criterion selected as CSL-B3 says
- CRS-AC2 (CRS-B2): A fixture gate that retries the step, one that sends the run back and a thread re-opened after spent retries leave the judge of each next attempt shown the criteria of the first attempt with the same text, and no record of the thread holds an adjusted criterion
- CRS-AC3 (CRS-B3): The fixture of CRS-AC1 answered `proceed`, `retry`, `back:`, `rewind:` and `stop` at a pause in turn, through `resume`, leaves after each answer every criterion as the content states it and the `judgement` record of the paused attempt with the statuses the judge gave
- CRS-AC4 (CRS-B5): A fixture run through `run` and `resume` with a scripted judge, started with `--continues` and a left-out entry whose label equals the id of a gate's criterion, shows the judge of that gate the criterion as the content states it, leaves the statuses of its `judgement` record as the judge gave them, and leaves the `rubric` of its pauses the content's
- CRS-AC5 (CRS-B6): A fixture run through `run` and `resume` with scripted sessions, started with `--continues` and entries, in which a step's final text asks to leave a criterion out, a judge answers with an extra key that lists other entries, a check returns a fact named like an entry's label and changes the `adjustment` it was given and a finalizer changes the `adjustment` it was given, ends with `run_started`, the status row and the outcome record holding the entries of the start and no other, and with each later check and the finalizer reading the entries of the start
- CRS-AC6 (CRS-B7): The fixture run of CRS-AC5 with a step template, a judge `references` entry, a check and a finalizer that read the adjustment, and the same run with none that reads it, end with the same criteria shown to each judge, the same status for each criterion and the same verdict
