# Outside source seconds

## Purpose

A source that a repository declares for a command ([OCR-B1](outside-command-results.spec.md)) is given seconds of the check's limit for each call, and the command may have to run on the machine after it. This spec owns the seconds a source is given, the usual time of a source that they follow, the room that the check's limit must leave for them and for the run on the machine that may follow, and what the check's record and `logs` say of a call that is left out for lack of room or that ends at its bound. Whether a call is left to a source, what the source is handed and answers, the tie of an answer to the tree and the closed words of a call are in `outside-command-results.spec.md`. Operators and the people who read what a check ran depend on it.

## Depends on

- `outside-command-results.spec.md`: the calls left to a source (OCR-B3, OCR-B4, OCR-B5), a call left `not asked` (OCR-B6, OCR-B16), a used answer stored (OCR-B12), a source that ends at its bound (OCR-B13), the fields of a call's run, row and entry (OCR-B17)
- `command-limit-from-recorded-durations.spec.md`: the seconds a recorded duration shows a command needs (CLRD-B1) and the runs of the same command (CLRD-B2)
- `check-contract-and-command-runs.spec.md`: the seconds left of the check's limit (CHK-B10) and a command's minimum start (CHK-B12)
- `command-run-reuse.spec.md`: the entry of a command in the `check` record (CRR-B6)
- `local-observability-store.spec.md`: the `logs` verb and its kind `check` (LOS-B14)
- `outside-source-origin.spec.md`: the run's base layout and its counted seconds (OSO-B9)

## Does not own

- Whether a call is left to a source, what a source is handed and answers, the tie of an answer to the tree, the closed words and the fields that name a source: `outside-command-results.spec.md`
- How a command's recorded duration is read and the seconds it needs: `command-limit-from-recorded-durations.spec.md`
- The check's limit and a command's minimum start: `check-contract-and-command-runs.spec.md`
- What `logs` prints for each kind and the layout of a run's folder: `local-observability-store.spec.md`
- The run-log records that frame a call to a source, the first of which holds the seconds of its bound: `outside-result-reading.spec.md`

## Behaviours

### OSS-B1 A source's usual time is read from its own used answers

WHEN the engine reads the usual time of a source for a command THE engine SHALL take 1.25 times the longest `seconds` reported by the answers of that source for the same argument list in the same folder that any thread of the workflow stored (OCR-B12, CLRD-B2), and none when no such answer reported seconds above 0.

- GIVEN answers of a source for one command that reported 400 s, 900 s and 650 s, two of them stored by one thread and one by another thread of the workflow WHEN its usual time is read THEN it is 1,125 s
- GIVEN those answers WHEN the usual time is read for the same source and another argument list or another folder, or for another source and the same command THEN none is known
- GIVEN a source whose only stored answer reported 0 s, or that has none, WHEN its usual time is read THEN none is known

### OCR-B7 The seconds a source is given are its usual time, at most its declared bound

WHEN a call that OCR-B3 and OCR-B4 leave to a source is asked (OCR-B5) THE engine SHALL give the source as its bound the smaller of the declaration's `bound_s` and its usual time (OSS-B1), `bound_s` when none is known, ending the source with its process tree at the bound.

- GIVEN `bound_s` 3,000, a usual time of 1,125 s and room for it (OSS-B2) WHEN the source starts THEN it is given 1,125 s and is ended at 1,125 s
- GIVEN `bound_s` 600, room for it and a usual time of 1,125 s, or no usual time known, WHEN the source starts THEN it is given 600 s
- GIVEN a check limit of 90 s, `bound_s` 15, no usual time known and a source that never answers WHEN the check asks for the command THEN the source is ended at 15 s, the command then runs on the machine, the check returns inside its limit and the limit has not moved

### OSS-B2 A call the check's limit leaves no room for is not asked

WHEN the seconds left of the check's limit (CHK-B10) less the larger of the command's minimum start (CHK-B12) and the seconds its recorded duration shows it needs (CLRD-B1) are below the bound that OCR-B7 gives the source, before the base layout is made or once its seconds are counted (OSO-B9), THE engine SHALL leave the call `not asked` (OCR-B16), naming `outside_reason` `no room` in its run, stored row and entry (OCR-B17), and start no source.

- GIVEN a usual time of 300 s, `bound_s` 600 and 1,000 s left WHEN the command is asked for with a recorded duration of 120 s, which shows a need of 150 s, and with one of 400 s, which shows a need of 500 s, THEN the source is given 300 s in both calls
- GIVEN the same usual time and 1,000 s left WHEN the command is asked for with a recorded duration of 640 s, which shows a need of 800 s, THEN no source starts, the command runs on the machine and its run, stored row and entry hold `outside_result` `not asked` and `outside_reason` `no room`
- GIVEN no usual time known, `bound_s` 600 and 1,000 s left WHEN the command is asked for with a recorded duration of 400 s THEN the same holds, and with a recorded duration of 300 s the source is given 600 s

### OSS-B3 A call that ends at its bound records the bound, the usual time and the seconds used

WHEN a call to a source ends at its bound ([OCR-B13](outside-command-results.spec.md)) THE engine SHALL give the call's run, its stored row and its `check` entry (OCR-B17, CRR-B6) `bound_s`, the seconds the source was given (OCR-B7), `usual_s`, its usual time (OSS-B1) or null when none is known, and `used_s`, the seconds from the start of the call to its end.

- GIVEN a usual time of 300 s and a source that does not answer WHEN it is ended at its bound THEN the entry holds `outside_result` `unavailable`, `bound_s` 300, `usual_s` 300 and a `used_s` of at least 300
- GIVEN no usual time known, `bound_s` 15 and a source that does not answer WHEN it is ended at its bound THEN the entry holds `bound_s` 15, `usual_s` null and a `used_s` of at least 15
- GIVEN a source that exits with a code other than 0 at once, or that answers, WHEN the call ends THEN the entry holds none of the three fields

### OSS-B4 The check's output shows a call that ended at its bound

WHEN `logs` is given `--kind check` for a thread whose check holds a call ended at its bound (OSS-B3) THE engine SHALL print for that call one line that gives the source's name, the seconds it was given, its usual time or that none is known, and the seconds it used (LOS-B14).

- GIVEN a check whose first command's call ended at its bound after 301 s, given 300 s, with a usual time of 300 s WHEN `logs` runs with `--kind check` and the check's unit and attempt THEN it prints a line with the source's name, 300, 300 and 301 beside the output of the command that ran on the machine
- GIVEN the same call with no usual time known WHEN `logs` prints it THEN the line says that none is known
- GIVEN a check whose calls were answered or were left `not asked` WHEN `logs` prints its output THEN no such line is printed

## Acceptance criteria

- OSS-AC1 (OSS-B1): With stored rows of a stand-in source's answers for one command that reported 400 s, 900 s and 650 s, in two threads of one workflow, the source is started for that command with 1,125 s; with the same rows it is started with its declared bound for another argument list, for another folder and for a source of another name, and with its declared bound when its only stored answer reported 0 s
- OSS-AC2 (OCR-B7): A stand-in source is started with its usual time when that is below its declared `bound_s`, with `bound_s` when the usual time is above it and when none is known, and with the same seconds for a recorded duration of the command of 120 s and of 400 s while the limit leaves room for both
- OSS-AC3 (OSS-B2): With 1,000 s left of the check's limit, a stand-in source is not started, and the entry, the stored row and the run hold `not asked` and `outside_reason` `no room`, for a usual time of 300 s with a recorded duration of 640 s and for no usual time with `bound_s` 600 and a recorded duration of 400 s; the source is started when the seconds left less the command's need equal the seconds it would be given, and a call left out for lack of room before the run's base layout exists makes none
- OSS-AC4 (OSS-B3): The entry, the stored row and the run of a command whose stand-in source did not answer within its bound hold `outside_result` `unavailable`, `bound_s`, `usual_s` (null when none is known) and `used_s`, and those of a source that exits at once, that answers or that was left `not asked` hold none of the three
- OSS-AC5 (OSS-B4): `logs` with `--kind check` on a fixture thread whose stand-in source did not answer within its bound prints a line with the source's name, the seconds given, the usual time or that none is known and the seconds used, beside the output of the command that ran on the machine, and prints no such line for a thread whose calls were answered or left `not asked`
