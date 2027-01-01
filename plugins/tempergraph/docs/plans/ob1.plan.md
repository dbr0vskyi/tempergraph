---
task: ob1
complexity: complex
status: in-progress
specs: [plugins/tempergraph/docs/specs/outside-source-seconds.spec.md, plugins/tempergraph/docs/specs/outside-command-results.spec.md]
---

# Plan: an outside call gets its source's usual time or is not started, and a cut call says why

## 0. Hand-off

- Triage note: `plugins/tempergraph/docs/tasks/ob1.triage.md`; hand-off: `plugins/tempergraph/docs/tasks/ob1.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/outside-source-seconds.spec.md` (OSS-B1 to OSS-B4, OCR-B7, OSS-AC1 to OSS-AC5), `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (OCR-B5, OCR-B6, OCR-B16, OCR-B17, OCR-AC3, OCR-AC5)
- Extra files opened beyond the hand-off's list, and why: `plugins/tempergraph/engine/src/tempergraph/run/outside.py` lines 30-210 (the code of OCR-B7 and the room test, to place the phases); `plugins/tempergraph/engine/src/tempergraph/store/logs.py` lines 115-195 (to settle U5); `tempergraph.commands.json` and `tempergraph.regenerations.json` (the verification commands; the changelog folder is bookkeeping, not a regeneration output); `plugins/tempergraph/docs/guides/running-workflows.guide.md` and `plugins/tempergraph/docs/adr/a-command-result-from-an-outside-source-must-be-tied-to-the-tree.adr.md` by search (to decide Docs to update)
- Why this design: the specs give a source its usual time (1.25 times its longest answered `reported_s`, read across the workflow's threads) or its declared bound when none is known, and leave a call `not asked` with `outside_reason` `no room` when the limit cannot hold that time and the command's own need. Phase 1 makes the seconds right, phase 2 records a cut call, phase 3 prints it. The plan is `complex`: the three phases carry more than 12 rows, more than 6 test rows and more than 10 files (outside, checks, recorded, commands, nodes and stop-document sources, five re-pointed tests, new tests, the changelog note).
- The open questions of the hand-off (the local run's reserve; whether a cut call teaches the usual time) keep the defaults the hand-off took (reserve as A2, cut calls teach nothing). R1 and R5 follow those defaults.

How each line of the hand-off's `Left to the plan` is settled:

- U5 (where the line of OSS-B4 lives): the call writes it as one line in its own file `<n>.outside.note` in the check's folder beside `<n>.out`, written only for a call that ended at its bound. `logs --kind check` prints every file under the folder in sorted order (`store/logs.py` `log_path`), so the line prints with no change to the printer; `<n>.out` sorts before it. The cleanup at `run/nodes.py` removes `*.out` only, so the note stays when `observe.check_output` is off. LOS-B8 and LOS-B14 are not edited (OSS-B4 owns the line). Covered by R6.
- ORD-B1 (`bound_s` of the `asked` record): the record carries the seconds OCR-B7 gives, not the declared bound. Covered by R1.
- The second room test after the layout: it leaves the call `not asked` with `outside_reason` `no room` too, with the layout's seconds counted. Covered by R4.
- Tests pinned to the old seconds rule (`test_outside_answer.py`, `test_outside_isolation.py`, `test_outside_fallback.py`, `test_outside_wait_records.py`, `test_outside_fields.py`): each gets a row to re-point at OSS-AC2 and OSS-AC3. Covered by R1, R2, R4.
- A usual time below one second: OCR-B8 rounds the seconds handed to the source down, and the room test runs on the unrounded seconds as before; no new behaviour. Covered by R1 (test row on the boundary).
- An answer whose exit code is in `no_reuse_exit_codes` is not stored, so gives no usual time: no row needed, it follows from OSS-B1 reading stored answers only.
- First use and upgrade: rows written earlier hold `reported_s`, so no migration; a renamed source starts with none known; `run.outside_results` off reads no usual time. Covered by R3 (OSS-AC1 cases).
- The repository's own declaration (`bound_s` 5400): out of scope; no row.
- Reading the rows of every thread at each call: reuse the parse cache of `run/recorded.py`. Covered by R3.
- The changelog note: a `chore` row in phase 3. Covered by R8.
- `test_spec_form.py` for the split: it runs in the suite and in `run_first`; covered by R8.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A source is started with the smaller of its declared `bound_s` and its usual time, `bound_s` when none is known; the `asked` record and `TEMPERGRAPH_OUTSIDE_SECONDS` carry that number | OCR-B7, OSS-AC2, OCR-AC5 |
| R2 | AC 2 | The seconds given do not change with the command's recorded duration while the limit leaves room for both | OCR-B7, OSS-B2, OSS-AC2 |
| R3 | AC 1, AC 4 | The usual time is 1.25 times the longest answered `reported_s` of the source for the same argument list and folder across the workflow's threads, none when that is 0 or absent | OSS-B1, OSS-AC1 |
| R4 | AC 1, AC 4 | A call the limit leaves no room for is `not asked` with `outside_reason` `no room` in the run, stored row and entry, spends no outside time and makes no base layout; the command runs on the machine at once | OSS-B2, OSS-AC3, OCR-B16, OCR-B17 |
| R5 | AC 3 | A call that ends at its bound gives its run, stored row and entry `bound_s`, `usual_s` (null when none is known) and `used_s`, and no other call holds them | OSS-B3, OSS-AC4, OCR-B17 |
| R6 | AC 3 | `logs --kind check` prints one line for a cut call with the source's name, the seconds given, the usual time or that none is known, and the seconds used | OSS-B4, OSS-AC5 |
| R7 | AC 4 | Model-free tests with a stand-in source prove each of R1 to R6, each failing at the base commit | OSS-AC1, OSS-AC2, OSS-AC3, OSS-AC4, OSS-AC5 |
| R8 | AC 5 | Every number in code follows a spec behaviour, the changed behaviours carry criteria a test decides, ids follow each spec's prefix, each spec is within the size limit, and the changelog note for a user is written | OSS-B1 to OSS-B4, OCR-B7 |

## 2. Phases

### Phase 1: The seconds a source is given

Goal: a stand-in source is started with its usual time (at most its bound), or with its bound when none is known, and a call the limit leaves no room for is `not asked` with the reason `no room`, with no outside time spent.
Weight: heavy (many-tests)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 1.1 | test | R1, R2, R3, R4, R7, R8 | `plugins/tempergraph/engine/tests/test_outside_source_seconds.py` | OSS-AC1, OSS-AC2, OSS-AC3, AC 5 | New file, stand-in source, no model. OSS-AC1: stored rows of answers reporting 400, 900 and 650 s in two threads of one workflow give 1,125 s; another argument list, another folder, another source name and a only-0-s answer give the declared bound. OSS-AC2: usual time below `bound_s` is the seconds given, above it or unknown gives `bound_s`, and recorded durations of 120 s and 400 s give the same seconds while the limit has room (asked record and `TEMPERGRAPH_OUTSIDE_SECONDS`). OSS-AC3: with 1,000 s left, usual time 300 s with recorded 640 s, and none known with `bound_s` 600 and recorded 400 s, leave the call `not asked` with `outside_reason` `no room` in run, stored row and entry, start no source and make no base layout; the boundary (left less need equal to the seconds given) starts the source. AC 5: a test reads `outside-source-seconds.spec.md` and checks each OSS behaviour is named by an OSS-AC criterion, ids carry the OSS prefix and the file is under 30,720 bytes | ✓ 2027-01-02 | |
| 1.2 | test | R1, R2, R7 | `plugins/tempergraph/engine/tests/test_outside_answer.py` | OSS-AC2 | Re-point `test_ocr_ac5_the_bound_is_counted_against_the_seconds_left`: the old expectation 75/90/90 follows the recorded duration, which the rule no longer does; it now expects the source to be given `bound_s` (or `not asked` when the seconds left less the need are below it) for each recorded duration. `test_ocr_ac5_a_command_that_needs_all_the_seconds_left_is_not_asked` stays true and also checks the reason is `no room` | ✓ 2027-01-02 | |
| 1.3 | test | R4, R7 | `plugins/tempergraph/engine/tests/test_outside_isolation.py` | OSS-AC3 | Re-point `test_osoac12_the_layouts_seconds_count_and_a_call_left_no_bound_is_not_asked_with_the_layout_kept`: with the default 60 s bound and 2 s left the call is now `not asked` before any layout, so the test uses seconds left that hold the bound before the layout and not after the slow layout (room test after the layout), and expects `not asked`, `outside_reason` `no room`, the layout kept and seconds used of at least the layout's; a new case with too little room at once asserts no layout is made | ✓ 2027-01-02 | |
| 1.4 | test | R4, R7 | `plugins/tempergraph/engine/tests/test_outside_fallback.py` | OSS-AC3 | Re-point `test_ocr_ac3_no_seconds_above_the_need_is_not_asked` to check `outside_reason` `no room` in the run, the stored row and the entry; the other tests of the file are not changed (bound 2 s sources stay inside their room) | ✓ 2027-01-02 | |
| 1.5 | test | R1, R7 | `plugins/tempergraph/engine/tests/test_outside_wait_records.py` | OSS-AC2 | Add a test: with a stored answer of 20 s for the command in a thread under `runs_root`, the `asked` record's `bound_s` is 25 (the seconds given, not the declared 60); the existing `bound_s == 60` assertion stays for no usual time | ✓ 2027-01-02 | |
| 1.6 | test | R4, R7 | `plugins/tempergraph/engine/tests/test_outside_fields.py` | OSS-AC3 | Add a test: a run with `outside_reason` `no room` writes the field to JSON only when set, reads it back through `command_run_from`, and `command_entries` shows it with `outside_result` `not asked` and no `commit_asked`; a plain run and an answered run hold none | ✓ 2027-01-02 | |
| 1.7 | code | R3 | `plugins/tempergraph/engine/src/tempergraph/run/recorded.py` | | Add a function that reads the usual time of a source: 1.25 times the longest `reported_s` above 0 among rows of every thread under `runs_root` whose `source` is the name, `outside_result` is `answered`, with the same argv and cwd; None otherwise. It uses the existing parse cache | ✓ 2027-01-02 | |
| 1.8 | code | R1, R2, R4 | `plugins/tempergraph/engine/src/tempergraph/run/outside.py` | | `_bound` gives the smaller of `bound_s` and the usual time; `ask` takes a new `usual_s` and an `announce` callback; the room test (left less the larger of minimum start and the need of the recorded duration, below the bound) runs before any layout and again after it with the layout's seconds counted, each returning `Asked("not asked")` with reason `no room`; `TEMPERGRAPH_OUTSIDE_SECONDS` carries the bound given; `Asked` gets a `reason` field; existing callers keep working | ✓ 2027-01-02 | |
| 1.9 | code | R4 | `plugins/tempergraph/engine/src/tempergraph/run/commands.py` | | Add `outside_reason: str` to `CommandRun`, written to `to_json` only when set. No test pins the field order or position (searched the tests for `CommandRun(` built by position: none) | ✓ 2027-01-02 | |
| 1.10 | code | R1, R3, R4 | `plugins/tempergraph/engine/src/tempergraph/run/checks.py` | | Read the usual time of the source for the call through the new `recorded` function and hand it to `outside.ask`; send the `asked` record from the `announce` callback with the seconds given; put `outside_reason` in the marks copied onto the machine's run, read it in `command_run_from` and show it in `command_entries` for a call left to a source | ✓ 2027-01-02 | |

### Phase 2: The record of a cut call

Goal: the run, stored row and entry of a call that ended at its bound hold `bound_s`, `usual_s` and `used_s`, and the note line of the call is written in the check's folder.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 2.1 | test | R5, R7 | `plugins/tempergraph/engine/tests/test_outside_fields.py` | OSS-AC4 | Add a test: a run with `bound_s`, `usual_s` (also null) and `used_s` writes all three to JSON (`usual_s` null kept), reads them back, and `command_entries` shows them; a plain run, an answered run and a `not asked` run hold none | ✓ 2027-01-02 | |
| 2.2 | test | R5, R6, R7 | `plugins/tempergraph/engine/tests/test_outside_cut_call.py` | OSS-AC4 | New file, stand-in source that never answers: through `ctx.run` the run, stored row and entry hold `outside_result` `unavailable`, `bound_s` 300, `usual_s` 300 and `used_s` of at least the bound (short bound in the test), and with no usual time `usual_s` null; a source that exits at once, one that answers and one left `not asked` hold none of the three; the cut call writes `<n>.outside.note` in the check's folder with the source's name, seconds given, usual time or that none is known, seconds used, and the other calls write none | ✓ 2027-01-02 | |
| 2.3 | code | R5, R6 | `plugins/tempergraph/engine/src/tempergraph/run/outside.py` | | `Asked` gets `bound_s`, `usual_s`, `used_s`, set only when `run_command` reports the source timed out; the call writes one line to `<n>.outside.note` beside `<n>.out` in `out_dir` for that call only, and removes no note | ✓ 2027-01-02 | |
| 2.4 | code | R5 | `plugins/tempergraph/engine/src/tempergraph/run/commands.py` | | Add `bound_s`, `usual_s` and `used_s` to `CommandRun`; `to_json` writes all three (with `usual_s` null) exactly when `bound_s` is set | ✓ 2027-01-02 | |
| 2.5 | code | R5 | `plugins/tempergraph/engine/src/tempergraph/run/checks.py` | | Copy the three fields of a cut call onto the machine's run marks, read them in `command_run_from`, and add them to `command_entries` for a call that carries them | ✓ 2027-01-02 | |

### Phase 3: The print and the changelog

Goal: `logs --kind check` shows the line of a cut call beside the command's output and the changelog holds the note for a user.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 3.1 | test | R6, R7 | `plugins/tempergraph/engine/tests/test_outside_cut_print.py` | OSS-AC5 | New file: on a fixture thread folder whose check folder holds the command's `<n>.out` and a `<n>.outside.note` written by a stand-in source that did not answer, `tempergraph logs <thread> --kind check --session <unit>.<attempt>` prints a line with the source's name, 300, 300 and 301 beside the command's output; with no usual time the line says none is known; a folder with an answered or `not asked` call prints no such line | ✓ 2027-01-02 | |
| 3.2 | chore | R8 | `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json` | | Append one entry with the next unused id `E0.14.0-<n>`, audience operator, kind `changed`: an outside source is given its usual time or is not called, and a call cut at its bound shows its three numbers in `logs --kind check` | ✓ 2027-01-02 | |

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

The full suite runs every test file that carries an id of the two specs, globs the spec folder or names a changed file, so none is left out.

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/tempergraph/engine/tests/test_outside_source_seconds.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 2 | `plugins/tempergraph/engine/tests/test_outside_source_seconds.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 3 | `plugins/tempergraph/engine/tests/test_outside_cut_print.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 4 | `plugins/tempergraph/engine/tests/test_outside_source_seconds.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 5 | `plugins/tempergraph/engine/tests/test_outside_source_seconds.py` | `cd plugins/tempergraph/engine && python -m pytest` |

## 4. Docs to update

- None: the specs `outside-source-seconds.spec.md`, `outside-command-results.spec.md` and the specs README were edited by discovery and are true as they stand; the guide's line on `bound_s` ("the most seconds the source may take") and the accepted record on outside sources stay true; the changelog note is a `chore` row of phase 3.
