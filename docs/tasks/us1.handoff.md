# Hand-off: us1

## Problem

An outside source's seconds had three faults, each stated here for any source of any workflow. A call ended at its bound left no answered row, so the usual time never grew and the next call got the same seconds. With no usual time known a source is given its declared bound, and a check limit that cannot hold it left every call `not asked` (`no room`) with nothing said before the gate ran. The source was told the bound rounded down, so a bound under one second told it `0`. Discovery closes all three in `outside-source-seconds.spec.md`, which owns the seconds, and in the one line of `outside-command-results.spec.md` that says what the source is told.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/outside-source-seconds.spec.md` (OSS-B1 edited: the usual time also reads the seconds given to calls that ended at their bound; OSS-B5 new: such a call always leaves its row; OSS-AC1, OSS-AC6, OSS-AC7)
- G2: `plugins/tempergraph/docs/specs/outside-source-seconds.spec.md` (OSS-B6 new: the preview names the call; OSS-B7 new: the line gives the limit that would let it be asked; OSS-AC8, OSS-AC9)
- G3: `plugins/tempergraph/docs/specs/outside-source-seconds.spec.md` (OCR-B7 edited: the bound is rounded up to a whole second; OSS-B2 scenario and OSS-AC2, OSS-AC3 on the rounded number) and `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (OCR-B8 and OCR-AC4: the source is told the seconds of its bound)
- G4: `plugins/tempergraph/docs/specs/outside-source-seconds.spec.md` (OSS-B1: a cut call counts as the seconds it was given; OCR-B7 keeps the cap at `bound_s`)
- G5: `plugins/tempergraph/docs/specs/outside-source-seconds.spec.md` (OCR-B7: the seconds given are whole and at least 1) and `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (OCR-B8: the source is told that number)

## Uncertainties closed

- U1: Owner: a. A cut call counts as a reported time equal to the seconds it was given; the usual time is 1.25 times the longest of the answered and the cut seconds, and the seconds given stay capped at `bound_s` by OCR-B7 (OSS-B1).
- U2: Owner: a. The seconds given are rounded up to whole seconds, at least 1, and the source is told the same number (OCR-B7, OCR-B8). The room check of OSS-B2 reads the rounded number.
- U3: Answered: the preview prints its own lines apart from the findings, as LTG-B5 and CRR-B19 do (`plugins/tempergraph/engine/src/tempergraph/run/selfcheck.py`, lines 146-159). A source is asked exactly when the seconds left less the need reach the bound, `need` being the larger of the minimum start and 1.25 times the recorded duration (`plugins/tempergraph/engine/src/tempergraph/run/outside.py`, lines 59-68), so the limit that would let it be asked is the seconds to leave at the call, the bound plus the need. Written as OSS-B6 and OSS-B7.
- U4: Answered: the preview never asks a source (OCR-B4): `source` is set only when `not self.preview` (`plugins/tempergraph/engine/src/tempergraph/run/checks.py`, line 369). It reads the declaration in a preview (same file, lines 352-355), and `_bound` and `_no_room` are reached only through `ask` (`plugins/tempergraph/engine/src/tempergraph/run/outside.py`, lines 59-68 and 153-167), so the preview has to work the room out itself, by the rule `ask` uses. The rule is written in OSS-B6.

## Changed documents

- `plugins/tempergraph/docs/specs/outside-source-seconds.spec.md`: edited. OSS-B1, OCR-B7 and the scenarios of OSS-B2 changed; OSS-B5, OSS-B6 and OSS-B7 new; OSS-AC1 to OSS-AC3 edited and OSS-AC6 to OSS-AC9 new. Collateral: the Purpose names the preview, the `Depends on` rows gain OCR-B8, CHK-B13, CHK-B17 and TRN-B7 (the new behaviours link them), and one `Does not own` row names the preview command.
- `plugins/tempergraph/docs/specs/outside-command-results.spec.md`: edited. OCR-B8 (the sentence and its first scenario) and OCR-AC4 say the source is told the seconds of its bound, in place of the bound rounded down.

## Decisions

- G4: answered a
- U1: answered a
- G5: answered a
- U2: answered a
- The cut call counts as `bound_s`, the seconds given, not `used_s`: `used_s` is measured from before the base layout is made (`plugins/tempergraph/engine/src/tempergraph/run/outside.py`, lines 177-184 and 202), so it would count seconds the source never had. This follows from option a, which counts the seconds it was given.
- OSS-B6 holds whether or not a usual time is known. Criterion 2 names the no-usual-time case, which is its first scenario; the room rule and the closed words are the same with a usual time, so a rule that fired only without one would read as arbitrary.
- The number of OSS-B7 is the seconds the check's limit has to leave at the call, not the limit counted from the start of the check. OSS-B2 compares the seconds left at the call, so that is the number that decides; a limit named from the start would be wrong by whatever earlier commands of the same check used.
- The preview's line is written in `outside-source-seconds.spec.md`, which owns the room rule and what the record and `logs` say of a call left out for lack of room, and not in CHK-B17's spec: LTG-B5 and CRR-B19 put a preview's line with the spec that owns its fact, and `check-contract-and-command-runs.spec.md` is held to 30,720 bytes by `plugins/tempergraph/engine/tests/test_spec_form.py` (line 109). Assumption A1 of the triage holds: the line is part of the preview's output and the gate's check is unchanged.
- No decision record is written: the owner's answers close G4 and G5.

## Architectural behaviours

- EWB-B2: met. Every new line of the specs is stated for any source; the scenarios use a source named `remote` and a command `make check` only as values of a declaration, and no line names a workflow or a package.

## Inferred behaviours

- OSS-B5: read in `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 406-411, 427-436, 463-470): a call cut at its bound leaves a row only when the command then finishes or is killed on the machine; when no time is left for the command, when its wait for the turn was spent (`_take` and `_spent`, lines 700-764) or when it does not start, no row is stored. Criterion 1 asks that a call ended at its bound counts, so the row is stored in every case.
- OSS-B6: criterion 2 names the case of no usual time; the rule is stated for a known usual time too, read in `plugins/tempergraph/engine/src/tempergraph/run/outside.py` (lines 59-68), where the room rule does not depend on it.
- OSS-B7: the rounding of the named seconds up to a whole second is inferred, so that leaving that many seconds always satisfies OSS-B2.

## Open questions

- None

## Left to the plan

- The changelog note of the unreleased version that the task asks for (`plugins/tempergraph/engine/src/tempergraph/data/changelog/`, next free id read at the run's base).
- `test_the_spec_is_sound_in_form` (`plugins/tempergraph/engine/tests/test_outside_source_seconds.py`, lines 148-158) asserts that the spec's own ids are exactly OSS-B1 to OSS-B4; the spec now holds OSS-B1 to OSS-B7.
- Tests that hold the rule as it was: `plugins/tempergraph/engine/tests/test_outside_answer.py` (line 126) gives a bound of 90.6 s and reads back 90; a fixture that wants a short cut call cannot use a bound below one second, which now gives 1 s.
- Where the preview works out the room: by the same bound and room functions `ask` uses (`outside.py`, lines 59-68), not a copy, so the numbers of OCR-B7 and OSS-B2 stay in one place. In `checks.py` the decision has to come after a stored run has answered the call (lines 357-367) and before the heavy or turn-held return (lines 415-436), because the gate asks a source for a command the preview left to it; and not for a call that returns for `left < min_start_s` (lines 330-333), where the gate names no source.
- One line for each call, or once for each source and command when the same command is asked twice in one preview: OSS-B6 says only that the line is printed; the plan settles the repeat and how a heavy command left to the gate shows beside it.
- A command with no folder: the preview's existing lines print `.` for it (`plugins/tempergraph/engine/src/tempergraph/run/selfcheck.py`, lines 103 and 156); OSS-B6 says only that the line holds the command's folder.
- Floating-point error must not push a whole number of seconds up by one: 1.25 times an answer's seconds that is a whole number in exact arithmetic rounds up to that number, not to the next second.
- The index line of the spec in `plugins/tempergraph/docs/specs/README.md` (line 100) does not name the preview; the index is kept by the repository's own refresh and is not edited by hand.
- How OSS-B5's row is written for a command that does not start (`checks.py`, lines 406-411, 427-436, 463-470), as a record no call is answered from (`_stored` skips `finished` false, lines 1070-1071; CHK-B13), and that the readers of the store skip it (`recorded.py` `_qualifies`, lines 73-77; `checks.py` `latest_record` and `is_short`, lines 1119-1150).
- Rows written before the rounding hold a `bound_s` that may be fractional; OSS-B1 reads them as stored, so earlier cut calls count at once.
- A declared `bound_s` below one second is accepted by OCR-B1 and gives 1 s.
- Two units that call one source for one command at the same moment both read the usual time before either row exists; each is given the same seconds. No behaviour is written.
- `run --check` (`plugins/tempergraph/engine/src/tempergraph/cli/main.py`, lines 1134-1141; `limit_reading.py`, lines 14-31) reads no outside source and is not the preview of criterion 2; a line there would need `cli/main.py`, which the task leaves out of scope.
- Whether `plugins/tempergraph/docs/guides/running-workflows.guide.md` (lines 217-228, the section on suite results from CI) gains a line on the preview; it says nothing of the seconds a source is given, so nothing in it is false.

## Reach

- `plugins/tempergraph/engine/src/tempergraph/run/selfcheck.py` (lines 94-160): prints the preview's lines after the findings; the OSS-B6 line is printed here.
- `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 349-351, 381-382): `CommandRun` holds `bound_s`, `usual_s` and `used_s` and writes them only when `bound_s` is set.
- `plugins/tempergraph/engine/src/tempergraph/run/outside_origin.py` (lines 103-134): `origin` gives the source a preview may name; it gives none for `no base commit` and `source program changed`, which come before `not asked` in OCR-B16.
- `plugins/tempergraph/engine/src/tempergraph/run/check_worker.py` (lines 63-66, 137-175): the preview's context document carries `outside_results` and `runs_root`, so a preview can read the usual time and the recorded duration.
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 2249-2253): sets `outside_results` and `runs_root` for the gate's context; read only, the task leaves `nodes.py` out.
- `plugins/tempergraph/engine/src/tempergraph/run/recorded.py` (lines 150-169): `recorded_by_unit` reads the same rows and skips a run that did not finish.
- `.github/ci-suite-source.py` (line 483): reads `TEMPERGRAPH_OUTSIDE_SECONDS` with a default of `0`; out of scope, and the seconds it is told are now at least 1.
- `plugins/tempergraph/docs/specs/outside-result-reading.spec.md` (ORD-B1): names `bound_s` of the `asked` record as the seconds of the call's bound, which are whole seconds now; no text changes.

## Reading list

- `plugins/tempergraph/docs/specs/outside-source-seconds.spec.md` (OSS-B1 to OSS-B7, OSS-AC1 to OSS-AC9): the behaviours the plan implements and the criteria its tests carry
- `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (OCR-B4, OCR-B8, OCR-B13, OCR-B16, OCR-AC4): what the source is told, the fallback to the machine and the closed words
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` (CHK-B13, CHK-B17): reuse of a stored run and the preview; not edited and near its size limit
- `plugins/tempergraph/docs/specs/commands-left-to-the-gate.spec.md` (LTG-B1, LTG-B5): the pattern of a preview's own line
- `plugins/tempergraph/docs/specs/command-run-reuse.spec.md` (CRR-B19): the other preview line and its wording
- `plugins/tempergraph/docs/specs/command-turns.spec.md` (TRN-B5, TRN-B7, TRN-B8): a spent wait leaves the command not started and marked `turn_spent`, and a wait counts against no limit
- `plugins/tempergraph/docs/specs/outside-source-origin.spec.md` (Purpose, OSO-B9): what a call open to a source is and the base layout's seconds
- `plugins/tempergraph/engine/src/tempergraph/run/outside.py` (lines 59-76, 153-235): the bound, the room check, the cut call's three fields and the told seconds
- `plugins/tempergraph/engine/src/tempergraph/run/recorded.py` (lines 73-111): `_qualifies` and `usual_time`, which reads only answered rows
- `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 176-203, 326-472, 700-764, 1047-1088, 1164-1187): the usual time and room reads, the source call, the three paths with no row, the turn wait that can be spent, and the store
- `plugins/tempergraph/engine/src/tempergraph/run/selfcheck.py` (lines 94-160): where the preview prints
- `plugins/tempergraph/engine/tests/test_outside_source_seconds.py` (lines 27-145, 148-158): the helpers to extend and the test that lists the spec's ids
- `plugins/tempergraph/engine/tests/test_outside_cut_call.py` (lines 21-72): the fixture that cuts a call at its bound
- `plugins/tempergraph/engine/tests/test_outside_answer.py` (line 126): a test that gives a bound of 90.6 s
- `plugins/tempergraph/engine/tests/test_spec_form.py` (lines 98-110): the size limit held on the check-contract spec
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json` (lines 486-501): the note the last change of these seconds wrote, as a form for the new note
