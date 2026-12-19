A hold that stays unavailable is named to a person after repeated passes, `report --loop` gives its figures in a time a person waits for, and a precision with no fix recorded says so in words and not as 0% (issues: none filed; found by the landing reviews of lr1 and f14)

Ready (2026-12-19), small, target 15 USD. ENGINE (generic), `plugins/tempergraph`, the improvement loop's reading and reporting side (`engine/src/tempergraph/improve/`, `cli/`): each criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, unit or criterion of a package. It changes no filing, hold or comment decision and no workflow package.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint and say whether its stated reason applies. A changed record takes the form "a new record, pointer in the old one"; an accepted record body is never edited.

## Need

A. The hold step of the loop (HLF-B11) fails closed: when it cannot be applied, each finding it could have held is recorded `hold_unavailable` and nothing is filed. If it fails on every pass, filing stops for good and the only traces are the rows of `improve held` and the `held_back` count of the newest loop summary. A person looking at what waits on them (`attention`) or at the loop report is not told. They must be told plainly, after more than one pass, how long it has been so; one failure followed by a good pass must say nothing.

B. `report --loop` takes several minutes on a state root of about 7,100 findings (a person gives up before it ends), because it reads the same run files many times. The same figures must come in a time a person will wait for.

C. With findings filed and no fix ever recorded, the report prints `precision: 0% (0 with a fix of N filed)`. That reads as "no filing leads to a fix" when it means "nobody has recorded a fix". The request that built it (lr1) asked for never a misleading 0% or 100%.

## Known to bear on it

Specs: `loop-held-findings.spec.md` (HLF-B11, HLF-B12), `loop-summary-and-review-retries.spec.md` (SIL-B54: `held_back` by reason), `engine-cli.spec.md` (CLI-B20: `attention` shows the newest loop summary per workflow and writes nothing), `improvement-data.spec.md` (IMD-B22, IMD-B3: precision, IMD-B25, IMD-B26), `filed-finding-recurrence.spec.md` (FFR-B14: the listing writes nothing; the same rule holds for every read: a read verb writes no file), `cause-rates-by-version.spec.md` (CRV-B14: one read of the workflow's logs for the rates). The landing reviews of lr1 (finding D3) and f14 (finding D1) name A and C. Edit the spec of each behaviour changed; each spec stays under 30,720 bytes.

## Measured

On `origin/dbr0vskyi/trunk` (7f3715267):

- A, the failure is recorded: `improve/filing.py` line 1242-1248 (`unavailable`) turns a decision that would file into `Decision(action="record", reason="hold_unavailable", ...)`; `improve/held.py` line 19 lists the reason; `improve/loop_summary.py` `_held_back` (line 54-61) counts it into `held_back` of the `loop_summary` of that pass (one record per ticket of a thread's `loop.jsonl`, `build` line 64).
- A, what a person sees: `observe/attention.py` `loop_summaries` (line 153-190) reads only `loop_summary.newest` per workflow and copies `recorded`, `filed`, `top`, `review_failed`, `sent`, `waiting`, `withheld`, `notice`; it does not copy `held_back`. `loop_line` (line 202) prints none of it. `improve/loop_report.py` `text` (line 194-230) and `workflow_figures` (line 109-162) hold no figure of the hold. No code anywhere counts passes in a row (`git grep` for `hold_unavailable` finds only `filing.py`, `hold.py`, `held.py` and the change note).
- A, a pass that decided nothing: `held_back` is `{}` also for a pass with nothing to file, so a pass is not proof of a working hold unless it filed or held something.
- B, one measurement: `tempergraph report --loop all` on the operator's state root (5 workflows listed, one of them holding runs: 175 threads, 7,114 findings in 175 `findings.json`, 176 `run.jsonl` and 174 `loop.jsonl` files, 4.5 GB under `runs/`) took 434 seconds wall time (7m14s; user 204 s, so about half of it waits on reads; `time`, one run, a Raspberry Pi, engine 0.12.1-c533b5b40ca1, which may be a little behind trunk). Target: the same figures with each of those files read at most once (criterion 5); the seconds on this root are then expected to fall below a minute, a figure the landing review may measure but no criterion pins.
- B, where the time goes, read from code (a file is read again for each consumer):
  - `improve/proposals.py` `clusters` (line 175-): `_findings` reads every `findings.json` of the workflow (line 117-128); then for each cluster `_repeat_cost` (line 154-161) reads the whole `run.jsonl` of each recent thread of the cluster and `_issues` (line 164-172) reads each thread's `loop.jsonl`, so a thread in k clusters is read k times. `loop_report.py` calls `clusters` twice (line 136 in `workflow_figures` and line 171 in `cluster_rows`).
  - `improve/rates.py` `scan` (line 97-119), reached from `current_rates` (line 190, called by `cluster_rows`): reads and folds every `run.jsonl` of the workflow and reads every thread's findings again.
  - `loop_report.py` `_fix_figures` (line 66-106): `fixes.filed(root)` (line 73) reads every `loop.jsonl` and every finding of the whole state root and is called once for each workflow, so W workflows cost W whole-root reads; with a fix recorded, `fixes._ended` (line 87, `fixes.py` line 107-126) reads and folds every `run.jsonl` of the workflow once more, and `fixes._findings` (line 89) reads every finding again.
  - `workflow_figures` line 116-118 reads each thread's findings and `loop.jsonl` once (needed once).
  - Not measured here: how the seconds split between these. The run measures it first (a profile or a read count on a fixture) and states it in its notes.
- C: `improve/loop_report.py` line 76-78 sets `precision` `value` to `0.0` when rows exist and none has a fix, `not_derived` null; `text` line 211-212 prints `precision: 0% (0 with a fix of N filed)`. The existing test `tests/test_loop_report_fixes.py` line 93 pins `(0.0, 2)` for two filed and no fix: it holds the behaviour this request changes (see criterion 6).
- Existing tests near this: `test_loop_report_fixes.py`, `test_loop_report_real_shape.py`, `test_loop_report_sizes.py`, `test_loop_hold_failure.py`, `test_improve_held.py`, `test_loop_summary.py`, `test_loop_fixes_coverage.py`.

## Acceptance criteria

1. On a fixture state root where the newest three `loop_summary` records of a workflow (in time order, over its threads) each hold `held_back` with `hold_unavailable` above 0, `attention` prints for that workflow one line that says the hold has been unavailable for 3 consecutive passes since the time of the oldest of the three, and `attention --json` carries the same as a member of the document's per-workflow loop data with the number of passes and that time (never in `items`). The words and fields hold only the count, a time and the workflow name.
2. On a fixture where one pass has `hold_unavailable` and the next pass filed a finding (a good pass), `attention` and `report --loop` print no word about the hold. A single pass with `hold_unavailable` that is the newest also prints none (the line appears from 2 passes in a row). A pass that filed nothing and held nothing (`filed` 0 and `held_back` `{}`) neither ends nor counts toward a streak: three failing passes with one such pass between them still read as 3 in a row.
3. `report --loop` prints the same line, and `--json` the same member, under each workflow whose hold has been unavailable for 2 or more passes in a row; a state root with no `loop_summary` or with no failing pass prints and carries nothing new (`--json` holds the member only when it applies).
4. After the first good pass, the line of criteria 1 and 3 disappears at the next read, with no file written: criteria 1 to 3 are proved with the state root's hash unchanged before and after each read verb (reads write nothing, FFR-B14).
5. `report --loop` on a fixture state root of 3 workflows with 60 threads each (180 threads), 10 findings per thread (1,800 findings), 8 clusters whose threads overlap, and 4 recorded fixes, opens each `findings.json`, each `run.jsonl` and each `loop.jsonl` of the fixture at most once in one invocation (counted by wrapping the open and read calls of the paths under the state root), whatever the number of workflows and of clusters, and the text and `--json` output are byte for byte the output the unchanged code gives on the same fixture (a golden file built by hand or by the fixture, not by the new code).
6. With filed findings and no fix recorded, `report --loop` prints `precision: no fix recorded yet (N filed)` for the workflow and no percentage; `--json` holds `issue_precision` with `value` null, `with_fix` 0, `filed` N and `not_derived` the word `no fix recorded yet`. With no finding filed it still prints `not enough runs (0 filed)`. With at least one fix recorded it prints the percentage with both counts as today (`50% (1 with a fix of 2 filed)`). The assertion at `test_loop_report_fixes.py` line 93 changes to this and no other existing assertion changes.
7. Each of the above is proved with the CLI on fixture state roots only (the loop summaries, findings, run logs and fix records written as files, as the existing tests do), with no code host and no network.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

No criterion asks for a whole-suite measurement, a live code host or any command outside `tempergraph.commands.json`.

Counting reads (criterion 5) is the bound because it is exact and does not depend on the machine; a wall-clock bound is not a criterion.

Version: one engine note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json` with the next free id (read the file at the run's base and take the one after its last; another run may take the next, so do not assume it), kind `behaviour` or `changed`, never `added`; `0.12.0.json` is released and never edited. Tests must not pin a fixed change-note id. Privacy: only ids, enums, numbers, times, commit hashes and versions in any record or output; nothing is published off the machine.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_loop_report_fixes.py tests/test_loop_report_real_shape.py tests/test_loop_report_sizes.py tests/test_loop_summary.py tests/test_loop_fixes_coverage.py tests/test_loop_hold_failure.py tests/test_improve_held.py tests/test_improve_filed.py tests/test_schedule_attention.py` (add each test file the run creates), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- A: one pure function in `improve/loop_summary.py` that reads the `loop_summary` records of a workflow's threads, orders them by `ts`, drops the neutral passes (`filed` 0 and `held_back` empty) and counts from the newest while `held_back.hold_unavailable` is above 0; it returns passes and the time of the oldest, or none below 2. `attention.loop_summaries` and `loop_report.workflow_figures` call it; `loop_line` and `text` print the line; the threshold 2 is a constant named in the spec, not a parameter. A dry run's summary counts as a pass as it records the same reason.
- B: read each of the three files of a thread once per invocation into a small per-call holder (findings, run records folded, loop records) that `clusters`, `_repeat_cost`, `_issues`, `rates.scan`, `fixes.filed` and `fixes._ended` take as an optional argument; the per-state-root part of `fixes.filed` is computed once and filtered per workflow. Defaults keep every other caller as it is. No cache outside one call, so no state kept between invocations.
- C: in `_fix_figures` set `value` null and `not_derived` `no fix recorded yet` when rows exist and `fixed` is empty; `text` prints the sentence; IMD-B3 gets one bullet.

## Out of scope

Kept short to stay one run (target 15 USD); both move to a request of their own:

- A corrupt line of `improve/fixes.jsonl` skipped without a count (lr1 D4): the reading verbs should say how many lines were skipped as unreadable with a closed reason.
- A validated time for `improve fix` (lr1: it stamps the moment it is run): none exists on trunk (`cli/improve_filed.py` takes `--commit` and `--version` only, `cmd_fix` line 52 passes `datetime.now(UTC)`); the request would add `--at` in one strict form, never free text.
- Any change to what the hold holds, to when a finding is filed or to the daily bound; an alarm outside `attention` and `report --loop`; a counter written to disk.
- The effect and time-to-fix figures and the other figures of the report; a wall-clock assertion; the f14 findings D2 to D4 and the lr1 findings D1 and D2.

Likely files: `plugins/tempergraph/engine/src/tempergraph/improve/loop_summary.py`, `improve/loop_report.py`, `improve/proposals.py`, `improve/rates.py`, `improve/fixes.py`, `observe/attention.py`, `cli/observe_cli.py`, `plugins/tempergraph/docs/specs/loop-held-findings.spec.md`, `engine-cli.spec.md`, `improvement-data.spec.md`, `engine/tests/test_loop_report_fixes.py`, a new test file beside it for criterion 5 and one for criteria 1 to 4, one note in `0.12.1.json`.

Must not run beside: a run that edits `improve/` or `cli/improve*.py`.
