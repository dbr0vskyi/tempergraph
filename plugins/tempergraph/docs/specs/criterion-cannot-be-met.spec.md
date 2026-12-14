# A criterion that cannot be met as written

## Purpose

A judge that was shown a criterion can say that it cannot be met as written and give the fact that prevents it. The engine keeps the statement, pauses the run for it once with the criterion, the fact and a question for a person, and changes nothing else: the criterion is graded as the judge graded it, is never passed because of the statement, and nothing is retried or sent back for it. The statement is a flag for the person who reads the run. Whether the fact holds, and whether the task is adjusted, is decided outside the run ([ADR `a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it`](../adr/a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it.adr.md)). The gap flag is another mark and decides no verdict ([JDG-B26](judge-and-verdict.spec.md)); this one decides the pause.

## Depends on

- `budgets-and-failures.spec.md`: the retry budget and the loop counts (BUD-B8)
- `gate-and-human.spec.md`: the decisions of a pause (HUM-B12); the blockers of a pause and their bound (HUM-B22)
- `judge-and-verdict.spec.md`: the verdict from the re-read alone (JDG-B19); the gap flag and the statement it keeps (JDG-B26, JDG-B27)
- `run-detail-document.spec.md`: the pause block (RDD-B13, RDD-B22)
- `security.spec.md`: scrubbing a kept text (SEC-B8)
- `stop-document.spec.md`: text is scrubbed and clipped (STD-B20)
- `stop-document-bound.spec.md`: what is left out is counted (STD-B21)

## Does not own

- The gap flag, the statement it keeps and the verdict that the grades give: `judge-and-verdict.spec.md`
- That no part of a run changes a criterion, and what a person's answer does to one: `criteria-stay-as-stated.spec.md`
- The pause of a block that repeats over visits: `repeated-block-pause.spec.md`
- The rest of the stop document: `stop-document.spec.md`
- The rest of the run detail document: `run-detail-document.spec.md`

## Behaviours

### CNM-B1 The answer format offers the statement

WHEN a judge prompt is rendered THE engine SHALL tell the judge in its answer format that a criterion's row may carry `cannot_be_met`, the fact that prevents the criterion from being met as written when no output of the step could meet it as it is stated, that the row is graded as it would be without it, and that the statement pauses the run and changes no criterion.

- GIVEN any judged gate WHEN its prompt is rendered THEN the answer format carries those instructions and every row of its template holds `cannot_be_met` empty
- GIVEN the prompt of a re-read of a judgement WHEN it is rendered THEN it carries the same instructions

### CNM-B2 The record keeps the statements

WHEN a judgement holds a non-empty text in the `cannot_be_met` of a criterion's row THE engine SHALL write in its `judgement` record `cannot_be_met`, an object from the id of each such criterion (its number when it has none) to the text as one line passed through the scrubber ([SEC-B8](security.spec.md)) and cut to 300 characters, and write no `cannot_be_met` for any other judgement.

- GIVEN a judgement whose row of `c1` holds the text "the file the criterion names is not in the repository" WHEN its record is written THEN `cannot_be_met` holds `c1` with that text
- GIVEN a text of two lines that holds a token matching an API key pattern WHEN the record is written THEN the entry is one line of at most 300 characters and holds no part of the token
- GIVEN judgements whose rows hold no `cannot_be_met`, an empty one or one that is not text WHEN their records are written THEN none holds a `cannot_be_met`

### CNM-B3 A statement pauses the run

WHEN the judgement that a verdict comes from ([JDG-B19](judge-and-verdict.spec.md)) holds a statement for a criterion THE engine SHALL derive ESCALATE with the reason `cannot_be_met`, whatever the grades, and leave the retry budget and the loop counts unchanged ([BUD-B8](budgets-and-failures.spec.md)).

- GIVEN a judgement that grades `c1` UNMET with a `fix` and holds a statement for `c1` WHEN the verdict is derived THEN it is ESCALATE with the reason `cannot_be_met`, no retry is spent and the step is not retried
- GIVEN a judgement that grades every criterion MET with evidence and holds a statement for `c2` WHEN the verdict is derived THEN it is ESCALATE with the reason `cannot_be_met`
- GIVEN a judgement that grades `c3` UNVERIFIABLE and holds a statement for `c3` WHEN the verdict is derived THEN the reason is `cannot_be_met` and not `unresolved_gap`

### CNM-B4 The statement changes no grade

WHEN a judgement holds a statement for a criterion THE engine SHALL record that criterion's status in `statuses` and its place among the `blockers` as the judge's grade gives them, so that the statement passes no criterion and fails none.

- GIVEN a judge that grades `c1` UNMET and holds a statement for `c1` WHEN the record is written THEN `statuses` holds `c1` UNMET and `blockers` holds `c1`
- GIVEN a judge that grades `c2` MET with evidence and holds a statement for `c2` WHEN the record is written THEN `statuses` holds `c2` MET and `blockers` does not hold it
- GIVEN a judge that sets `gap` and holds a statement for `c1` WHEN the record is written THEN it holds `gap` true, the `gap_statement` that JDG-B27 gives and the `cannot_be_met` of CNM-B2

### CNM-B5 The pause shows the criterion, the fact and the question

WHEN a gate pauses with the reason `cannot_be_met` THE gate SHALL give the payload `cannot_be_met`, one entry for each statement of the judgement with its `criterion` and `fact`, and the `question` "the judge says a criterion cannot be met as written: check the fact, and if it holds, adjust the task outside this run".

- GIVEN a statement for `c1` WHEN the gate pauses THEN the payload holds one entry for `c1` with its fact, that `question`, the `blockers` that HUM-B22 gives and the decisions of HUM-B12
- GIVEN statements for `c3` and `c1` WHEN the gate pauses THEN the entries are in the order of the gate's criteria
- GIVEN a pause with the reason `unresolved_gap` WHEN its payload is built THEN it holds no `cannot_be_met` and no such `question`

### CNM-B6 The stop document gives the criterion, the fact and the question

WHEN `why` names a thread paused with the reason `cannot_be_met` THE engine CLI SHALL give in `pause`, in the text form and in the JSON form, the `question` and `cannot_be_met`, each entry with its `criterion` and `fact`, scrubbed and clipped as [STD-B20](stop-document.spec.md) says and counted as [STD-B21](stop-document-bound.spec.md) says when not all are shown.

- GIVEN a thread a real run paused with the reason `cannot_be_met` for `c1` WHEN `why <thread> --json` runs THEN `pause.cannot_be_met` holds `c1` with its fact and `pause.question` is the sentence of CNM-B5
- GIVEN that thread WHEN `why <thread>` runs THEN the text names `c1` and its fact and holds no fact that the JSON form lacks
- GIVEN a thread paused at an approval WHEN `why <thread> --json` runs THEN `pause` has neither a `cannot_be_met` nor a `question` key

### CNM-B7 The detail document gives the criterion, the fact and the question

WHEN the detail is built for a thread paused with the reason `cannot_be_met` THE engine SHALL give the `pause` block `cannot_be_met`, the entries of the payload, and in `lines` one line for each entry that holds its criterion and its fact, beside the `question` and the fields that [RDD-B13 and RDD-B22](run-detail-document.spec.md) give.

- GIVEN a thread a real run paused with the reason `cannot_be_met` for `c1` WHEN `status --detail <thread> --json` runs THEN `pause.cannot_be_met` holds `c1` with its fact, `pause.question` is the sentence of CNM-B5 and `pause.lines` holds a line that names `c1` and its fact
- GIVEN a thread paused at the approval of a step WHEN the detail is built THEN `pause` has no `cannot_be_met` key

## Acceptance criteria

- CNM-AC1 (CNM-B1): The prompt of every judged gate of a fixture, and of a re-read, tells the judge to put in a criterion's row `cannot_be_met`, the fact that prevents the criterion from being met as written, says that the row is graded as it would be without it and that the statement pauses the run and changes no criterion, and every row of its template holds `cannot_be_met` empty
- CNM-AC2 (CNM-B2): A fixture judge that answers with a text in the `cannot_be_met` of one criterion's row, with a two-line text that holds a token matching an API key pattern in another's, and with an empty text, a number and no field in the others leaves a `judgement` record whose `cannot_be_met` holds the first text, holds the second as one line of at most 300 characters with no part of the token, and holds no entry for the others; a judge that gives none leaves no `cannot_be_met`, and one whose judge was re-read leaves the statements of the re-read's judgement
- CNM-AC3 (CNM-B3): A fixture run through `run` with a scripted judge whose answer grades a blocker UNMET with a statement for it, one that grades every criterion MET with a statement, and one that grades a blocker UNVERIFIABLE with a statement each pause with kind `escalation` and the reason `cannot_be_met`, start no step retry and leave the retry count and the loop counts as they were, and a fixture whose first answer marks its only blocker `unread` and holds a statement and whose re-read holds none is derived from the re-read alone
- CNM-AC4 (CNM-B4): The `judgement` record of each fixture of CNM-AC3 holds the statuses and blockers that the same answer gives without its statement, and a fixture answer that sets `gap` beside a statement leaves a record with `gap` true, the `gap_statement` and the `cannot_be_met`
- CNM-AC5 (CNM-B5): The payload of the pause of a fixture run that ends with the reason `cannot_be_met` holds one `cannot_be_met` entry with the criterion and the fact for each statement, in the order of the gate's criteria, the `question` of CNM-B5 and the gate's `blockers`, and the payload of a pause with the reason `unresolved_gap` holds neither key
- CNM-AC6 (CNM-B6): `why <thread>` of a thread a real run paused with the reason `cannot_be_met` gives in `pause.question` and `pause.cannot_be_met`, in the text form and with `--json`, the facts of its payload with a canary token planted in the fact in no output, and `why` of a thread paused at an approval gives neither
- CNM-AC7 (CNM-B7): `status --detail <thread> --json` of the thread of CNM-AC6 holds in `pause` the `question`, the `cannot_be_met` entries and a line in `lines` for each entry that names its criterion and fact, and the `pause` block of a thread paused at an approval holds no `cannot_be_met`
