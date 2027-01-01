---
task: ob1
complexity: complex
status: planned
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

### Phase 2: The record of a cut call

Goal: the run, stored row and entry of a call that ended at its bound hold `bound_s`, `usual_s` and `used_s`, and the note line of the call is written in the check's folder.
Weight: medium

### Phase 3: The print and the changelog

Goal: `logs --kind check` shows the line of a cut call beside the command's output and the changelog holds the note for a user.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

## 4. Docs to update

- None: the specs `outside-source-seconds.spec.md`, `outside-command-results.spec.md` and the specs README were edited by discovery and are true as they stand; the guide's line on `bound_s` ("the most seconds the source may take") and the accepted record on outside sources stay true; the changelog note is a `chore` row of phase 3.
