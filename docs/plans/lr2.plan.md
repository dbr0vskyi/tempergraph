---
task: lr2
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/loop-held-findings.spec.md, plugins/tempergraph/docs/specs/improvement-data.spec.md, plugins/tempergraph/docs/specs/engine-cli.spec.md]
---

# Plan: a failing hold is named after repeated passes, the loop report opens each record file once, and no fix recorded is not 0%

## 0. Hand-off

- Triage note: `docs/tasks/lr2.triage.md`; hand-off: `docs/tasks/lr2.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/loop-held-findings.spec.md` (HLF-B11, HLF-B14 to HLF-B17, HLF-AC16 to HLF-AC19), `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B3, IMD-B22, IMD-B27, IMD-B31, IMD-B32, IMD-AC7, IMD-AC9, IMD-AC10), `plugins/tempergraph/docs/specs/engine-cli.spec.md` (CLI-B8, CLI-B20, CLI-AC10, CLI-AC11), the three specs discovery edited. No spec is edited by this plan or by the code step: discovery wrote every behaviour, and the rows only build code, tests, the guide and the change note.
- Extra files opened beyond the reading list, and why: `tempergraph.commands.json` and `tempergraph.regenerations.json` (the allowed verification commands; the change note is bookkeeping, not a regeneration output, so it gets a row); `plugins/tempergraph/engine/src/tempergraph/run/events.py` (lines 28-55: `records` parses a run log differently from the `_jsonl` of `proposals.py`, `loop_report.py` and `reliability.py`); `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json` (ids read at the run's base: the code step takes the id after the last one it finds then, and no test pins an id); `plugins/temperspec-tgraph/docs/specs/file-spec-index.spec.md` and `verification-list.spec.md` (what the verification list must hold).
- Why this design: the streak is derived at each read from the `loop_summary` records, so nothing is stored and the line ends at the first good pass (R4). The one-open bound is met by a holder made once per `report --loop` call: it reads each of the three files of a thread once, as bytes, and each consumer applies its own existing parse to that content (the parsers differ: `run.events.records` keeps only records with an integer `seq` and drops a torn last line; the `_jsonl` readers skip a bad line; `read_findings` returns an empty list on any failure). Every consumer takes the holder as an optional argument and keeps its present default, so other callers are unchanged, and nothing outlives the call. The holder is not binding on the spec (IMD-B32 states the bound only).
- Left to the plan, settled (hand-off list and triage `Detail` rows):
  - U4 (how a test counts opens): R5. The test wraps `builtins.open`, `Path.open`, `Path.read_text` and `Path.read_bytes` and counts a call whose path is a `findings.json`, `run.jsonl` or `loop.jsonl` under the fixture state root; a directory listing is no open.
  - U5 (no summary, or `loop.jsonl` files removed): R3. No pass means no line and no member, and nothing is stored that could survive a removal.
  - Entry for a workflow whose newest summary shows nothing (HLF-B16, CLI-B20): R1. `loop_summaries` keeps its skip rule for the summary block but also makes the entry when a hold line applies; the entry then holds the newest summary's own members, and `cmd_attention` prints the block of `loop_line` before the hold line; "Nothing is waiting on a person." is printed only when no entry is made. Covered by R1 and R2.
  - Place of the line: after the items in `attention` (HLF-B16) and under the workflow's own lines in `report --loop`, before the cluster lines (HLF-B17). Covered by R1 and R3.
  - Form of the `ts` comparison: the passes are ordered by the `ts` text, as `loop_summary.newest` does, then thread name, then place in the log; the engine writes UTC with milliseconds and a `Z`, and a `ts` that is no time is a case the engine never writes. Covered by R1.
  - `attention --all-roots`: the count is by state root and workflow, since each `loop[]` entry names its `state_root`. Covered by R1.
  - The streak in `report --loop` comes from the loop records the holder already read, unfiltered by the window (R3, R5).
  - Reads that return empty on failure keep doing so with one shared read: an unreadable or non-object `findings.json`, an unreadable loop-log line, a run log that raises `OSError`, `coverage` on any exception. Covered by R5, with the golden output.
  - Which rows each reader filters by the window: the funnel and the fix figures filter, the clusters and the rates ignore it (CRV-B16). The shared read changes no filter. The golden fixture holds no failing pass and gives each workflow with a filed finding at least one recorded fix, so its output equals what the code before the change prints (the new precision wording changes only a workflow with filed findings and no fix). Covered by R5 and R6.
  - Precision and the test at `test_loop_report_fixes.py` line 93: R6.
  - The guide text on `attention` and the precision: R8 (a docs row).
- Reach checked (each a lead, not a file that must change): `plugins/tempergraph/engine/src/tempergraph/improve/reliability.py` `judgements` reads each `run.jsonl` again for `coverage`, so it takes the holder (R5, a catalog workflow in the fixture or a unit test of the read count). `improve/record.py` `read_findings` stays as it is for its other callers; the holder reads the file once and applies the same parse. `improve/held.py` `_when` and `_lines` are used by `fixes.py` and stay. `thread_newest` (callers in `durability/status.py`, `observe/detail.py`, `cli/main.py`) stays as it is. `improve/child.py` and `improve/filing.py` are unchanged: the summary shape and the hold decision do not change.
- Tests not run by the verification list and why: for a `complex` plan the expand step writes the list that runs every test file carrying an id of the three edited specs, every test that globs the spec files and every test naming an edited file by path or module (VFL-B7); the commands of section 3 name the files this plan knows of now.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | `attention` prints one line for a workflow whose newest three failing passes (all its threads, in time order) show the hold unavailable for 3 consecutive passes since the `ts` of the oldest, and `attention --json` carries `hold_unavailable` with `passes` and `since` in the workflow's `loop[]` entry, never in `items`; the line and the member hold only the workflow name, the count and the time | HLF-B14, HLF-B15, HLF-B16, HLF-AC16 |
| R2 | AC 2 | A failing pass followed by a good pass, a single failing newest pass, and a pass whose `filed` is 0 and `held_back` is empty (neither ends nor counts) are read as the rules say: no word about the hold in `attention` or `report --loop` unless 2 or more failing passes are in a row | HLF-B14, HLF-B15, HLF-B16, HLF-AC17 |
| R3 | AC 3 | `report --loop` prints the same line under each workflow whose hold has been unavailable for 2 or more passes in a row and `--json` carries the same member in its entry, whatever the window; a state root with no `loop_summary` or no failing pass prints and carries nothing new | HLF-B17, HLF-AC18 |
| R4 | AC 4 | After the first good pass the line and the member are gone at the next read, with no file written: the state root's hash is the same before and after `attention` and `report --loop`, each with and without `--json` | HLF-B16, HLF-B17, HLF-AC19, CLI-B8 |
| R5 | AC 5 | `report --loop` on a state root of 3 workflows, 60 threads each, 10 findings per thread, 8 overlapping clusters and 4 fixes opens each `findings.json`, `run.jsonl` and `loop.jsonl` at most once, with and without a window, and prints the text and JSON of a golden file built by hand or by the fixture | IMD-B32, IMD-AC10 |
| R6 | AC 6 | With findings filed and no fix recorded the precision line is `precision: no fix recorded yet (N filed)` and `issue_precision` holds `value` null, `with_fix` 0, `filed` N and `not_derived` `no fix recorded yet`; no filed finding still says `not enough runs (0 filed)`; a fix recorded gives the percentage with both counts; the assertion at `test_loop_report_fixes.py` line 93 changes to this and no other existing assertion changes | IMD-B3, IMD-B27, IMD-B31, IMD-AC7, IMD-AC9 |
| R7 | AC 7 | Each of R1 to R6 is proved with the CLI on fixture state roots only (summaries, findings, run logs and fix records written as files), with no code host and no network | HLF-AC16, HLF-AC17, HLF-AC18, HLF-AC19, IMD-AC9, IMD-AC10 |
| R8 | AC 1, AC 3, AC 6 | The guide's text on `attention` and on the precision of `report --loop` says what the engine now prints, and one engine change note of kind `behaviour` or `changed` (never `added`) in `0.12.1.json` records the change | HLF-B16, HLF-B17, IMD-B31 |

## 2. Phases

### Phase 1: No fix recorded is said in words

Goal: `report --loop` prints `precision: no fix recorded yet (N filed)` and `issue_precision` holds a null value with `not_derived` `no fix recorded yet` for a workflow with findings filed and none fixed, and the assertion at `test_loop_report_fixes.py` line 93 reads this.
Weight: light

### Phase 2: `attention` names a hold unavailable for passes in a row

Goal: a reader of every pass of a workflow, taken from the `loop_summary` records of all its threads, gives the failing passes in a row and the time of the oldest, and `attention` prints the line and carries the member `hold_unavailable` in `loop[]` for each workflow where 2 or more are in a row, with the state root left as it was.
Weight: light

### Phase 3: `report --loop` opens each record file of a thread once

Goal: one holder made per `report --loop` call serves every reader of `findings.json`, `run.jsonl` and `loop.jsonl` (the figures, the clusters and their repeat cost and issues, the rates, the fix figures, the filed listing and the label coverage), and a golden output proves the text and JSON are the ones the code before the change printed.
Weight: heavy (refactor)

### Phase 4: `report --loop` names the same hold under its workflow

Goal: the line and the member of phase 2 appear under each workflow of `report --loop` and in its JSON entry, computed from the loop records the holder already read and whatever the window, and a good pass appended afterwards removes them at the next read.
Weight: light

### Phase 5: The guide and the change note

Goal: the guide text on `attention` and on the precision says what the engine prints, and one change note of the next free id of `0.12.1.json` records the change.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_loop_report_fixes.py tests/test_loop_report_real_shape.py tests/test_loop_report_sizes.py tests/test_loop_summary.py tests/test_loop_fixes_coverage.py tests/test_loop_hold_failure.py tests/test_improve_held.py tests/test_improve_filed.py tests/test_schedule_attention.py tests/test_loop_hold_streak.py tests/test_loop_report_reads.py tests/test_loop_report_ids.py tests/test_loop_report_rates.py tests/test_loop_report_fields.py tests/test_cause_rates.py tests/test_cause_rates_cli.py tests/test_reliability.py tests/test_proposals.py tests/test_autonomy.py tests/test_cli.py tests/test_improving_guide_reports.py tests/test_released_change_notes.py tests/test_spec_budget.py tests/test_spec_form.py tests/test_improvement_aims.py tests/test_contract_tables.py tests/test_engine_names_no_workflow_setting.py tests/test_cause_bindings_documents.py tests/test_check_back_target_documents.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

## 4. Docs to update

- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: the text on `attention` (line 159) says nothing of the hold line, and the text on `report --loop` (line 191) says a figure with nothing to state says `not enough runs`, which is no longer true for findings filed with no fix recorded, and names no hold line
