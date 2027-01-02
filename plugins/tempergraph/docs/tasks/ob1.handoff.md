# Hand-off: ob1

## Problem

The seconds an outside source is given are its declared bound or the seconds left of the check's limit less the command's need, whichever is smaller, so a long recorded duration of the command on the machine cuts the source before it answers and the command then runs on the machine anyway. The specs now give a source the seconds it usually needs or leave the call out, say why a call was left out, and record and print the numbers of a call that ended at its bound. The owner spec had 28 bytes of room, so the seconds rule moved with its id into a new spec.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/outside-source-seconds.spec.md` (OSS-B1 the usual time and the state with none known; OCR-B7 moved here and rewritten as the seconds given; OSS-B2 the room); `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (OCR-B5 and OCR-B16 name OSS-B2)
- G2: `plugins/tempergraph/docs/specs/outside-source-seconds.spec.md` (OSS-B2: `not asked` for the reason `no room`, in the run, stored row and entry); `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (OCR-B6 now covers the workspace that is not clean only, OCR-AC3 lost its no-room clause)
- G3: `plugins/tempergraph/docs/specs/outside-source-seconds.spec.md` (OSS-B3 the three numbers on the run, row and entry; OSS-B4 the line `logs --kind check` prints). The printer's owner is `plugins/tempergraph/docs/specs/local-observability-store.spec.md` (LOS-B14, LOS-B8), named by `plugins/tempergraph/docs/specs/check-evidence.spec.md` line 25; OSS-B4 states the one line, LOS is not edited
- G4: no document beyond the edits above. `_bound` is the rule OCR-B7 stated (`plugins/tempergraph/engine/src/tempergraph/run/outside.py` lines 54-58, called at 145 and again at 169 after the layout), and `logs --kind check` prints the raw files of the check's folder and reads no run-log record (`plugins/tempergraph/engine/src/tempergraph/store/logs.py` lines 121-135, `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py` lines 137-177); both were already in specs (OCR-B7, LOS-B14)
- G5: split by capability: the seconds a source is given and what the record says of a call left out or cut are in the new `outside-source-seconds.spec.md` (prefix OSS); OCR-B7 keeps its id there; OCR-AC5 stays in the owner spec for the part about the bound and the limit (it now names OCR-B5 and OCR-B7), and OSS-AC2 proves the seconds

## Uncertainties closed

- U1: Assumed: the usual time of a source for a command is 1.25 times the longest `reported_s` among its answered runs stored for the same argument list and folder in any thread of the workflow (any tree, as CLRD-B2 reads a command's runs), none when that is 0 or there is no such run, and with none known the source is given its declared `bound_s` and the call needs room for all of it. The measure is the triage's A1. The factor is CLRD-B1's, added because the repository's own source keeps up to 15 s or a quarter of its seconds for its own end (`.github/ci-suite-source.py` lines 85 and 187-191), so a call given exactly the longest seconds a source ever reported could not answer at that length. If wrong: the measure is the seconds the engine measured for each call (a new field on the row) or a median, and OSS-B1, OCR-B7, OSS-AC1 and OSS-AC2 change; rows written before the change hold `reported_s` and no measured seconds
- U2: Assumed: a call with no room is `not asked` (OCR-B16, the triage's A3) and the reason is the field `outside_reason` with the word `no room` in the run, the stored row and the entry; `reason` of CRR-B10 is not used because the state of such a call is `run`; no `outside_wait` record is written for it (ORD-B1 stands); the other causes of `not asked` carry no reason. If wrong: the closed list of OCR-B16 gains a word and every reader of it changes (the stop document at `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` line 288, `plugins/tempergraph/engine/src/tempergraph/run/events.py` line 212, `plugins/tempergraph/engine/tests/test_outside_origin.py` line 193)
- U3: Answered: a call ended at its bound is `unavailable` today together with a source that did not start, exited non-zero or printed no line (`plugins/tempergraph/engine/src/tempergraph/run/outside.py` lines 182-186), and the word stays. Assumed: the three numbers are the fields `bound_s`, `usual_s` (null when none is known) and `used_s` on the run, stored row and entry of a call that ended at its bound and on no other call, and `logs --kind check` prints one line for the call because it prints the files of the check's folder. If wrong: a new word `ended at its bound` joins the closed list, or `logs` reads the `check` record, and OSS-B3, OSS-B4 and OCR-B16 change
- U4: Assumed: the source is given the smaller of its usual time and its declared bound, and the room is measured against that number, so a usual time above `bound_s` gives `bound_s` and the call is made when the room holds `bound_s`. The 1.25 factor means a usual time above `bound_s` does not show that the source cannot answer within `bound_s`. If wrong: a source whose usual time is above its declared bound is never asked (criterion 1 read strictly), and OCR-B7 and OSS-B2 gain that case

## Changed documents

- `plugins/tempergraph/docs/specs/outside-source-seconds.spec.md`: new
- `plugins/tempergraph/docs/specs/outside-command-results.spec.md`: OCR-B7 moved out, OCR-B5, OCR-B6, OCR-B16, OCR-AC3 and OCR-AC5 edited, the Purpose, Depends on and Does not own follow
- `plugins/tempergraph/docs/specs/README.md`: one line for the new spec

## Decisions

- None: the triage note's Owner decisions section holds `None`
- The triage's A1, A2 and A3 are taken as written, with the factor 1.25 added to A1 (U1)

## Architectural behaviours

- EWB-B2: met. The two specs name no workflow and no identifier a package declares, and the criteria use a stand-in source
- EWB-B6: met. The need (a source given the seconds it usually needs, or not asked) is stated for any declared source

## Inferred behaviours

- OSS-B1: the reading across the threads of the workflow, for any tree, and the same argument list and folder as the run of a command, follow CLRD-B2 (`plugins/tempergraph/engine/src/tempergraph/run/recorded.py` lines 80-93); the factor 1.25 follows CLRD-B1; the answers of 0 s giving none is mine
- OCR-B7: the declared bound for a source with no known usual time follows the existing rule for a command with no recorded duration (`plugins/tempergraph/engine/src/tempergraph/run/outside.py` lines 54-58) and the accepted record's assumption A4
- OSS-B2: a room that equals the seconds the source would be given is enough, as the old `bound <= 0` test reads (`plugins/tempergraph/engine/src/tempergraph/run/outside.py` lines 146-147)

## Open questions

- The local run's reserve. Criterion 4 asks for a test of a source whose usual time is above the time the old rule would give while the limit holds both. With the reserve of A2 (the larger of the minimum start and 1.25 times the recorded duration) that cannot be built: when the usual time is at most `bound_s` and the limit holds the usual time and the reserve, the old rule already gives at least the usual time. Options: a) keep the reserve, and build the test as a source given exactly its usual time where the old rule gave the declared bound, and a call left out where the old rule called; b) reserve only the command's minimum start, which lets a cut source leave the local run less than it needs and so a command killed at the limit. Until answered: a
- Whether a call that ended at its bound teaches the usual time. A source whose answers grow past 1.25 times its longest stored answer is cut on every call and its usual time does not move, because only answered runs count. Options: a) as written; b) the `used_s` of a cut call also counts toward the usual time. Until answered: a

## Left to the plan

- U5: `logs --kind check` prints the lines of every file under `checks/<unit>/<attempt>/` and reads no run-log record (`plugins/tempergraph/engine/src/tempergraph/store/logs.py` lines 121-189); LOS-B8 names only `<n>.out`. The plan names the file that holds the one line of OSS-B4, says whether it sorts before the command's output, whether it is kept when `observe.check_output` is off (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 2182-2185 remove `*.out` only) and whether LOS-B8 lists it
- ORD-B1 says `bound_s` of the `asked` record is the seconds of the call's bound, and the code writes the declared bound (`plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 375-381): the record is to carry the bound OCR-B7 gives, and the `asked` record is written inside `ask` after the room test
- The room test is the first return of `ask`, before any git read or layout, so no outside time is spent; the second test after the layout (`plugins/tempergraph/engine/src/tempergraph/run/outside.py` lines 169-171) can still leave the call `not asked` with the layout's seconds used: whether it carries `no room`
- Tests pinned to the old seconds rule, to re-point at OSS-AC2 and OSS-AC3: `plugins/tempergraph/engine/tests/test_outside_answer.py` (lines 220-222), `plugins/tempergraph/engine/tests/test_outside_isolation.py` (lines 123-125, 190), `plugins/tempergraph/engine/tests/test_outside_fallback.py` (lines 143-151), `plugins/tempergraph/engine/tests/test_outside_wait_records.py` (lines 89-92), `plugins/tempergraph/engine/tests/test_outside_fields.py` (lines 43-52, 131, 218)
- A usual time below one whole second: OCR-B8 rounds the bound down to whole seconds, so a source that reports 0.4 s is handed 0
- An answer whose exit code the prefix lists in `no_reuse_exit_codes` is not stored (`plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 394-395), so it gives no usual time
- First use and upgrade: rows written earlier hold `reported_s`, so a usual time is known at the first call after the change and no migration is needed; a source renamed in the declaration starts with none known; `run.outside_results` off reads no usual time (OCR-B3)
- The repository's own declaration (`tempergraph.commands.json` lines 73-80, `bound_s` 5400) is out of scope; with no usual time known a source is asked only when the limit leaves room for its whole declared bound
- Reading the rows of every thread at each call: reuse the parse cache of `plugins/tempergraph/engine/src/tempergraph/run/recorded.py`
- The changelog note for a user, in `plugins/tempergraph/engine/src/tempergraph/data/changelog/` (next free id read at the run's base, within the release-content rule)
- Criterion 5 for the split: `plugins/tempergraph/engine/tests/test_spec_form.py` (lines 69-94) needs every behaviour named by a criterion of its own spec and the new spec in the index

## Reach

- `plugins/tempergraph/engine/src/tempergraph/run/recorded.py` (lines 67-93): `answered_by_source` and the parse of every thread's rows; the usual time is read here or beside it
- `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 176-223): `_given`, `_prepare` and `_keep_move` move the check's limit before `ask` gets `left_s`, so the room test sees the moved limit
- `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 372-450): the call, its `asked` and `ended` records and the marks a run takes from `Asked`
- `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 1037-1078, 1371-1413): `_stored` returns an answered row's source fields and `command_entries` copies them to the entry
- `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 312-381): the fields of a run and their JSON
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 2198-2206): the `outside_wait` writer keeps a fixed list of fields
- `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (lines 321-329): the detail copies `commands` whole, so the new fields reach `status --detail`
- `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` (lines 288, 780): copies only prefix, source and `outside_result`
- `plugins/tempergraph/engine/src/tempergraph/run/check_worker.py` (lines 63, 105): the check runs in a worker that is handed the context
- `plugins/tempergraph/docs/specs/outside-source-origin.spec.md` (line 100): a `not asked` call makes no base layout, which OSS-B2 extends to a call left out for lack of room

## Reading list

- `plugins/tempergraph/docs/specs/outside-source-seconds.spec.md` (OSS-B1 to OSS-B4, OCR-B7, OSS-AC1 to OSS-AC5): the behaviours the plan implements
- `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (OCR-B5, OCR-B6, OCR-B13, OCR-B16, OCR-B17, OCR-AC3): what stays and the words and fields the new ones join
- `plugins/tempergraph/docs/specs/outside-result-reading.spec.md` (ORD-B1, ORD-B2): the records of a call and the `bound_s` they hold
- `plugins/tempergraph/docs/specs/command-limit-from-recorded-durations.spec.md` (CLRD-B1, CLRD-B2, CLRD-B4): the need, the runs of a command and the move of the check's limit
- `plugins/tempergraph/docs/specs/local-observability-store.spec.md` (LOS-B8, LOS-B14): the check's folder and the `logs` verb
- `plugins/tempergraph/docs/specs/partial-log-reads.spec.md` (PLR-B3): `--last` reads the lines the print gives
- `plugins/tempergraph/engine/src/tempergraph/run/outside.py` (lines 36-58, 135-209): `Asked`, `_bound` and `ask`, the code of OCR-B7
- `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 176-223, 320-462, 1037-1078, 1371-1413): where the call is made, its marks and its entry
- `plugins/tempergraph/engine/src/tempergraph/run/recorded.py` (lines 52-93): how rows are read across threads
- `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 312-381): the run's fields
- `plugins/tempergraph/engine/src/tempergraph/store/logs.py` (lines 121-189) and `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py` (lines 115-177): the print of `logs --kind check`
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 2182-2206): check output removal and the `outside_wait` writer
- `.github/ci-suite-source.py` (lines 85, 187-191, 474-507): the reserve a source keeps and what its `seconds` is
- `tempergraph.commands.json` (lines 73-80): the declared source
- `plugins/tempergraph/engine/tests/test_spec_form.py` (lines 18-21, 69-94): the form the split must keep
