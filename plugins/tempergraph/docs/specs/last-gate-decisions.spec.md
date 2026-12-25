# Last gate decisions

## Purpose

How a thread's gates decided lately, in one read: for each of the last decisions the unit and attempt, the verdict, the criteria that failed, the blockers and where the thread went. A gate decision is the verdict that a unit's gate reaches on one attempt, with the route target that follows it ([RDD-B9](run-detail-document.spec.md)). A person or an agent who operates a run reads it without opening the run log or the detail document, and reads the whole texts with `why --full`. This spec owns the options `--decisions` and `--last` of `why`; the stop document that `why` prints without them is [STD-B1](stop-document.spec.md).

## Depends on

- `check-contract-and-command-runs.spec.md`: the criteria a check failed (CHK-B26)
- `run-detail-document.spec.md`: an attempt's gate and route target (RDD-B9); the evidence kept for blockers (RDD-B10)
- `stop-document.spec.md`: the verb `why` (STD-B1); a blocker as one line (STD-B10)
- `stop-document-full.spec.md`: the full form that prints whole texts (SDF-B1)

## Does not own

- The stop document, its text form and its bound: `stop-document.spec.md`, `stop-document-bound.spec.md`
- The verdict and route target of the stopping unit's newest attempt: `stop-document-attempt-history.spec.md`
- The full form and the whole texts of blockers: `stop-document-full.spec.md`

## Behaviours

### LGD-B1 The last gate decisions of a thread

WHEN `why <selector> --decisions` is given THE engine CLI SHALL print the last five gate decisions of the thread, newest first, each with its unit, attempt, verdict, the ids of the criteria that failed ([CHK-B26](check-contract-and-command-runs.spec.md)), each blocker as one line ([STD-B10](stop-document.spec.md)) and where the thread went (the route target of its gate, [RDD-B9](run-detail-document.spec.md)), from the thread's run log, whatever the thread's state.

- GIVEN a thread whose gates retried unit `a`, sent unit `b` back to `a` and then paused at unit `c` WHEN `why <thread> --decisions` runs THEN it prints three decisions, the pause at `c` first, each with its unit, attempt, verdict and where the thread went
- GIVEN a decision whose check failed `c1` and whose judge left `c3` unmet and raised a blocker on `c3` WHEN it is printed THEN it lists `c1` and `c3` as failed and gives the blocker's line
- GIVEN a thread that has made no gate decision WHEN `why <thread> --decisions` runs THEN it says that no decision was made and exits 0

### LGD-B2 More decisions are asked for with a number

WHEN `--last <n>` is given with `--decisions` THE engine CLI SHALL print the last n decisions of the thread, newest first, in place of the last five.

- GIVEN a thread of seven decisions WHEN `why <thread> --decisions --last 7` runs THEN it prints seven decisions
- GIVEN the same thread WHEN `why <thread> --decisions --last 2` runs THEN it prints the two newest

### LGD-B3 The decisions not printed are counted

WHEN the text form of `why --decisions` prints fewer decisions than the thread holds THE engine CLI SHALL print after them one line that gives how many it left out and names `--last`.

- GIVEN a thread of seven decisions WHEN `why <thread> --decisions` runs THEN it prints five decisions and a line that says two are left out and names `--last`
- GIVEN the same thread WHEN `why <thread> --decisions --last 7` runs THEN it prints no left-out line

### LGD-B4 The whole text is named

WHEN the text form of `why --decisions` prints at least one decision THE engine CLI SHALL end its output with a line that names the command `tempergraph why <thread> --full`, which prints the whole texts of the blockers ([SDF-B1](stop-document-full.spec.md)).

- GIVEN a thread of one decision WHEN `why <thread> --decisions` runs THEN the last line names `tempergraph why <thread> --full`
- GIVEN a thread of seven decisions WHEN it runs without `--last` THEN the left-out line comes before the last line, which names that command
- GIVEN a thread that has made no decision WHEN it runs THEN no such command is named

### LGD-B5 The JSON document of the decisions

WHEN `--json` is given with `--decisions` THE engine CLI SHALL print one JSON document with `schema_version`, `thread_id`, `decisions` (one object for each printed decision, newest first, holding its facts under the names `unit`, `attempt`, `verdict`, `failed`, `blockers` and `went_to`) and `left_out` (the number of decisions not printed).

- GIVEN a thread of seven decisions WHEN `why <thread> --decisions --json` runs THEN `decisions` holds five objects, `left_out` is 2 and the first key is `schema_version`
- GIVEN a decision that raised no blocker WHEN it is printed THEN its `blockers` is an empty list

### LGD-B6 A blocker with no recorded text is its id

WHEN the text of a decision's blocker is not recorded ([RDD-B10](run-detail-document.spec.md)) THE engine CLI SHALL give the blocker by its id alone, never as an empty text.

- GIVEN a decision on an attempt before the last judged one, whose blocker on `c3` has no recorded text WHEN it is printed THEN it gives `c3` and no text for that blocker
- GIVEN a decision on the last judged attempt WHEN it is printed THEN its blocker's line holds its criterion and problem

### LGD-B7 Options that do not fit are refused

WHEN `--last` is given without `--decisions`, or `--decisions` is given with `--full`, or `--last` has a value that is not a whole number above 0, THE engine CLI SHALL exit 2 naming the option, before it reads.

- GIVEN `--last 3` and no `--decisions` WHEN `why <thread>` runs THEN it exits 2 naming `--last`
- GIVEN `--decisions` and `--full` WHEN `why <thread>` runs THEN it exits 2 naming both

### LGD-B8 A thread that does not exist is refused

WHEN `why --decisions` is given a thread id or alias of no thread, that is, a thread with no run log, THE engine CLI SHALL exit 2 as `why` does for it, and not say that no decision was made.

- GIVEN a workflow and a task id that no thread has WHEN `why <workflow>/<task id> --decisions` runs THEN it exits 2 and names the selector

## Acceptance criteria

- LGD-AC1 (LGD-B1, LGD-B6): `why --decisions` on a thread a real run of an engine fixture workflow ended with a retry, a send-back and a pause gives its decisions newest first with the unit, attempt, verdict, failed ids, blocker lines and the place each went to that `status <thread> --detail` gives, a blocker with no recorded text as its id alone, and a fixture thread with no decision says so and exits 0
- LGD-AC2 (LGD-B2, LGD-B3, LGD-B4): On a fixture thread of seven decisions the call prints five and a line naming `--last` that says two are left out, with `--last 7` seven and no such line, and every text output that holds a decision ends with the command `tempergraph why <thread> --full`
- LGD-AC3 (LGD-B5): The same fixture with `--json` prints one document whose first key is `schema_version` and whose `decisions` hold the facts of the text form under the stated names, with `left_out` equal to the number of decisions not printed
- LGD-AC4 (LGD-B7): `--last` with no `--decisions`, `--decisions` with `--full` and `--last` with 0 or a word each exit 2 naming the option and leave the state root's hash unchanged
- LGD-AC5 (LGD-B8): `why --decisions` on a name of no thread exits 2 naming it and prints no decision line, with the state root's hash unchanged
