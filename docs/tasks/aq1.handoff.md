# Hand-off: aq1

## Problem

An `agy` 1.6.7 session that ends on the tool's quota error is read as `usage_limit` false and `error_kind` `unknown`, so the gate spends retries instead of pausing for the reset. The outcome specs hold only an assumed wording (`quota exceeded`) with a null reset. This step states the observed signs (the structured `AGY_ERROR` line and the result's wording), the reset counted from the end of the process, and the case-blind `error:` prefix, in a new spec split from the outcome spec because the outcome spec would pass 30,720 bytes.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/executor-antigravity-usage-limit.spec.md` (AGO-B18 moved here with its id and rewritten to the observed wording, fields and version 1.6.7; AGU-AC1, AGU-AC2, AGU-AC3, AGU-AC6) and `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` (AGO-B19 no longer lists `allowance_spent`; AGO-B10, AGO-B14 and AGO-B3 point to AGO-B18)
- G2: `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` (Purpose defines the structured error line; AGO-B1 lists it and the end instant as inputs; AGO-B23 and AGO-AC21 state the case-blind `error:` prefix; AGO-B11 points to AGO-B23) and AGO-B18 of the new spec, which reads the structured line
- G3: `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` (AGO-B5 excepts the structured error line and gains a scenario; AGO-AC3 gives the recorded structured line both times)
- G4: `plugins/tempergraph/docs/specs/executor-antigravity-usage-limit.spec.md` (AGU-B1; AGU-AC4, AGU-AC5)
- G5: `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` (AGO-B19, AGO-AC13, AGO-AC15) and AGU-AC6 of the new spec. `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-B35, EAG-AC21) already states the rule per row (a version, a date and recorded lines for an observed row), so it needs no edit; it stays unedited also because it is at 30,705 characters of the 30,720-byte limit

## Uncertainties closed

- U1: Assumed: a part-way quota end has the same result shape as an at-once end (status ERROR, finished reason `error`), and AGO-B18 reads neither the response nor the usage nor the exit code, so no second rule is written. No file holds an exit code of either kind: the task gives the at-once result and, for the part-way session, only a non-empty response and non-zero usage (`batch-queue/tasks/aq1-an-antigravity-session-that-ends-on-the-tools-quota-error-is-a-usage-limit-pause.md`, lines 9-11). The task's recorded `error_kind` `unknown` (line 5) is what the classifier gives a status ERROR result only when the exit code is not 1 or the finished reason is not `error` (`plugins/tempergraph/engine/src/tempergraph/executors/antigravity.py`, lines 513-515), and the result shown has the finished reason `error`, so the exit code of the at-once sessions was most likely not 1: that is why AGO-B18 names no exit code. If wrong: a part-way end whose result has another status or finished reason stays `unrecognised` and the gate spends retries as for any unrecognised session, and a shape rule is then written from a recorded part-way result
- U2: Assumed: both signs are required. `usage_limit` true and the class `allowance_spent` need the structured line's `status` `RESOURCE_EXHAUSTED` or `error_code` 429 and the text of the result beginning with the quota wording; with one sign, or with no structured line, the outcome keeps the class the text alone gives (AGO-B10, or AGO-B14 with another exit code), as criterion 4 says of another status or code. The code reads no structured line today (`antigravity.py`, lines 437-452 and 511-521), and a session with no session folder sends its error output to the null device (`plugins/tempergraph/engine/src/tempergraph/executors/launcher.py`, lines 129-131), so a missing structured line is a state that happens. If wrong: a session with one sign only keeps `unlisted_error` and the gate spends its retries, as it does now; a reading of either sign alone rewrites the WHEN clause of AGO-B18
- U4: Answered: no pause code changes. A session result with `usage_limit` true and a reset instant already escalates with `usage_limit`, spends no infra try and saves the instant on the attempt (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 881-883 and 908-909), and the pause payload carries `usage_limit_resets_at` and a resume command with no `--decision` (`plugins/tempergraph/engine/src/tempergraph/run/gate.py`, lines 379-382); the status row, the detail document and the short status line print it (`plugins/tempergraph/engine/src/tempergraph/durability/status.py`, lines 93 and 196-199; `plugins/tempergraph/engine/src/tempergraph/observe/detail.py`, lines 841-842; `plugins/tempergraph/engine/src/tempergraph/observe/status_lines.py`, lines 43-44). `plugins/tempergraph/engine/tests/test_usage_limit.py` (lines 196-209) proves it for `claude` and `plugins/tempergraph/engine/tests/test_antigravity_gate.py` (lines 210-219) proves the reason and the absence of a rerun for an `allowance_spent` result

## Changed documents

- `plugins/tempergraph/docs/specs/executor-antigravity-usage-limit.spec.md`: new (AGO-B18 moved from the outcome spec and rewritten; AGU-B1 new; AGU-AC1 to AGU-AC6)
- `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md`: edited (Purpose, Depends on, Does not own, AGO-B1, AGO-B3, AGO-B5, AGO-B10, AGO-B11, AGO-B14, AGO-B19, AGO-B18 moved out, AGO-B23 new, AGO-AC1, AGO-AC3, AGO-AC13, AGO-AC15, AGO-AC21 new)
- `plugins/tempergraph/docs/specs/README.md`: edited (one line for the new spec; the outcome spec's line names the structured error line)

## Decisions

- The triage note lists no owner decision (its `Owner decisions` section holds `None`), so no owner answer or default applies
- The rule for a spent usage allowance moves to its own spec, split by capability with AGO-B18 keeping its id (the way EAG-B6 and EAG-B14 moved into the outcome spec): the outcome spec held 25,612 characters and the new rules would have taken it past 30,720 bytes
- The reset is read from the first line of the text of the error result only, not from the structured line's `short_error` nor from the first error line, so three copies of the phrase never need a precedence
- The duration of the reset is whole hours, minutes and seconds with a part of zero possibly left out; an unreadable or absent duration, or no end instant, gives a null reset instant and leaves `usage_limit` true
- The instant a reset is counted from is the instant the process ended (task assumption A3); the outcome takes it as an input, none when not given

## Architectural behaviours

- EWB-B6: met. The need is stated as a general capability of the `antigravity` executor's outcome, in specs that name no workflow, and criterion 6's tests use engine fixtures

## Inferred behaviours

- AGO-B18 (`whatever the exit code and the response`): read in `plugins/tempergraph/engine/src/tempergraph/executors/antigravity.py` (lines 513-515), which gives `unrecognised` to an ERROR result of any exit code but 1, together with the task's recorded `error_kind` `unknown`; the criteria ask for the class whether the session ended at once or part-way, not for a rule on the exit code
- AGU-B1 (`a part of zero possibly left out`): no file shows how the tool writes a reset under an hour or on the hour; stated so that such a reset is read (see Open questions)
- AGO-B23 and the AGO-B11 pointer: the criterion asks that a first error line read for wordings be matched whatever the case of its `error:` prefix; the classifier reads a first error line for one wording (`antigravity.py`, lines 498-502) and the table's wordings carry the prefix (`plugins/tempergraph/engine/tests/fixtures/agy/README.md`, lines 69-71), so the rule is stated for every comparison of a first error line with a wording, and AGO-B11 accepts the prefix as a result
- The structured error line is the first line of the error output that begins with `AGY_ERROR:` and holds a JSON object, of which only `status` and `error_code` are read: the task shows it as the second line of the error output (task file, line 10); "the first such line" and "only two fields" are choices that keep the prose of `short_error` out of the reading (EXI-B7)

## Open questions

- Does `agy` write a reset under an hour or on the hour with the zero parts left out (`45m10s`) or in full (`0h45m10s`)? Options: a) a part of zero may be left out (AGU-B1 as written); b) all three parts are required, so a reset under an hour gives a null reset instant. Only a probe of `agy` (issue #87) shows it. Until answered: a

## Left to the plan

- U3 (Detail): the instant the process ended and the clock it comes from. The outcome function reads no clock (`plugins/tempergraph/engine/tests/test_antigravity_classify.py`, lines 440-456, makes `time.time` and `time.monotonic` fail inside it) and the launcher records only a monotonic `duration_s`, so the executor reads the wall clock once when the process has ended and passes it in; a call given no end instant gets a null reset (AGU-B1)
- The executor reads one line of `stderr.log` (`plugins/tempergraph/engine/src/tempergraph/executors/antigravity_executor.py`, lines 241-245) and the structured line is the second one: how far it reads for the first `AGY_ERROR:` line, and keeping the first line for AGO-B2, are the plan's
- The recorded exit code of the quota session is not in the task's lines; the fixture's `EXIT=` line and the table's `Exit` cell need the value the session record of the run that saw it holds (`exit_code`), and no value that was not read is to be written. The task's recorded `error_kind` `unknown` points to a code other than 1
- The fixtures: the at-once session from the task's lines with ids replaced (observed, version 1.6.7, the date of the run), a hand-written part-way variant, a variant with no readable reset, one with an unrelated `AGY_ERROR` and one with a first line of `Error:` in capital; the fixture file format holds one `STDERR first line:` line and the stand-in prints one (`plugins/tempergraph/engine/tests/fixtures/agy/standin_agy.py`, lines 24-69), so it gains a line for the structured error line
- The table and its tests: the `exit_quota` row and the `error_quota` shape become observed with the version 1.6.7, so the README's single version and date (`README.md`, lines 3-5) and the checks that hold one (version, date) for every observed row (`plugins/tempergraph/engine/tests/test_antigravity_shapes.py`, lines 601-626) allow rows of two versions; the counts and lists that name the assumed quota row and 14 observed fixtures change (`test_antigravity_shapes.py`, lines 48-54, 126, 262-293 and 319-328; `test_antigravity_classify.py`, lines 115, 121 and 370-384; `test_antigravity_stream.py`, lines 257-259; `test_antigravity_gate.py`, lines 210-219), and `allowance_spent` leaves `ASSUMED_CLASSES` and `SHAPE_ROWS` as an assumed row in `antigravity.py`. The table's comparison of a first error line with a wording leaves an opening `error: ` of any letter case out of both (AGO-B23, AGO-AC15)
- A structured error line that is not JSON, not an object, holds a `status` or `error_code` of another type (the text `"429"`, for instance) or is very long must raise nothing (AGO-B4 covers every input); whether the text `"429"` counts as the code 429 is the plan's, the spec says the code 429
- The observed stream holds a step of the type `error_message`, which the parser counts as an unknown step (`antigravity.py`, line 204); EAG-B28 already says an unknown step changes no mark, and whether the table's `step_types_observed` row names the type is the plan's
- Another account type may print another wording than `Individual quota reached.`; such a session is read as today (U2) until a probe shows it
- Criterion 3's test (AGU-AC5) adds to `test_antigravity_gate.py` the payload's `usage_limit_resets_at` and the resume command without `--decision`; it needs no code change (U4)
- The changelog note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/` (the next free id read at the run's base)
- Two sessions that end on the quota at once each carry their own reset, nothing is shared; the self-improvement loop reads `usage_limit_resets_at` of a session (`plugins/tempergraph/engine/src/tempergraph/improve/review.py`, line 975), so a reset now carried for `antigravity` reaches SIL-B25 and SIL-B26 with no change asked

## Reach

- `plugins/tempergraph/engine/src/tempergraph/executors/antigravity_executor.py` (lines 223-263): reads one line of `stderr.log`, calls `classify_outcome` and builds the result from the outcome's `usage_limit` and reset
- `plugins/tempergraph/engine/src/tempergraph/executors/launcher.py` (lines 60-75 and 129-137): `RawOutcome` holds only a monotonic `duration_s`; the error output goes to the null device when the session has no folder
- `plugins/tempergraph/engine/src/tempergraph/executors/session.py` (lines 87-103): `build_result` keeps `usage_limit` only for a session that is not ok and takes the reset from the caller
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 881-883 and 908-909) and `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 379-382): the pause path, read and unchanged
- `plugins/tempergraph/engine/src/tempergraph/improve/review.py` (line 975): reads `usage_limit_resets_at` of a session
- `plugins/tempergraph/engine/tests/fixtures/agy/standin_agy.py` (lines 24-69): the stand-in prints one `STDERR first line:` line

## Reading list

- `plugins/tempergraph/docs/specs/executor-antigravity-usage-limit.spec.md` (AGO-B18, AGU-B1, AGU-AC1 to AGU-AC6): the behaviours the plan implements
- `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` (Purpose, AGO-B1, AGO-B5, AGO-B11, AGO-B19, AGO-B23, AGO-AC3, AGO-AC13, AGO-AC15, AGO-AC21): the inputs, the carve-out, the prefix rule and the criteria that changed
- `plugins/tempergraph/engine/src/tempergraph/executors/antigravity.py` (lines 296-533): `classify_outcome`, `WORDING_QUOTA`, `ASSUMED_CLASSES`, `SHAPE_ROWS` and the status ERROR branch at lines 513-523
- `plugins/tempergraph/engine/src/tempergraph/executors/antigravity_executor.py` (lines 223-263): where the error output is read and the outcome and result are built
- `plugins/tempergraph/engine/src/tempergraph/executors/launcher.py` (lines 60-75 and 129-137): what the launcher records of a session and where the error output goes
- `plugins/tempergraph/engine/src/tempergraph/executors/session.py` (lines 87-103): how the outcome's `usage_limit` and reset reach the session result
- `plugins/tempergraph/engine/tests/fixtures/agy/README.md` (lines 1-12 and 62-83): the second table, the `exit_quota` row and the fixture file format to change
- `plugins/tempergraph/engine/tests/fixtures/agy/standin_agy.py` (lines 24-69): the stand-in that prints a fixture's lines
- `plugins/tempergraph/engine/tests/test_antigravity_classify.py` (lines 40-69, 109-129, 370-384 and 440-457): the fixture loader, the assertions on every observed fixture, the assumed quota test and the no-clock test
- `plugins/tempergraph/engine/tests/test_antigravity_shapes.py` (lines 48-54, 239-262, 467-520 and 601-679): the assumed keys, the matching of a first error line with a wording and the one (version, date) check
- `plugins/tempergraph/engine/tests/test_antigravity_gate.py` (lines 34-49 and 210-219): the session result built from an outcome and the pause test for a spent allowance
- `plugins/tempergraph/engine/tests/test_usage_limit.py` (lines 196-209): the pause test with the reset instant and the resume command, for `claude`
- `plugins/tempergraph/docs/specs/session-contract.spec.md` (SSN-B11), `plugins/tempergraph/docs/specs/budgets-and-failures.spec.md` (BUD-B17) and `plugins/tempergraph/docs/specs/gate-and-human.spec.md` (HUM-B14): the existing behaviours of which criterion 3 is a case
