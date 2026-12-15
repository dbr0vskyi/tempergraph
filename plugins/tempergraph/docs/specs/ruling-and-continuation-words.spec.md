# Ruling and continuation words

## Purpose

What the engine says to a person or an agent about a ruling and about continuing a thread, and what it records of the rulings a run held. A ruling ([RRN-B15](reruns-and-feedback.spec.md), [ADR `feedback-can-be-a-lasting-ruling`](../adr/feedback-can-be-a-lasting-ruling.adr.md)) may say how to read a criterion or settle a dispute between judges; it does not change what a run must deliver, and a criterion is left out or changed only by a new thread that continues the earlier one ([CTN-B1](thread-continuation.spec.md), [ADR `a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it`](../adr/a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it.adr.md)). One sentence, the ruling sentence of RCW-B1, says so in the same words in each place of RCW-B2 to RCW-B4. A thread that another can continue shows the continuation command of RCW-B6. A run that held rulings lists them, with no text, in its outcome record and counts them in its row, so that it is told from a run that held none.

## Depends on

- `cli-help.spec.md`: the command tree as one document holds the help of each option (CLI-B32)
- `reruns-and-feedback.spec.md`: a ruling, the unit it was given at and the units it applies to (RRN-B13, RRN-B15)
- `thread-continuation.spec.md`: a start that continues a thread and the states it refuses (CTN-B1, CTN-B3)
- `decision-reasons.spec.md`: the six words of `--reason` (CLI-B24)
- `stop-document.spec.md`: the stop document of a running thread and the decision commands it gives (STD-B2, STD-B9)
- `stop-document-bound.spec.md`: the 4,000-character bound of the text form (STD-B22)
- `run-detail-document.spec.md`: the `run` block of the detail document (RDD-B7)
- `run-outcome.spec.md`: the outcome record and its keys (OUT-B18)
- `central-run-stats.spec.md`: the `run` row and the stats row that holds its figures (CST-B9)
- `published-run-rows.spec.md`: what the aggregator refuses and what it reads as unmeasured (PRR-B7, PRR-B8)
- `contracts.spec.md`: a missing key is read as not recorded (CON-B1)
- `caller-provenance.spec.md`: the kind of a caller, and the read verbs that read no signal (PRV-B12, PRV-B13)

## Does not own

- That no answer of a person, a ruling included, changes a criterion: `criteria-stay-as-stated.spec.md`
- How a ruling is given, kept, shown to attempts and judges, revoked and bounded: `reruns-and-feedback.spec.md`
- How a start continues a thread and what it refuses: `thread-continuation.spec.md`
- Every other fact of the stop document: `stop-document.spec.md`
- Every other block of the detail document: `run-detail-document.spec.md`
- Every other key of the outcome record: `run-outcome.spec.md`
- Every other field of the `run` row and what a sink receives: `central-run-stats.spec.md`

## Behaviours

### RCW-B1 One sentence says what a ruling may do

WHEN a place of RCW-B2 to RCW-B4 says what a ruling may do THE engine SHALL say it in one sentence, the same in every such place: a ruling may say how to read a criterion or settle a dispute between judges and does not change what a run must deliver, and a criterion is left out or changed by starting a continued thread with `tempergraph run <workflow> <request> --continues <workflow>/<task id> --left-out <label>=<reason>` (`--changed` for a change).

- GIVEN the sentence WHEN it is read THEN it says that a ruling may say how to read a criterion or settle a dispute between judges, that it does not change what a run must deliver, and that `run --continues` with `--left-out` or `--changed` is how a criterion is left out or changed
- GIVEN two places of RCW-B2 to RCW-B4 WHEN their sentences are compared THEN they are the same words

### RCW-B2 The help of both ruling flags holds the sentence

WHEN `resume --help` or `rerun --help` is given THE engine CLI SHALL show the ruling sentence of RCW-B1 in the help of `--ruling`.

- GIVEN `resume --help` WHEN it runs THEN the help of `--ruling` holds the sentence
- GIVEN `rerun --help` WHEN it runs THEN the help of `--ruling` holds the same sentence
- GIVEN `help --json` WHEN it runs THEN the help of `--ruling` under `resume` and under `rerun` holds the sentence ([CLI-B32](cli-help.spec.md))

### RCW-B3 The stop document of a paused thread holds the sentence

WHEN the stop document is built for a paused thread THE stop document SHALL hold the ruling sentence of RCW-B1, as a line of the text form and as the key `ruling_words` of the JSON form.

- GIVEN a thread paused at an approval WHEN its stop document is printed as text and as JSON THEN the text holds the sentence and `ruling_words` holds the same words
- GIVEN a thread that is stopped, unfinished or finished WHEN its stop document is printed THEN neither form holds the sentence and the JSON has no `ruling_words`
- GIVEN a thread paused with 20 blockers of 1,000 characters each WHEN its stop document is built THEN the text form holds the sentence and the continuation command of RCW-B5 and takes at most 4,000 characters ([STD-B22](stop-document-bound.spec.md))

### RCW-B4 The two skill texts hold the sentence

WHEN the plugin ships its `operate` skill and the pause page of its `run` skill THE plugin SHALL carry the ruling sentence of RCW-B1, in the same words, in `skills/operate/SKILL.md` and in `skills/run/references/pauses.md`.

- GIVEN the text of `skills/operate/SKILL.md` WHEN it is read THEN it holds the sentence
- GIVEN the text of `skills/run/references/pauses.md` WHEN it is read THEN it holds the same sentence

### RCW-B5 A thread another can continue shows the command that continues it

WHEN the stop document is built for a thread that is `paused`, `stopped`, `unfinished` or `finished`, the states a start can continue ([CTN-B3](thread-continuation.spec.md)), THE stop document SHALL give the continuation command of RCW-B6, as a line of the text form and as the key `continue_with` of the JSON form, beside `resume` ([STD-B9](stop-document.spec.md)) and in no entry of it.

- GIVEN a thread that stopped at a spent retry budget WHEN its stop document is printed THEN `resume` holds the decision command of STD-B9, `continue_with` holds the continuation command and no entry of `resume` is that command
- GIVEN a finished thread WHEN its stop document is printed THEN `resume` is empty and `continue_with` holds the continuation command
- GIVEN a running thread WHEN `why <thread> --json` runs THEN the document holds no `continue_with` ([STD-B2](stop-document.spec.md))

### RCW-B6 The continuation command names the thread and leaves the rest as placeholders

WHEN the continuation command is given for a thread THE engine SHALL write it as the form of the ruling sentence of RCW-B1 with the thread's workflow after `run` and its `<workflow>/<task id>` after `--continues`, `<request>`, `<label>` and `<reason>` unfilled, and `--reason` with the six words of [CLI-B24](decision-reasons.spec.md) at its end.

- GIVEN a thread `w/a` WHEN its continuation command is given THEN it is `tempergraph run w <request> --continues w/a --left-out <label>=<reason> --reason <engine_defect|judge_error|environment|plan|request|other>`
- GIVEN a thread whose request and criteria hold words of their own WHEN its command is given THEN it holds none of those words
- GIVEN a person and an agent that each read the stop document of one thread WHEN they compare the commands THEN the commands are the same ([PRV-B12](caller-provenance.spec.md))

### RCW-B7 The detail document gives the same command

WHEN the detail document is built for a thread that is `paused`, `stopped`, `unfinished` or `finished` THE engine SHALL give `run` ([RDD-B7](run-detail-document.spec.md)) the key `continue_with`, holding the continuation command of RCW-B6.

- GIVEN a paused thread WHEN `status <thread> --detail` runs THEN `run.continue_with` equals the `continue_with` of its stop document
- GIVEN a finished thread WHEN `status <thread> --detail` runs THEN `run.continue_with` holds the continuation command
- GIVEN a running thread WHEN `status <thread> --detail` runs THEN `run` has no `continue_with`

### RCW-B8 The outcome record lists the rulings of the run

WHEN the outcome record of a thread that holds rulings is written THE engine SHALL add `rulings[]` to it, one entry for each ruling of the thread ([RRN-B15](reruns-and-feedback.spec.md)), revoked or not, holding its `id`, the unit it was given at in `given_at`, its `applies_to`, the instant it was given in `at` and the kind of its caller in `caller_kind`, never its text, and add no key for a thread that holds none.

- GIVEN a thread given a ruling by a person and another by an agent, whose gates all pass WHEN its record is written THEN `rulings[]` holds two entries, each with `id`, `given_at`, `applies_to`, `at` and no text, `caller_kind` being `person` in the first and `agent` in the second ([PRV-B13](caller-provenance.spec.md)), and the verdict is `met`
- GIVEN a thread whose first ruling was revoked WHEN its record is written THEN both rulings are listed
- GIVEN a thread that holds no ruling WHEN its record is written THEN it has no `rulings` key and its other keys are those of [OUT-B18](run-outcome.spec.md)

### RCW-B9 The run row counts the rulings

WHEN a segment of a thread that holds rulings ends THE engine SHALL add to the segment's `run` row ([CST-B9](central-run-stats.spec.md)) the number `rulings_given`, the count of the rulings the thread holds when the segment ends, revoked ones included, and add no such field for a thread that holds none.

- GIVEN a thread given two rulings in two resumes WHEN its last segment ends THEN its `run` row holds `rulings_given` 2 and its stats row holds the same
- GIVEN a thread that holds no ruling WHEN its segment ends THEN the row holds no `rulings_given`
- GIVEN a row that holds no `rulings_given` WHEN `stats` or the aggregator reads it THEN neither refuses it and no reader takes its number of rulings as 0 ([CON-B1](contracts.spec.md), [PRR-B7](published-run-rows.spec.md), [PRR-B8](published-run-rows.spec.md))

## Acceptance criteria

- RCW-AC1 (RCW-B1, RCW-B2, RCW-B3, RCW-B4): The help of `--ruling` of `resume` and of `rerun`, the text form and the JSON form of the stop document of a fixture paused thread, `skills/operate/SKILL.md` and `skills/run/references/pauses.md` hold one sentence, word for word the same in the six places, that says a ruling may say how to read a criterion or settle a dispute between judges, does not change what a run must deliver, and that a criterion is left out or changed by `run --continues` with `--left-out` or `--changed` in the form of RCW-B1, and the comparison fails when one word of one place differs
- RCW-AC2 (RCW-B3): The stop document of a fixture thread that is stopped, unfinished or finished holds neither the sentence nor `ruling_words`, and that of a fixture thread paused with 20 blockers of 1,000 characters each holds the sentence and the continuation command in a text form of at most 4,000 characters
- RCW-AC3 (RCW-B5, RCW-B6): The stop document of a fixture thread that is paused, stopped, unfinished and finished gives, in both forms, `continue_with` as the continuation command with the thread's workflow and `<workflow>/<task id>` filled in, `<request>`, `<label>` and `<reason>` unfilled and `--reason` with its six words; no entry of `resume` is that command, a person and an agent read the same command, and the document of a running fixture thread has no `continue_with`
- RCW-AC4 (RCW-B7): `status --detail` of the four fixture threads of RCW-AC3 gives `run.continue_with` equal to the `continue_with` of the stop document, and that of a running fixture thread has no such key
- RCW-AC5 (RCW-B8): A fixture run through `run` and `resume` with a scripted judge, given two rulings in two resumes and ending `met`, writes an outcome record whose `rulings[]` holds both with `id`, `given_at`, `applies_to`, `caller_kind` and `at`, no text and the verdict `met`; the same run with its first ruling revoked lists both; a `rerun` of it lists the two rulings it copied and a `rerun --drop-rulings` lists none; a fixture run given none and a fixture continuation of the run have no `rulings` key, and `outcome show` over a fixture ledger whose records hold no `rulings[]` reads each record without a refusal
- RCW-AC6 (RCW-B9): The last `run` row of the fixture run of RCW-AC5 holds `rulings_given` 2 and its stats row the same, a fixture run given none holds no such field in its row, and a fixture row with no `rulings_given` is read by `stats` and by the aggregator without a refusal and with its number of rulings not recorded and not 0
- RCW-AC7 (RCW-B8, RCW-B9): With a canary token in the text of each ruling of the fixture run of RCW-AC5, the outcome record, the `run` row and the stats row hold no part of it
