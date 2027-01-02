# Outside source seconds

## Purpose

A source that a repository declares for a command ([OCR-B1](outside-command-results.spec.md)) is given seconds of the check's limit for each call, and the command may have to run on the machine after it. This spec owns the seconds a source is given, the usual time of a source that they follow, the room that the check's limit must leave for them and for the run on the machine that may follow, and what the check's record, `logs` and the check preview say of a call that is left out for lack of room or that ends at its bound. Whether a call is left to a source, what the source is handed and answers, the tie of an answer to the tree and the closed words of a call are in `outside-command-results.spec.md`. Operators and the people who read what a check ran depend on it.

## Depends on

- `outside-command-results.spec.md`: the calls left to a source (OCR-B3, OCR-B4, OCR-B5), a call left `not asked` (OCR-B6, OCR-B16), a used answer stored (OCR-B12), a source that ends at its bound (OCR-B13), the variables a source is handed (OCR-B8), the fields of a call's run, row and entry (OCR-B17)
- `command-limit-from-recorded-durations.spec.md`: the seconds a recorded duration shows a command needs (CLRD-B1) and the runs of the same command (CLRD-B2)
- `check-contract-and-command-runs.spec.md`: the seconds left of the check's limit (CHK-B10), a command's minimum start (CHK-B12), the reuse of a stored run (CHK-B13) and the check preview (CHK-B17)
- `command-run-reuse.spec.md`: the entry of a command in the `check` record (CRR-B6)
- `command-turns.spec.md`: a command whose wait for the machine's turn was spent (TRN-B7)
- `local-observability-store.spec.md`: the `logs` verb and its kind `check` (LOS-B14)
- `outside-source-origin.spec.md`: the run's base layout and its counted seconds (OSO-B9)

## Does not own

- Whether a call is left to a source, what a source is handed and answers, the tie of an answer to the tree, the closed words and the fields that name a source: `outside-command-results.spec.md`
- How a command's recorded duration is read and the seconds it needs: `command-limit-from-recorded-durations.spec.md`
- The check's limit, a command's minimum start, and the preview command with its ticket and its call limit: `check-contract-and-command-runs.spec.md`
- What `logs` prints for each kind and the layout of a run's folder: `local-observability-store.spec.md`
- The run-log records that frame a call to a source, the first of which holds the seconds of its bound: `outside-result-reading.spec.md`

## Behaviours

### OSS-B1 A source's usual time is read from its own used answers and from its calls that ended at its bound

WHEN the engine reads the usual time of a source for a command THE engine SHALL take 1.25 times the longest of the `seconds` reported by the answers of that source and the seconds given (OCR-B7) to its calls that ended at their bound (OSS-B3), for the same argument list in the same folder, that any thread of the workflow stored (OCR-B12, OSS-B5, CLRD-B2), and none when none of them is above 0.

- GIVEN answers of a source for one command that reported 400 s, 900 s and 650 s, two of them stored by one thread and one by another thread of the workflow, and a call of it that ended at its bound after it was given 1,000 s WHEN its usual time is read THEN it is 1,250 s, and it is 1,125 s when that call was given 800 s
- GIVEN a source whose only stored call ended at its bound after it was given 240 s WHEN its usual time is read THEN it is 300 s, and none is known for a source whose only stored answer reported 0 s, whose stored calls were left `not asked` or ended at once with a code other than 0, or that has none
- GIVEN those answers and that call WHEN the usual time is read for the same source and another argument list or another folder, or for another source and the same command THEN none is known

### OCR-B7 The seconds a source is given are its usual time, at most its declared bound, in whole seconds

WHEN a call that OCR-B3 and OCR-B4 leave to a source is asked (OCR-B5) THE engine SHALL give the source as its bound the smaller of the declaration's `bound_s` and its usual time (OSS-B1), `bound_s` when none is known, rounded up to a whole second, ending the source with its process tree at the bound.

- GIVEN `bound_s` 3,000, a usual time of 1,125 s and room for it (OSS-B2) WHEN the source starts THEN it is given 1,125 s and is ended at 1,125 s, and for a usual time of 90.25 s, or of 0.4 s, it is given 91 s, or 1 s, and is told the same number (OCR-B8)
- GIVEN `bound_s` 600, room for it and a usual time of 1,125 s, or no usual time known, WHEN the source starts THEN it is given 600 s, and with a `bound_s` of 15.5 and none known it is given 16 s
- GIVEN a check limit of 90 s, `bound_s` 15, no usual time known and a source that never answers WHEN the check asks for the command THEN the source is ended at 15 s, the command then runs on the machine, the check returns inside its limit and the limit has not moved

### OSS-B2 A call the check's limit leaves no room for is not asked

WHEN the seconds left of the check's limit (CHK-B10) less the larger of the command's minimum start (CHK-B12) and the seconds its recorded duration shows it needs (CLRD-B1) are below the bound that OCR-B7 gives the source, before the base layout is made or once its seconds are counted (OSO-B9), THE engine SHALL leave the call `not asked` (OCR-B16), naming `outside_reason` `no room` in its run, stored row and entry (OCR-B17), and start no source.

- GIVEN a usual time of 300 s, `bound_s` 600 and 1,000 s left WHEN the command is asked for with a recorded duration of 120 s, which shows a need of 150 s, and with one of 400 s, which shows a need of 500 s, THEN the source is given 300 s in both calls
- GIVEN `bound_s` 600 and 1,000 s left WHEN the command is asked for with a usual time of 300 s and a recorded duration of 640 s, which shows a need of 800 s, or with no usual time known and a recorded duration of 400 s, THEN no source starts, the command runs on the machine and its run, stored row and entry hold `outside_result` `not asked` and `outside_reason` `no room`, and with no usual time known and a recorded duration of 300 s the source is given 600 s
- GIVEN a usual time of 90.25 s and 90.5 s left after the command's need WHEN the command is asked for THEN the bound is 91 s (OCR-B7), no source starts and the call is left `not asked` with `no room`, and with 95 s left after the need the source is given 91 s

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

### OSS-B5 A call that ended at its bound leaves its row whether or not the command then starts

WHEN a call to a source ends at its bound (OCR-B13) THE engine SHALL append a row of the call's run, holding `bound_s`, `usual_s` and `used_s` (OSS-B3), to the thread's `command_runs.jsonl`, also when the command then does not start on the machine.

- GIVEN a source that does not answer and a command that then finishes on the machine WHEN the call returns THEN `command_runs.jsonl` holds a row of the call with the three fields
- GIVEN a source that does not answer and a command that then does not start because its wait for the machine's turn was spent (TRN-B7) WHEN the call returns THEN `command_runs.jsonl` holds a row of the call with the three fields, and no later call for the same command is answered from it (CHK-B13)

### OSS-B6 The check preview names a call that the check's limit leaves no room for

WHEN a check asks the check preview (CHK-B17) for a command whose call the gate's check would leave `not asked` with `outside_reason` `no room` (OCR-B16, OSS-B2) THE preview SHALL print, apart from the findings, a line that holds the source's name, the command's declared prefix and folder and the words `not asked` and `no room`, and never the command's argument text.

- GIVEN outside results switched on, a source `remote` declared for `make check` with `bound_s` 4,000, no usual time known, a check limit of 1,500 s and no recorded duration of the command WHEN a check asks the preview for `cd sub && make check -j 2` with reuse THEN the preview prints a line that holds `remote`, `make check`, `sub`, `not asked` and `no room` and none that holds `-j 2`, and no source starts
- GIVEN the same fixture with a usual time of 2,000 s WHEN the preview is asked for the command THEN the line is printed too, and with `bound_s` 1,000 and no usual time known it is not printed
- GIVEN outside results switched off, a command with no source, or a command that a stored run answers WHEN the preview is asked for it THEN no such line is printed

### OSS-B7 The preview's line gives the limit that would let the call be asked

WHEN the check preview prints the line of OSS-B6 THE preview SHALL give in it the seconds that the check's limit has to leave at the call for the source to be asked, the bound that OCR-B7 would give the source plus the command's need (OSS-B2), rounded up to a whole second.

- GIVEN a bound of 4,000 s and a command whose recorded duration of 200.3 s shows a need of 250.375 s WHEN the preview prints the line THEN it gives 4,251 s
- GIVEN a bound of 4,000 s, no recorded duration and a minimum start of 30 s WHEN the preview prints the line THEN it gives 4,030 s
- GIVEN a usual time of 2,000 s, below the declared `bound_s`, no recorded duration and no minimum start WHEN the preview prints the line THEN it gives 2,000 s

## Acceptance criteria

- OSS-AC1 (OSS-B1): With stored rows of a stand-in source's answers for one command that reported 400 s, 900 s and 650 s, in two threads of one workflow, the source is started for that command with 1,125 s, with 1,250 s when a stored row of a call of it that ended at its bound after it was given 1,000 s is added, and with 1,125 s when that call was given 800 s; with the same rows it is started with its declared bound for another argument list, for another folder and for a source of another name, and with its declared bound when its only stored answer reported 0 s or its only stored calls were left `not asked`
- OSS-AC2 (OCR-B7): A stand-in source is started with its usual time when that is below its declared `bound_s`, with `bound_s` when the usual time is above it and when none is known, each rounded up to a whole second (91 s for a usual time of 90.25 s, 1 s for one of 0.4 s, 16 s for a `bound_s` of 15.5), and with the same seconds for a recorded duration of the command of 120 s and of 400 s while the limit leaves room for both
- OSS-AC3 (OSS-B2): With 1,000 s left of the check's limit, a stand-in source is not started, and the entry, the stored row and the run hold `not asked` and `outside_reason` `no room`, for a usual time of 300 s with a recorded duration of 640 s and for no usual time with `bound_s` 600 and a recorded duration of 400 s; the source is started when the seconds left less the command's need equal the seconds it would be given, and a call left out for lack of room before the run's base layout exists makes none; for a usual time of 90.25 s it is not started with 90.5 s left after the command's need, where the bound is 91 s, and is started with 95 s left
- OSS-AC4 (OSS-B3): The entry, the stored row and the run of a command whose stand-in source did not answer within its bound hold `outside_result` `unavailable`, `bound_s`, `usual_s` (null when none is known) and `used_s`, and those of a source that exits at once, that answers or that was left `not asked` hold none of the three
- OSS-AC5 (OSS-B4): `logs` with `--kind check` on a fixture thread whose stand-in source did not answer within its bound prints a line with the source's name, the seconds given, the usual time or that none is known and the seconds used, beside the output of the command that ran on the machine, and prints no such line for a thread whose calls were answered or left `not asked`
- OSS-AC6 (OSS-B1): After a stand-in source did not answer within the seconds it was given, the next call of the same source and command in the same workflow is given 1.25 times those seconds rounded up to a whole second, and at most the declared `bound_s` rounded up: with a stored answer of 80 s and a `bound_s` of 400, 125 s after a call given 100 s and 400 s after one given 387 s
- OSS-AC7 (OSS-B5): The thread's `command_runs.jsonl` holds a row of a call whose stand-in source did not answer within its bound, with `bound_s`, `usual_s` (null when none is known) and `used_s`, both when the command then finishes on the machine and when it does not start because its wait for the machine's turn was spent (TRN-B7), and the row of the command that did not start answers no later call for reuse
- OSS-AC8 (OSS-B6): With outside results on, a stand-in source declared with a `bound_s` above the check's limit and no usual time, and a command asked of the check preview with reuse, `tempergraph self-check` prints a line that holds the source's name, the command's prefix and folder, `not asked` and `no room` and none that holds the command's argument text, and no source starts; it prints such a line too for a usual time above the room, prints none when the limit holds the bound, when outside results are off, when the command has no source or when a stored run answers the call, and the gate's check of the same fixture records the call `not asked` with `outside_reason` `no room`
- OSS-AC9 (OSS-B7): The line of OSS-AC8 gives the seconds the check's limit has to leave at the call: 4,251 s for a bound of 4,000 s and a recorded duration of 200.3 s, 4,030 s for the same bound with no recorded duration and a minimum start of 30 s, and 2,000 s for a usual time of 2,000 s with neither
