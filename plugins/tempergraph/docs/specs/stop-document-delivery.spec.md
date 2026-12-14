# Stop document delivery

## Purpose

Where the stop document ([STD-B1](stop-document.spec.md)) is printed besides `why` and `wait`: in the output of the commands that end at a pause, a stop or a spent budget, and in the list of what waits on a person. Whoever is told of a stop reads in the same place why it came, with the facts and the size bound that `why` gives, and needs no second command to learn them. The stop document is read from the thread as `why` reads it; the items of `attention` keep the fields that CLI-B6 gives them.

## Depends on

- `contracts.spec.md`: the exit codes 3, 4 and 5 (CON-B13)
- `durability-and-resume.spec.md`: an observer creates nothing (DUR-B4)
- `engine-cli.spec.md`: the outcome line, the resume command and the next reads of `run`, `resume` and `rerun` (CLI-B27); the items of `attention` (CLI-B6)
- `stop-document.spec.md`: the stop document and its two forms (STD-B1)
- `stop-document-bound.spec.md`: the bound of the text form (STD-B22)

## Does not own

- What a stop document holds and its two forms: `stop-document.spec.md`
- The size bound of its text form and what is left out to keep it: `stop-document-bound.spec.md`
- The stop documents that `wait` prints: `wait-verb.spec.md`
- The items of `attention`, their order and the loop summaries: `engine-cli.spec.md`

## Behaviours

### SDD-B1 A command that ends at a stop prints the stop document

WHEN `run`, `resume` or `rerun` ends with exit 3, 4 or 5 ([CON-B13](contracts.spec.md)) on a thread THE engine CLI SHALL print on standard error, after the outcome line and any resume command and before the `next` reads of [CLI-B27](engine-cli.spec.md), the text form of that thread's stop document as `why` prints it ([STD-B1](stop-document.spec.md)).

- GIVEN a run that pauses at an escalation WHEN `run` exits 3 THEN standard error holds the outcome line, the resume command, the text `why` prints for the thread and the `next` reads, in that order
- GIVEN a thread a person stopped at a gate WHEN `resume --decision stop` exits 4 THEN standard error holds a stop document with the state `stopped`, the exit code 4 and the exit reason `person`, and no `next` read
- GIVEN a run whose retry budget is spent WHEN it exits 5 THEN standard error holds a stop document that names the unit it stopped at

### SDD-B2 The JSON outcome holds the stop document

WHEN `run`, `resume` or `rerun` is given `--json` and ends with exit 3, 4 or 5 on a thread THE engine CLI SHALL give the outcome document the key `stop`, holding that thread's stop document as `why --json` prints it ([STD-B1](stop-document.spec.md)).

- GIVEN a run that pauses WHEN `run --json` exits 3 THEN the document holds `stop` with the keys and values `why --json` prints for the thread, beside `next`
- GIVEN a thread a person stopped WHEN `resume --json --decision stop` exits 4 THEN `stop` holds the exit code 4
- GIVEN a run that finishes WHEN `run --json` exits 0 THEN the document holds no `stop`

### SDD-B3 A stop document that cannot be built changes nothing else

WHEN building the stop document fails after `run`, `resume` or `rerun` ended with exit 3, 4 or 5 THE engine CLI SHALL print the outcome line, any resume command and the `next` reads without a stop document or a traceback, and exit with the code of the run's outcome.

- GIVEN a thread whose stop document cannot be built WHEN `run` ends with exit 3 THEN standard error holds the outcome line, the resume command and the `next` reads, holds no traceback, and the exit code is 3
- GIVEN the same thread WHEN `run --json` ends with exit 3 THEN the outcome document holds no `stop` and the exit code is 3

### SDD-B4 `attention` gives each paused thread its stop document

WHEN `attention` prints the items of a thread that is paused THE engine CLI SHALL print beneath the first of them, once for the thread, the text form of that thread's stop document as `why` prints it, within the bound of [STD-B22](stop-document-bound.spec.md) for each thread.

- GIVEN a thread paused at an escalation WHEN `attention` runs THEN its item and its command are followed by the text `why` prints for the thread, which takes at most 4,000 characters
- GIVEN a thread paused at two gates of a parallel block WHEN `attention` runs THEN it prints two items for the thread and its stop document once
- GIVEN twelve paused threads whose stop documents each take 3,500 characters WHEN `attention` runs THEN the output holds the twelve documents whole

### SDD-B5 `attention --json` gives each pause its stop document

WHEN `attention --json` lists an item that is the pause of a thread THE engine CLI SHALL give the item the key `stop`, holding that thread's stop document as `why --json` prints it ([STD-B1](stop-document.spec.md)).

- GIVEN a thread paused at an approval WHEN `attention --json` runs THEN its item holds `stop` with the keys and values `why --json` prints for the thread
- GIVEN a thread paused at two gates WHEN `attention --json` runs THEN each of its two items holds `stop`
- GIVEN a schedule item WHEN `attention --json` runs THEN the item holds no `stop`

## Acceptance criteria

- SDD-AC1 (SDD-B1): A thread a real run of a fixture workflow paused at a gate, one a person stopped with `resume --decision stop` and one whose retry budget a run spent each end their command with exit 3, 4 and 5, and the standard error of each holds the outcome line, any resume command and the text `why` prints for the thread, in that order, then the `next` reads that CLI-B27 names for the exit and none at exit 4
- SDD-AC2 (SDD-B2): `run --json`, `resume --json` and `rerun --json` ending with exit 3, 4 and 5 on fixture threads print an outcome document whose `stop` equals the `why --json` document of the thread and which holds every key it held before, and a run that finishes prints a document with no `stop`
- SDD-AC3 (SDD-B3): With the building of the stop document made to fail by a fixture fault, a run that pauses, one that a person stops and one that spends its budget print their outcome line and the reads they print for any exit, print no traceback and no `stop` in `--json`, and exit 3, 4 and 5
- SDD-AC4 (SDD-B4): `attention` over a fixture state root with threads paused at an escalation, at an approval and at two gates of a parallel block prints the stop document of each thread once, equal to what `why` prints for it and of at most 4,000 characters; a fixture of twelve documents of 3,500 characters prints all twelve whole; and with the hash and size of every file of the state root taken before and after, none changed ([DUR-B4](durability-and-resume.spec.md))
- SDD-AC5 (SDD-B5): `attention --json` over the same fixture state root gives every item of a paused thread a `stop` equal to the `why --json` document of that thread, and a fixture schedule item none
