# Hand-off: lr2

## Problem

A hold that fails on every pass files nothing and says so nowhere a person looks, `report --loop` opens the same run files once for each figure and so takes minutes on a large state root, and a precision of filed findings with no fix recorded prints `0%`, which reads as "no filing leads to a fix". Discovery states the first as a count of failing passes in a row that `attention` and `report --loop` name from two passes on, the second as a bound of one open for each record file of a thread, and the third as a wording of its own; the code, the tests and the change note are the plan's. This visit follows the code step: a review found that HLF-B16 and CLI-B20 could be read two ways for a workflow whose newest summary shows nothing and whose hold is named, and the specs now say what the engine does there; citations of the engine are to the tree as the code step left it.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/loop-held-findings.spec.md` (HLF-B14, HLF-B15, HLF-B16, HLF-B17, HLF-AC16, HLF-AC17, HLF-AC18, HLF-AC19); how the hold line sits beside the loop summaries that `attention` shows is stated once in HLF-B16 and pointed to by `plugins/tempergraph/docs/specs/engine-cli.spec.md` (the fourth scenario of CLI-B20 and CLI-AC11)
- G2: `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B3 bounded to a workflow with a fix among its findings filed; the scenario of IMD-B27 and IMD-AC7 no longer state 0.0; IMD-B31 and IMD-AC9 state the case of findings filed and none fixed)
- G3: `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B32, IMD-AC10)
- G4: `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B32, IMD-AC10): the three files the report reads, extracted from the code (see Inferred behaviours), are named in the one behaviour that bounds their reads; what each figure takes from them is already stated by IMD-B3, IMD-B25, IMD-B26, IMD-B28 and CRV-B16

## Uncertainties closed

- U1: Answered: before the change no reader returned a workflow's summaries as a list: `thread_newest` and `newest` take the greatest `ts` text per thread and then per workflow, read a missing `ts` as the oldest and have no tie rule (`plugins/tempergraph/engine/src/tempergraph/improve/loop_summary.py`, lines 141-154), a `ts` has millisecond resolution (`plugins/tempergraph/engine/src/tempergraph/store/layout.py`, lines 30-31) and `final_threads` skips a summary whose `ts` cannot be read (`plugins/tempergraph/engine/src/tempergraph/improve/filing.py`, lines 192-209); the pass list is therefore every `loop_summary` record in the `loop.jsonl` of each thread under `runs/<workflow>/`, which `workflow_passes` now reads (`loop_summary.py`, lines 133-138). Assumed: the order is by `ts`, then thread name, then place in the log, the greater being the newer, and a summary with no `ts` is no pass (HLF-B14, HLF-B15; `ordered_passes`, `loop_summary.py` lines 107-112). If wrong: the tie and no-`ts` clauses of those two behaviours change, and a fixture with equal or missing `ts` reads differently.
- U2: Assumed: the line reads `hold  <workflow>: unavailable for <passes> consecutive passes since <time>` with the `ts` of the oldest failing pass as the time, and the member is `hold_unavailable` with `passes` and `since`, in the workflow's `loop[]` entry of `attention --json` and in its entry of `report --loop --json` (HLF-B16, HLF-B17); no file fixes these words (the specs, plans, task notes and engine source hold `hold_unavailable` only as the per-pass reason of HLF-B11, and the task gives only a count, a time and the workflow name). If wrong: the words and the member's keys change in HLF-B16, HLF-B17, their criteria, the code and the tests, and no other behaviour changes.
- U3: Answered: the window filters rows after the files are read and changes no file that is read (`plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py`, lines 53-54 and 118-125, where each row keeps its `_in` test), and the clusters and the rates ignore it (CRV-B16; `plugins/tempergraph/engine/src/tempergraph/improve/rates.py`, lines 98-125, which takes no window), so IMD-B32 holds whatever the window; CRV-B14 states no read count (the sentence about one read is the docstring of `current_rates`, `rates.py` lines 197-200), and no golden file of `report --loop` existed before the change (`plugins/tempergraph/engine/tests/golden/` held schedule and graph files only), so the plan chose the window of the golden file, which is `all`.

## Changed documents

- `plugins/tempergraph/docs/specs/loop-held-findings.spec.md`: edited (Purpose; `Depends on` and `Does not own` rows; HLF-B14 to HLF-B17 and HLF-AC16 to HLF-AC19 added; in this visit the HLF-B16 sentence ends "whether or not CLI-B20 shows a summary of the workflow", its third scenario says what an idle newest pass shows, and HLF-AC17 carries the same case)
- `plugins/tempergraph/docs/specs/improvement-data.spec.md`: edited (a `Depends on` row; IMD-B3 bounded; the scenario of IMD-B27 and IMD-AC7 rewritten; IMD-B31, IMD-B32, IMD-AC9 and IMD-AC10 added); not touched in this visit
- `plugins/tempergraph/docs/specs/engine-cli.spec.md`: edited (a `Depends on` row and a `Does not own` row for `loop-held-findings.spec.md`; the fourth scenario of CLI-B20 and CLI-AC11 say that a workflow whose newest summary shows nothing has an entry in `loop[]` only when HLF-B16 names its hold; this changes what CLI-B20 says `attention` shows, and is reported as a change that HLF-B16 makes; the file stays under its 30,720 bytes)

## Decisions

- The triage note lists no owner decision and the run took no answer.
- The threshold of 2 passes in a row is a constant of HLF-B16, not a parameter (assumption A4, stated by criteria 2 and 3). IMD-B23 asks for a parameter record for a threshold the loop decides by; this one decides only whether a line is shown, never a filing, a hold or a bound, and the criteria fix its value.
- A dry run's summary counts as a pass (assumption A2): HLF-B14.
- The time of the line is the `ts` of the oldest failing pass of the run (assumption A3): HLF-B15.
- The count is read from the summaries at each call and kept nowhere, so the line ends at the first good pass with no file written (criterion 4). It has no behaviour of its own: CLI-B8 already makes `attention` and `report` leave the state root unchanged, and HLF-AC19 proves it for these two verbs.
- The per-call holder of the task's design is not binding (assumption A5): IMD-B32 states the bound only.
- The rule that a named hold has an entry in `loop[]` whatever the newest summary shows is stated once, in HLF-B16 (its sentence and third scenario); CLI-B20's fourth scenario and CLI-AC11 name the exception and point to HLF-B16 without restating the member or the line, so neither spec can be read as "no entry". The text for such a workflow is the hold line alone, with no summary block (HLF-B16's third scenario).
- The other pairs the review named were re-read and are unchanged: IMD-B31 with IMD-B3 and IMD-B27 (precision reads `no fix recorded yet` only when findings are filed and none has a fix, a percentage when one has, and `not enough runs` when none is filed, so the three cover the cases without overlap), and HLF-B17 with IMD-B22 (the hold line is not one of the report's figures, so IMD-B22's list of figures does not exclude it).
- No decision record is written or edited. The four `ts-dis-adrpair` leads of the check preview pair records that this task neither writes nor edits, and no spec of this task adds a citation of a record.

## Architectural behaviours

- EWB-B2: met. The new and changed behaviours and criteria name no workflow, unit, criterion or setting of a package; the one reason word they use, `hold_unavailable`, is the engine's own (HLF-B11).
- EWB-B6: met. The need is stated as a mechanism any workflow gets with no declaration: it reads the summaries that the loop writes for every workflow.

## Inferred behaviours

- HLF-B14: a summary that holds no `ts` is not a pass; read in `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (lines 192-209), which skips a summary whose `ts` cannot be read, and in `plugins/tempergraph/engine/src/tempergraph/improve/loop_summary.py` (lines 141-154), which reads a missing `ts` as the oldest; the criteria say only "in time order" (U1)
- HLF-B14: a pass is failing whatever its `filed`, so a summary with `filed` 1 and `hold_unavailable` 1 is failing; tested in `plugins/tempergraph/engine/tests/test_loop_hold_failure.py` (lines 53-66), where an engine fault files while the hold fails; criterion 1 says only "`hold_unavailable` above 0"
- HLF-B15: passes of equal `ts` are ordered by thread name, then place in the log (U1); `loop_summary.py` (lines 141-154) has no tie rule
- HLF-B16: the line and the member appear whatever the newest summary holds: for a workflow whose newest summary holds no finding, no observation and no failed review, `loop[]` holds an entry with the member and the text holds the hold line and no summary block; tested in `plugins/tempergraph/engine/tests/test_loop_hold_streak.py` (lines 36-49), where the newest summary shows nothing, `loop[]` holds one entry with the member, the text holds one hold line and "Nothing is waiting" is absent; read in `plugins/tempergraph/engine/src/tempergraph/observe/attention.py` (lines 170-181) and `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py` (lines 502-506); criterion 1 says only "a member of the document's per-workflow loop data"
- CLI-B20 (the fourth scenario) and CLI-AC11: the exception for a named hold is the same rule seen from CLI-B20; source as the line above
- HLF-B17: the line is the same whatever the report's window; criterion 3 says "the same line", and CRV-B16 states the same for the clusters
- IMD-B3: the percentage is shown only when a finding filed inside the window has a fix; read in `plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py` (lines 75-80), where the rows are the findings filed inside the window and `value` is set only when one has a fix
- IMD-B31: the window rule of IMD-B3 holds (a fix of a finding filed before the window does not count); read in `loop_report.py` (lines 75-80)
- IMD-B32: the bound holds whatever the window, and the files are `findings.json`, `run.jsonl` and `loop.jsonl` of each thread; read in `loop_report.py` (lines 53-54, 111-125), `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (lines 118-181), `plugins/tempergraph/engine/src/tempergraph/improve/rates.py` (lines 98-125), `plugins/tempergraph/engine/src/tempergraph/improve/fixes.py` (lines 45-58, 113-194) and `plugins/tempergraph/engine/src/tempergraph/improve/reliability.py` (lines 296-321), each of which read the files itself before the change and now takes them from the holder in `plugins/tempergraph/engine/src/tempergraph/improve/loop_reads.py` (lines 20-82)

## Open questions

- None

## Left to the plan

- U4: how a test counts "opens" (wrapping `open`, `Path.open`, `read_text` and `read_bytes` of the paths under the state root, and whether a directory listing counts); IMD-AC10 names the wrap of the open and read calls and no more
- U5: a workflow with no `loop_summary`, or whose `loop.jsonl` files were removed, has no pass and so no line; HLF-B17 states the first, and the second follows because nothing is stored
- What the entry made for a named hold holds besides `hold_unavailable`: the newest summary's own members, as for any entry (`attention.py` lines 176-181); the specs state the member and the absence of a summary block, not the other members
- `cmd_attention` prints "Nothing is waiting on a person." only when there is no item, no entry of `loop[]` and no stale trigger (`observe_cli.py` lines 488-489), so an entry made for a hold suppresses it, as an entry that shows a summary does; no spec states that sentence, and the plan keeps it as the code has it
- No test makes an idle pass the newest after two failing passes (the third scenario of HLF-B16 and the last clause of HLF-AC17): `plugins/tempergraph/engine/tests/test_loop_hold_streak.py` ends its first fixture on a failing pass whose summary shows nothing (lines 36-49) and its second on a failing pass (lines 52-72); the plan adds that case, with its `--json` entry and its text that has no summary block
- HLF-B14 calls a pass idle when `filed` is 0 and `held_back` counts no finding, and `hold_streak` skips a pass only when `held_back` is empty (`loop_summary.py` lines 126-127); a `held_back` of zero counts, which `_held_back` never writes (lines 54-61), would end the streak as a good pass; the plan decides whether the code reads such a record as idle (the spec's rule) or leaves it as a case the engine never writes (finding 3 of `docs/tasks/lr2.review.md`)
- Findings of that review that touch no spec and are the code step's to settle: three assertions of `plugins/tempergraph/engine/tests/test_filing.py` were rewritten although criterion 6 allows one changed assertion in `plugins/tempergraph/engine/tests/test_loop_report_fixes.py` only, and `plugins/tempergraph/engine/src/tempergraph/improve/reliability.py` line 308 lost a space after `=`
- Where the line stands in the text: HLF-B16 says after the items and HLF-B17 under the workflow; the code prints a workflow's summary block, if any, and then its hold line (`observe_cli.py` lines 502-506), and `report --loop` prints it after the time-to-fix line (`loop_report.py` lines 233-235)
- The form of the `ts` comparison: `newest` compares the text, `final_threads` parses it; both agree on the engine's own form (UTC with milliseconds and a `Z`), and a `ts` that is no time is a case the engine never writes
- `attention --all-roots`: the count is by state root and workflow, as each `loop[]` entry names its `state_root`; two roots with one workflow name give two lines
- The streak must come from the one read of each `loop.jsonl` in `report --loop` (IMD-B32): `report` builds the passes from the loop records the holder already read (`loop_report.py` lines 196-199)
- Reads that return empty on failure and must keep doing so with one shared read: an unreadable or non-object `findings.json` gives no findings (`record.py` lines 109-123), an unreadable line of a loop log is skipped (`_jsonl`, `loop_report.py` line 25), a run log that raises `OSError` is skipped (`rates.py` lines 111-116, `fixes.py` lines 125-130), and `coverage` returns an empty list on any exception (`observe_cli.py` lines 227-235)
- Which rows each reader filters by the window and which not (the funnel and the fix figures filter, by `_in` and by `first_filed`; not the clusters or the rates), so that the shared read changes no figure; the golden file of IMD-AC10 holds no failing pass of a hold, so that it equals the output of the code before the change
- The guide text on `attention` and the precision (`plugins/tempergraph/docs/guides/improving-workflows.guide.md`, lines 159 and 191) says what the specs say and is kept true by the code step
- The engine change note and the Verify commands are the task's own

## Reach

- `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py` (lines 214-242, 478-507): `_loop_report` makes the one holder that the report and the label coverage share; `cmd_attention` prints "Nothing is waiting on a person." only when `loop` is empty, prints a summary block for an entry that shows something and the hold line for an entry that carries the member
- `plugins/tempergraph/engine/src/tempergraph/improve/reliability.py` (lines 296-347): `judgements` reads each thread's `run.jsonl` for label coverage, and `_loop_report` calls it through `coverage` for each workflow the catalog holds, so the count of IMD-AC10 includes this read
- `plugins/tempergraph/engine/src/tempergraph/improve/record.py` (lines 109-123): `read_findings` reads `findings.json` for `loop_report.py`, `rates.py` and `fixes.py`; `proposals.py` (lines 118-157) has its own reader
- `plugins/tempergraph/engine/src/tempergraph/improve/held.py` (lines 19-42): `fixes.py` imports `_when` and `_lines` from it, and `REASONS` lists `hold_unavailable`
- `plugins/tempergraph/engine/src/tempergraph/durability/status.py` (lines 215-217), `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (line 642) and `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (lines 620-626): call `thread_newest`, which stays as it is
- `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (lines 826-844): writes the summary with `loop_summary.build`, a dry run's included, so the summary shape is unchanged
- `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (lines 183-209 and 1240-1249): `final_threads` is a separate scan of the summaries of a workflow, and `unavailable` makes the `hold_unavailable` decision

## Reading list

- `plugins/tempergraph/docs/specs/loop-held-findings.spec.md` (HLF-B11, HLF-B14 to HLF-B17, HLF-AC16 to HLF-AC19): the failing hold's record, the pass rules and the two displays, with the entry that a named hold has whatever the newest summary shows
- `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B3, IMD-B22, IMD-B27, IMD-B31, IMD-B32, IMD-AC7, IMD-AC9, IMD-AC10): the precision wording and the bound of one open for each record file
- `plugins/tempergraph/docs/specs/engine-cli.spec.md` (CLI-B8, CLI-B20, CLI-AC10, CLI-AC11): what `attention` prints, the read-only rule and the exception for a named hold
- `plugins/tempergraph/docs/specs/cause-rates-by-version.spec.md` (CRV-B14 to CRV-B16, CRV-AC11): the clusters and the rates that ignore the window and share the reads
- `plugins/tempergraph/docs/specs/local-observability-store.spec.md` (LOS-B8): the files of a run folder
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_summary.py` (lines 54-154): `_held_back`, `build`, the pass reader and streak (`HOLD_STREAK_FROM`, `ordered_passes`, `hold_streak`, `workflow_passes`) and `thread_newest` and `newest`
- `plugins/tempergraph/engine/src/tempergraph/observe/attention.py` (lines 153-236): `loop_summaries` with the entry for a named hold at lines 170-181, `attention`, `shows`, `hold_line` and `loop_line`
- `plugins/tempergraph/engine/src/tempergraph/cli/observe_cli.py` (lines 214-242 and 478-507): `_loop_report`, with its holder and its `coverage` read, and `cmd_attention`
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py` (lines 25, 53-54, 64-108, 111-205, 208-248): the report's reads and window test, the precision at lines 75-80 and 224-227, the hold member at lines 196-199 and its line at lines 233-235
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_reads.py` (lines 20-82): the holder that reads each record file of a thread once
- `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (lines 118-227): `_findings`, `_repeat_cost`, `_issues` and `clusters`, which take the files from the holder
- `plugins/tempergraph/engine/src/tempergraph/improve/rates.py` (lines 98-125, 197-208): `scan` and `current_rates`, which read each run log and each thread's findings
- `plugins/tempergraph/engine/src/tempergraph/improve/fixes.py` (lines 45-58, 113-194): `_findings`, `_ended` and `filed`, which read the whole state root for each workflow
- `plugins/tempergraph/engine/tests/test_loop_report_fixes.py` (lines 26-41, 86-116): the fixture helpers and the changed assertion for filed findings with no fix
- `plugins/tempergraph/engine/tests/test_loop_summary.py` (lines 36-47, 241-275): `write_summary` and the `attention` loop tests the new tests follow
- `plugins/tempergraph/engine/tests/test_loop_hold_streak.py` (lines 15-91): the fixtures and the tests of the streak, whose newest pass is never an idle one
- `plugins/tempergraph/engine/tests/test_loop_hold_failure.py` (lines 53-66): a failing hold's summary and the engine fault that files beside it
- `plugins/tempergraph/docs/guides/improving-workflows.guide.md` (lines 159, 191): the guide text on `attention` and `report --loop` that agrees with the specs
- `docs/tasks/lr2.review.md` (lines 5-7 and 22-25): the code step's non-blocking findings that the plan settles
