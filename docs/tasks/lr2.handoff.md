# Hand-off: lr2

## Problem

A hold that fails on every pass files nothing and says so nowhere a person looks, `report --loop` opens the same run files once for each figure and so takes minutes on a large state root, and a precision of filed findings with no fix recorded prints `0%`, which reads as "no filing leads to a fix". Discovery states the first as a count of failing passes in a row that `attention` and `report --loop` name from two passes on, the second as a bound of one open for each record file of a thread, and the third as a wording of its own; the code, the tests and the change note are the plan's.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/loop-held-findings.spec.md` (HLF-B14, HLF-B15, HLF-B16, HLF-B17, HLF-AC16, HLF-AC17, HLF-AC18, HLF-AC19); one scenario of CLI-B20 in `plugins/tempergraph/docs/specs/engine-cli.spec.md` now says "no summary" where it said "nothing", because a workflow whose newest summary shows nothing can still show a hold line
- G2: `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B3 bounded to a workflow with a fix among its findings filed; the scenario of IMD-B27 and IMD-AC7 no longer state 0.0; IMD-B31 and IMD-AC9 state the case of findings filed and none fixed)
- G3: `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B32, IMD-AC10)
- G4: `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B32, IMD-AC10): the three files the report reads, extracted from the code (see Inferred behaviours), are named in the one behaviour that bounds their reads; what each figure takes from them is already stated by IMD-B3, IMD-B25, IMD-B26, IMD-B28 and CRV-B16

## Uncertainties closed

- U1: Answered: no reader returns a workflow's summaries as a list: `newest` takes the greatest `ts` text per thread and then per workflow, reads a missing `ts` as the oldest and has no tie rule (`plugins/tempergraph/engine/src/tempergraph/improve/loop_summary.py`, lines 104-117), a `ts` has millisecond resolution (`plugins/tempergraph/engine/src/tempergraph/store/layout.py`, lines 30-31) and `final_threads` skips a summary whose `ts` cannot be read (`plugins/tempergraph/engine/src/tempergraph/improve/filing.py`, lines 192-209); the pass list is therefore every `loop_summary` record in the `loop.jsonl` of each thread under `runs/<workflow>/`. Assumed: the order is by `ts`, then thread name, then place in the log, the greater being the newer, and a summary with no `ts` is no pass (HLF-B14, HLF-B15). If wrong: the tie and no-`ts` clauses of those two behaviours change, and a fixture with equal or missing `ts` reads differently.
- U2: Assumed: the line reads `hold  <workflow>: unavailable for <passes> consecutive passes since <time>` with the `ts` of the oldest failing pass as the time, and the member is `hold_unavailable` with `passes` and `since`, in the workflow's `loop[]` entry of `attention --json` and in its entry of `report --loop --json` (HLF-B16, HLF-B17); no file fixes these words (the specs, plans, task notes and engine source hold `hold_unavailable` only as the per-pass reason of HLF-B11, and the task gives only a count, a time and the workflow name). If wrong: the words and the member's keys change in HLF-B16, HLF-B17, their criteria, the code and the tests, and no other behaviour changes.
- U3: Answered: the window filters rows after the files are read and changes no file that is read (`plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py`, lines 52-53 and 116-122), and the clusters and the rates ignore it (CRV-B16; `plugins/tempergraph/engine/src/tempergraph/improve/rates.py`, lines 97-119), so IMD-B32 holds whatever the window; CRV-B14 states no read count (the sentence about one read is the docstring of `current_rates`, `rates.py` line 192), and no golden file of `report --loop` exists (`plugins/tempergraph/engine/tests/golden/` holds schedule and graph files only), so the plan chooses the window of the golden file.

## Changed documents

- `plugins/tempergraph/docs/specs/loop-held-findings.spec.md`: edited (Purpose; `Depends on` and `Does not own` rows; HLF-B14 to HLF-B17 and HLF-AC16 to HLF-AC19 added)
- `plugins/tempergraph/docs/specs/improvement-data.spec.md`: edited (a `Depends on` row; IMD-B3 bounded; the scenario of IMD-B27 and IMD-AC7 rewritten; IMD-B31, IMD-B32, IMD-AC9 and IMD-AC10 added)
- `plugins/tempergraph/docs/specs/engine-cli.spec.md`: edited (one scenario of CLI-B20; collateral to HLF-B16, which can show a hold line for a workflow whose newest summary shows nothing; the file stays under its budget)

## Decisions

- The triage note lists no owner decision and the run took no answer.
- The threshold of 2 passes in a row is a constant of HLF-B16, not a parameter (assumption A4, stated by criteria 2 and 3). IMD-B23 asks for a parameter record for a threshold the loop decides by; this one decides only whether a line is shown, never a filing, a hold or a bound, and the criteria fix its value.
- A dry run's summary counts as a pass (assumption A2): HLF-B14.
- The time of the line is the `ts` of the oldest failing pass of the run (assumption A3): HLF-B15.
- The count is read from the summaries at each call and kept nowhere, so the line ends at the first good pass with no file written (criterion 4). It has no behaviour of its own: CLI-B8 already makes `attention` and `report` leave the state root unchanged, and HLF-AC19 proves it for these two verbs.
- The per-call holder of the task's design is not binding (assumption A5): IMD-B32 states the bound only.

## Architectural behaviours

- EWB-B2: met. The new behaviours and criteria name no workflow, unit, criterion or setting of a package; the one reason word they use, `hold_unavailable`, is the engine's own (HLF-B11).
- EWB-B6: met. The need is stated as a mechanism any workflow gets with no declaration: it reads the summaries that the loop writes for every workflow.

## Inferred behaviours

- HLF-B14: a summary that holds no `ts` is not a pass; read in `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (lines 192-209), which skips a summary whose `ts` cannot be read, and in `plugins/tempergraph/engine/src/tempergraph/improve/loop_summary.py` (lines 104-117), which reads a missing `ts` as the oldest; the criteria say only "in time order" (U1)
- HLF-B14: a pass is failing whatever its `filed`, so a summary with `filed` 1 and `hold_unavailable` 1 is failing; tested in `plugins/tempergraph/engine/tests/test_loop_hold_failure.py` (lines 53-66), where an engine fault files while the hold fails; criterion 1 says only "`hold_unavailable` above 0"
- HLF-B15: passes of equal `ts` are ordered by thread name, then place in the log (U1); `loop_summary.py` (lines 104-117) has no tie rule
- HLF-B16: the line and the member appear whatever the newest summary holds; read in `plugins/tempergraph/engine/src/tempergraph/observe/attention.py` (line 170), which skips a summary with nothing to show, with criterion 2's rule that an idle pass neither ends nor counts
- HLF-B17: the line is the same whatever the report's window; criterion 3 says "the same line", and CRV-B16 states the same for the clusters
- IMD-B3: the percentage is shown only when a finding filed inside the window has a fix; read in `plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py` (lines 73-78), where the rows are the findings filed inside the window
- IMD-B31: the window rule of IMD-B3 holds (a fix of a finding filed before the window does not count); read in `loop_report.py` (lines 73-78)
- IMD-B32: the bound holds whatever the window, and the files are `findings.json`, `run.jsonl` and `loop.jsonl` of each thread; read in `loop_report.py` (lines 52-53, 109-122), `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (lines 117-128, 154-172), `plugins/tempergraph/engine/src/tempergraph/improve/rates.py` (lines 97-119), `plugins/tempergraph/engine/src/tempergraph/improve/fixes.py` (lines 44-52, 107-138) and `plugins/tempergraph/engine/src/tempergraph/improve/reliability.py` (lines 295-318)

## Open questions

- None

## Left to the plan

- U4: how a test counts "opens" (wrapping `open`, `Path.open`, `read_text` and `read_bytes` of the paths under the state root, and whether a directory listing counts); IMD-AC10 names the wrap of the open and read calls and no more
- U5: a workflow with no `loop_summary`, or whose `loop.jsonl` files were removed, has no pass and so no line; HLF-B17 states the first, and the second follows because nothing is stored
- The entry for a workflow whose newest summary shows nothing: `loop_summaries` skips it at `attention.py` line 170 and HLF-B16 needs an entry with `hold_unavailable`; the plan decides what the entry's other members hold (the newest summary's, as for any entry) and whether the text shows the summary block before the line
- Where the line stands in the text of `attention` (HLF-B16 says after the items) and under which line of the workflow in `report --loop` (HLF-B17 says under the workflow)
- The form of the `ts` comparison: `newest` compares the text, `final_threads` parses it; both agree on the engine's own form (UTC with milliseconds and a `Z`), and a `ts` that is no time is a case the engine never writes
- `attention --all-roots`: the count is by state root and workflow, as each `loop[]` entry names its `state_root`; two roots with one workflow name give two lines
- The streak must come from the one read of each `loop.jsonl` in `report --loop` (IMD-B32), so a pass reader that takes the summaries already read is needed beside the readers that open the file
- Reads that today return empty on failure and must keep doing so with one shared read: an unreadable or non-object `findings.json` gives no findings (`record.py` lines 109-114), an unreadable line of a loop log is skipped (`loop_report.py` lines 24-37), a run log that raises `OSError` is skipped (`rates.py` lines 106-111, `fixes.py` lines 115-120), and `coverage` returns an empty list on any exception (`observe_cli.py` lines 225-233)
- Which rows each reader filters by the window and which not (the funnel, the fix figures by `first_filed`; not the clusters or the rates), so that the shared read changes no figure; the golden file of IMD-AC10 holds no failing pass of a hold, so that it equals the output of the code before the change
- The precision line and the JSON for the new case, and the test assertion at `test_loop_report_fixes.py` line 93, which changes to value null and `not_derived` `no fix recorded yet` over 2 filed; no other assertion changes
- The guide text on `attention` and the precision (`plugins/tempergraph/docs/guides/improving-workflows.guide.md`) is kept true by the code step
- The engine change note and the Verify commands are the task's own

## Reach

- `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py` (lines 486-502): `cmd_attention` prints "Nothing is waiting on a person." only when `loop` is empty, so an entry made for a hold line suppresses it, and prints `loop_line` for each entry
- `plugins/tempergraph/engine/src/tempergraph/improve/reliability.py` (lines 295-347): `judgements` reads each thread's `run.jsonl` for label coverage, and `_loop_report` calls it through `coverage` for each workflow the catalog holds, so the count of IMD-AC10 includes this read
- `plugins/tempergraph/engine/src/tempergraph/improve/record.py` (lines 109-114): `read_findings` reads `findings.json` for `loop_report.py`, `rates.py` and `fixes.py`; `proposals.py` (lines 117-128) has its own reader
- `plugins/tempergraph/engine/src/tempergraph/improve/held.py` (lines 19-42): `fixes.py` imports `_when` and `_lines` from it, and `REASONS` lists `hold_unavailable`
- `plugins/tempergraph/engine/src/tempergraph/durability/status.py` (lines 215-217), `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (line 642) and `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (lines 620-626): call `thread_newest`, which stays as it is
- `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (lines 826-844): writes the summary with `loop_summary.build`, a dry run's included, so the summary shape is unchanged
- `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (lines 183-209 and 1240-1249): `final_threads` is a separate scan of the summaries of a workflow, and `unavailable` makes the `hold_unavailable` decision

## Reading list

- `plugins/tempergraph/docs/specs/loop-held-findings.spec.md` (HLF-B11, HLF-B14 to HLF-B17, HLF-AC16 to HLF-AC19): the failing hold's record, the pass rules and the two displays the plan implements
- `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B3, IMD-B22, IMD-B27, IMD-B31, IMD-B32, IMD-AC7, IMD-AC9, IMD-AC10): the precision wording and the bound of one open for each record file
- `plugins/tempergraph/docs/specs/engine-cli.spec.md` (CLI-B8, CLI-B20, CLI-AC10, CLI-AC11): what `attention` prints and the read-only rule
- `plugins/tempergraph/docs/specs/cause-rates-by-version.spec.md` (CRV-B14 to CRV-B16, CRV-AC11): the clusters and the rates that ignore the window and share the reads
- `plugins/tempergraph/docs/specs/local-observability-store.spec.md` (LOS-B8): the files of a run folder
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_summary.py` (lines 54-117): `_held_back`, `build`, `thread_newest` and `newest`, where a reader of every pass is added
- `plugins/tempergraph/engine/src/tempergraph/observe/attention.py` (lines 153-218): `loop_summaries`, `attention` and `loop_line`, which carry and print the entry
- `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py` (lines 214-240 and 476-502): `_loop_report`, with its `coverage` read, and `cmd_attention`
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py` (lines 24-106, 109-191, 194-230): the report's reads, the precision at lines 76-78 and 211-212, and its text
- `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (lines 117-128, 154-218): `_findings`, `_repeat_cost`, `_issues` and `clusters`, which read each thread's files again
- `plugins/tempergraph/engine/src/tempergraph/improve/rates.py` (lines 97-119, 190-205): `scan` and `current_rates`, which read each run log and each thread's findings
- `plugins/tempergraph/engine/src/tempergraph/improve/fixes.py` (lines 44-52, 107-138): `_findings`, `_ended` and `filed`, which read the whole state root for each workflow
- `plugins/tempergraph/engine/tests/test_loop_report_fixes.py` (lines 26-39, 86-96): the fixture helpers and the assertion at line 93 that changes
- `plugins/tempergraph/engine/tests/test_loop_summary.py` (lines 36-47, 241-275): `write_summary` and the `attention` loop tests the new tests follow
- `plugins/tempergraph/engine/tests/test_loop_hold_failure.py` (lines 53-66): a failing hold's summary and the engine fault that files beside it
- `plugins/tempergraph/docs/guides/improving-workflows.guide.md` (lines 159, 187-191): the guide text on `attention` and `report --loop` that the code step keeps true
