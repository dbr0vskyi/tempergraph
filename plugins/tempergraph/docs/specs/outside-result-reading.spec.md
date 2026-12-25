# Outside result reading

## Purpose

What a reader can learn of a call to an outside source: that a thread waits for one while the call is open, and what came of a call in its closed word. This spec owns the two run-log records that frame a call, the `outside_wait` field of the status row and the words that `why` gives for the commands of a check. When a source is asked, what it answers and the words themselves are [OCR](outside-command-results.spec.md).

## Depends on

- `durability-and-resume.spec.md`: the status row (DUR-B11)
- `outside-command-results.spec.md`: when a source is asked (OCR-B5); the words of what came of a source (OCR-B16); the `check` entry (OCR-B17)
- `run-events.spec.md`: the common record envelope (EVT-B8)
- `stop-document.spec.md`: the check of the newest attempt (STD-B14, STD-B23); its commands (STD-B28)

## Does not own

- Which calls ask a source, how an answer is tied to the tree and the closed words: `outside-command-results.spec.md`
- The envelope that every run-log record carries: `run-events.spec.md`
- The line of `status` that names the wait: `status-lines.spec.md`

## Behaviours

### ORD-B1 A call to an outside source is announced

WHEN the engine is about to start an outside source for a command ([OCR-B5](outside-command-results.spec.md)) THE engine SHALL write to the run log, before the source starts, an `outside_wait` record ([EVT-B8](run-events.spec.md)) with `state` `asked`, the source's name as `source`, the command's declared `prefix` and the seconds of the call's bound as `bound_s`.

- GIVEN a source `elsewhere` declared for `make test` WHEN a check asks it for `make test` THEN the run log holds an `outside_wait` record with `state` `asked`, `source` `elsewhere`, `prefix` `make test` and `bound_s`, written before the source starts
- GIVEN a command that has no source, or a call left `not asked` WHEN the check asks for the command THEN no `outside_wait` record is written

### ORD-B2 A call that ends is closed with its word

WHEN a call to an outside source ends, whether or not its answer is used, THE engine SHALL write an `outside_wait` record with `state` `ended`, `waiting_seq` (the `seq` of the call's `asked` record) and `outside_result`, the word of [OCR-B16](outside-command-results.spec.md) for the call.

- GIVEN an answer that is used WHEN the call ends THEN the `ended` record holds `outside_result` `answered`
- GIVEN an answer that names a commit whose tree differs from the workspace's WHEN the call ends THEN the `ended` record holds `tree differs`
- GIVEN a source ended at its bound WHEN the call ends THEN the `ended` record holds `unavailable`

### ORD-B3 The status row says that a thread waits for an outside result

WHEN `status` or `wait` prints the row of a thread ([DUR-B11](durability-and-resume.spec.md)) whose run is alive and whose run log holds an `asked` record that no `ended` record names, and that no `run_started` record follows, THE engine SHALL add `outside_wait` to the row, holding the record's `source`, `prefix` and `since`, the `ts` of the record.

- GIVEN a thread whose check has asked a source that has not answered WHEN `status --json` runs THEN its row holds `outside_wait` with `source`, `prefix` and `since`
- GIVEN a thread whose last call has ended WHEN `status --json` runs THEN its row holds no `outside_wait`
- GIVEN a thread whose runner was lost during a call and that was then resumed WHEN `status --json` runs THEN its row holds no `outside_wait`

### ORD-B4 The stop document gives what came of each call

WHEN the check that [STD-B14](stop-document.spec.md) or STD-B23 gives asked an outside source for one or more of its commands THE stop document SHALL give in `attempt.check.outside` one entry for each, holding the command's `prefix`, the source's name as `source` and `outside_result` ([OCR-B16](outside-command-results.spec.md)), and in the text form one line for each entry.

- GIVEN a check that asked a source for `make test` and whose answer named a commit whose tree differs WHEN `why <thread>` runs THEN `attempt.check.outside` holds `make test`, the source's name and `tree differs`, and the text has a line with the three
- GIVEN a check that asked no source WHEN `why <thread>` runs THEN `attempt.check` has no `outside` key and the text has no such line

## Acceptance criteria

- ORD-AC1 (ORD-B1, ORD-B2): A fixture check that asks a stand-in source writes the `asked` record before the source starts and the `ended` record after the call, whose `outside_result` is the word that the `check` entry of the same call ([OCR-B17](outside-command-results.spec.md)) holds, for an answer that is used, one that names a commit whose tree differs and one ended at its bound; a command with no source and a call left `not asked` write neither
- ORD-AC2 (ORD-B3): `status --json` on a fixture thread whose stand-in source has not answered holds `outside_wait` with the source, the prefix and the instant of the `asked` record, and on a fixture thread whose call ended, and on one resumed after its runner was lost during a call, holds none
- ORD-AC3 (ORD-B4): `why` on a fixture thread whose check asked a stand-in source for one command whose answer was not used gives `attempt.check.outside` with the command's prefix, the source's name and that closed word, in both forms, and a fixture thread whose check asked no source gives no `outside` key and no line
